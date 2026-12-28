# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Additional diagnostics. Below the calibrated floor never certifies release."""
import numpy as np
from field import Field
from field_watch import Reader,CYCLE,FLOOR


def noise_floor(cal,blank):
    """Separate, known unloaded bench run. No live truth or stimulus is accepted."""
    field=Field(cal)
    z=[]
    for sample in blank:
        v=field.read(sample)
        if v is None:raise ValueError('bad blank sequence')
        z.append([v['normal'],v['lateral']])
    if len(z)<240:raise ValueError('short blank sequence')
    x=np.asarray(z)[12:]
    level=abs(x.mean(axis=0))+6.*x.std(axis=0,ddof=1)
    if max(level)>1.:raise ValueError('unusable calibration')
    return tuple(map(float,np.maximum(FLOOR,level)))


class Quality:
    """Read beside the frozen detector. Never modifies a stroke or synthesizes release."""
    def __init__(self,cal,foot,blank):
        self.n,self.h=noise_floor(cal,blank)
        self.reader=Reader(cal,foot)
        self.block=[]

    def sample(self,packet,*,valid=True,probe_ok=True):
        r=self.reader.sample(packet,valid=valid,probe_ok=probe_ok)
        if r['fault']:
            return dict(quality='UNKNOWN',motion='UNKNOWN',area=None)
        n,h=r['normal'],r['lateral']
        clear=n>=self.n
        self.block.append((n,h,clear,probe_ok is True))
        m=None
        if len(self.block)==CYCLE:
            if not all(v[3] for v in self.block):m='UNKNOWN'
            elif not all(v[2] for v in self.block):m='UNRESOLVED'
            elif r['motion'].startswith('SLIDE'):m=r['motion']
            else:
                m='UNRESOLVED'
                # Test the *relative* ripple of a weak, signed plateau over a full cycle.
                q=[b/a for a,b,_,_ in self.block]
                mean=sum(q)/CYCLE
                if (min(abs(v[1]) for v in self.block)>self.h and abs(mean)>.04
                        and max(q)-min(q)<.02*abs(mean)):
                    m='SLIDE_POS' if mean>0 else 'SLIDE_NEG'
            self.block.clear()
        return dict(quality='DETECTED' if clear else 'BELOW_FLOOR',motion=m,
                    area=r['area'] if clear else None)
