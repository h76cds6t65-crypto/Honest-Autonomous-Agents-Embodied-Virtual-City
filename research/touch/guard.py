# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Optional readout wrapper. Loss of data never implies that the strip stopped."""
from probe import Readout,Skin
import math

class Guard:
    """One trial only. Re-arm with a fresh rest calibration, never a stale baseline."""
    def __init__(self,site,hz=480,cycles=1):
        self.reader=Readout(site,hz,cycles)
        self.reason=None
        self.last=[None]*3
        self.runs=[0]*3

    def fail(self,reason):
        self.reason=reason
        return dict(state='UNKNOWN',direction=0,fault=reason)

    def ingest(self,packet,valid=True,excitation_ok=True):
        if self.reason:return self.fail(self.reason)
        if valid is not True or type(packet) is not Skin:return self.fail('missing')
        if excitation_ok is not True:return self.fail('excitation')
        if packet.site!=self.reader.site or packet.step!=self.reader.step:return self.fail('routing')
        v=(packet.gamma_outer,packet.deep_shear,packet.sustained)
        if any(type(x) not in (float,int) or not math.isfinite(x) for x in v) or v[2]<0:
            return self.fail('invalid')
        # During the 20 monitored cycles only. Check exact repeated digital codes,
        # not a threshold on strain. Real quantization can also trip this check.
        if 18*self.reader.period<=packet.step<38*self.reader.period:
            for j,x in enumerate(v):
                self.runs[j]=self.runs[j]+1 if x==self.last[j] else 1
                self.last[j]=x
                if self.runs[j]>=self.reader.period:
                    return self.fail(('flat_outer','flat_deep','flat_pressure')[j])
        return self.reader.ingest(packet)
