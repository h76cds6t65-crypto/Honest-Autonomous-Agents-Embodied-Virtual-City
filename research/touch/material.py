# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Independent reference strokes. Never pass live mechanics or material IDs to the reader."""
from dataclasses import dataclass
import numpy as np
from field import Field
from field_watch import Reader,LIGHT,DWELL
from protocol import smooth

STEPS=432
BANDS=(slice(156,192),slice(360,420))

def stroke(i):
    return .042*smooth(i/105)+.013*smooth((i-200)/99)

def signature(cal,packets):
    field=Field(cal)
    x=[]
    for packet in packets:
        a=field.read(packet)
        if a is None:raise ValueError('broken diagnostic')
        x.append(a['normal'])
    if len(x)!=STEPS:raise ValueError('diagnostic length')
    m=np.array([np.mean(x[b]) for b in BANDS])
    if not np.isfinite(m).all() or m[0]<=0 or m[1]<=m[0]:
        raise ValueError('no diagnostic load')
    return m

@dataclass(frozen=True)
class Transfer:
    site:str
    features:tuple
    ratios:tuple

    @classmethod
    def fit(cls,cal,standards):
        x=[]; gains=[]
        for packets,reference_uN in standards:
            m=signature(cal,packets)
            y=np.asarray(reference_uN,float)
            if y.shape!=(STEPS,) or not np.isfinite(y).all() or y.min()<0:
                raise ValueError('bad load-cell record')
            x.append(m)
            gains.append(float(np.mean([np.mean(y[b]) for b in BANDS]/m)))
        x=np.array(x); g=np.array(gains)
        if (x.shape!=(5,2) or np.any(np.diff(x,axis=0)>=0) or
            np.any(np.diff(g)<=0) or not .7<g.min()<g.max()<1.3):
            raise ValueError('reference curve')
        return cls(cal.site,tuple(map(tuple,x)),tuple(g/g[2]))

    def identify(self,cal,packets):
        if self.site!=cal.site:raise ValueError('site mismatch')
        m=signature(cal,packets)
        a=np.array(self.features)
        if np.any(m<a[-1]) or np.any(m>a[0]):
            raise ValueError('outside reference envelope')
        ratios=[float(np.interp(m[j],a[::-1,j],self.ratios[::-1])) for j in (0,1)]
        if abs(ratios[0]-ratios[1])>.02:
            raise ValueError('inconsistent probes')
        return self.site,float(np.mean(ratios)),ratios

class Calibrated:
    """Correct magnitude and 10 µN dwell only. Keep raw contact, slip and area diagnostics."""
    def __init__(self,cal,foot,estimate):
        site,gain,checks=estimate
        if (cal.site!=site or not .7<gain<1.3 or len(checks)!=2 or
            not np.isfinite(checks).all() or abs(checks[0]-checks[1])>.02 or
            abs(gain-np.mean(checks))>1e-12):
            raise ValueError('invalid transfer')
        self.gain=gain
        self.eye=Reader(cal,foot)
        self.pressed=0

    def sample(self,packet,**flags):
        r=self.eye.sample(packet,**flags)
        r['original']=r['load']
        r['uN']=None if r['fault'] else self.gain*r['normal']
        if r['load'] not in ('LIGHT','PRESS','HOLD'):
            self.pressed=0
            return r
        self.pressed=self.pressed+1 if r['uN']>=LIGHT else 0
        r['load']=('LIGHT' if not self.pressed else 'HOLD' if self.pressed>=DWELL else 'PRESS')
        return r
