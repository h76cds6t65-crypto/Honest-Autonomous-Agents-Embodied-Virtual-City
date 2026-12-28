# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Causal contact, dwell and mobility channels for the offline 480 Hz apparatus."""
import numpy as np
from field import Field, Packet

FLOOR = .001  # micro-newton equivalent, below which this bench cannot resolve contact
LIGHT = 10.   # convention on this fixture, not a receptor threshold
DWELL = 24
RELEASE = 48
CYCLE = 12


class Footprint:
    """Instrument-specific calibration on an independent indentation ramp."""
    def __init__(self,site,reference):
        self.site=site
        a=np.asarray(reference,float)
        if (a.ndim!=2 or len(a)<5 or not np.isfinite(a).all()
            or a.shape[1]<3 or np.any(a[:,0]<=0) or np.any(a[:,-1]<=0)):
            raise ValueError('area calibration')
        self.log=np.log(a[:,0])
        self.parts=a[:,1:-1].copy()
        self.areas=a[:,-1].copy()

    @staticmethod
    def features(row):
        p=np.maximum(0.,row['distribution'])
        return np.r_[row['normal'],p/max(float(p.sum()),1e-20)]

    def estimate(self,row):
        if row['normal']<FLOOR:return 0.,0.
        x=self.features(row)
        a=(.25*(np.log(x[0])-self.log))**2
        b=a+np.sum((x[1:]-self.parts)**2,axis=1)
        def nearest(d):
            indices=np.argpartition(d,4)[:5]
            w=1./(1e-8+d[indices])
            return float(w@self.areas[indices]/w.sum())
        return nearest(b),nearest(a)


class Reader:
    """Load, release and slip can coexist over a window. Samples stay in acquisition order."""
    def __init__(self,cal,foot):
        if cal.site!=foot.site or cal.hz!=480:raise ValueError('site or rate')
        self.field=Field(cal)
        self.foot=foot
        self.seen=False
        self.contact=0
        self.pressed=0
        self.absent=0
        self.previous=None
        self.flat=0
        self.block=[]

    def fault(self,key):
        self.field.fail(key)
        return dict(load='UNKNOWN',motion='UNKNOWN',event=None,fault=self.field.reason,
                    normal=None,lateral=None,area=None,scalar=None,centre=None,spread=None)

    def sample(self,packet,*,valid=True,probe_ok=True):
        if valid is not True:return self.fault('invalid')
        v=self.field.read(packet)
        if v is None:return self.fault(self.field.reason)
        n,h=v['normal'],v['lateral']
        if self.previous is not None and np.array_equal(packet.strain,self.previous) and n>=FLOOR:
            self.flat+=1
        else:self.flat=0
        self.previous=packet.strain.copy()
        if self.flat>=CYCLE-1:return self.fault('flat')
        area,scalar=self.foot.estimate(v)
        event=None
        if n>=FLOOR:
            if self.seen and 0<self.absent<RELEASE:event='RECONTACT'
            elif not self.contact:event='ONSET'
            self.absent=0
            self.seen=True
            self.contact+=1
            self.pressed=self.pressed+1 if n>=LIGHT else 0
            load='LIGHT' if n<LIGHT else ('HOLD' if self.pressed>=DWELL else 'PRESS')
        else:
            self.contact=self.pressed=0
            self.absent+=1
            load='AIR' if not self.seen else ('RELEASED' if self.absent>=RELEASE else 'GAP')
            if self.seen and self.absent==RELEASE:event='RELEASE'
        self.block.append((n,h,probe_ok is True))
        motion=None
        if len(self.block)==CYCLE:
            motion=mobility(self.block)
            self.block.clear()
        return dict(load=load,motion=motion,event=event,fault=None,normal=n,lateral=h,
                    area=area,scalar=scalar,centre=v['centre'].tolist() if area else None,
                    spread=v['spread'] if area else None)


def mobility(block):
    """Loss of modulation under persistent signed tangential load. Never infer a speed."""
    if len(block)!=CYCLE or not all(z for _,_,z in block):return 'UNKNOWN'
    values=[b/a if a>=FLOOR else None for a,b,_ in block]
    if all(r is None for r in values):return 'NO_LOAD'
    if sum(r is not None for r in values)<10:return 'MIXED'
    # Sufficiently flat signed traction ratio for a contiguous part of a probe cycle.
    # Never bridge an interruption, and abstain if the load is already gone.
    if values[-1] is None:return 'MIXED'
    for j in range(5):
        w=values[j:j+8]
        if None in w:continue
        limit=.008+min(.018,.00015/min(a for a,b,z in block[j:j+8]))
        if max(w)-min(w)<=limit and abs(sum(w)/8)>.20:
            return 'SLIDE_POS' if sum(w)>0 else 'SLIDE_NEG'
    return 'UNRESOLVED'
