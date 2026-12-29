# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline experiment. Optical markers, incremental joint angle, series elastic proxy.
Only the stimulus adapter can see the virtual plant. No reference labels in control.
"""
from dataclasses import dataclass
import math
from collections import deque
import numpy as np
from guided import PairControl,H

PULSE=84
TIMED=257
MODES=('cut','force','timed','fusion','delay','conflict','loss','joint','tendon','drop')
CASES={'early':(.415,18.,.45),'late':(.605,-18.,.45),'pull':(.510,18.,.45),
       'reverse':(.510,-18.,.45),'low':(.510,8.,.12),'zero':(.510,8.,0.),'still':(.510,0.,.45)}
@dataclass(frozen=True)
class Sense:
    step:int
    joint:tuple
    tendon:tuple
    optical:tuple
    skin:tuple

class Devices:
    """Rig angle encoder on a pivot driving a rigid linear shuttle, not a free hand.
    Model tendon line excursions from an offset pulley and stretch of a spring in
    parallel with a passive return element. Never convert FEM force labels into input.
    """
    def __init__(self,levers,mode,seed=729):
        self.L=np.asarray(levers)
        if self.L.shape!=(2,) or not np.all((self.L>10)&(self.L<40)):raise ValueError('levers')
        self.mode=mode
        self.rng=np.random.default_rng(seed)
        self.history=deque(maxlen=64)
        self.last_angle=np.zeros(2)
        self.extension=np.zeros(2)
        self.totals=np.zeros(3)
    def sample(self,i,depth,position,skin):
        # Sensor models see two moving markers. Common carriage drift is removed by subtraction.
        a=np.arcsin(depth/self.L)
        line=1.6*a # mm
        self.extension+=(line-self.extension)*(H/(H+.012))
        tension=800.*self.extension # micro-newton proxy per mm, no load feedback
        common=.015*math.sin(i*H*11)
        rng=self.rng
        def read(v,q):return np.rint((v+rng.normal(size=2)*q*.25)/q)*q
        encoder=read(a,2e-6)
        w=(encoder-self.last_angle)/H
        self.last_angle=encoder
        tendon=read(line,5e-6)
        stretch=read(self.extension,5e-6)
        obs=read(position+common,.0001)-read(common,.0001)
        self.totals=np.maximum(self.totals,[max(abs(encoder-a)),max(abs(stretch*800-tension)),max(abs(obs-position))])
        if i>=191:
            if self.mode=='conflict':obs[1]*=-1
            if self.mode=='loss':obs[:]=np.nan
            if self.mode=='joint':encoder[1]=np.nan
            if self.mode=='tendon':stretch[0]=np.nan
        self.history.append((i,encoder,w,tendon,stretch*800,obs))
        def past(n):return self.history[-min(i+1,n+1)]
        j=past(1);t=past(3)
        delay=24 if self.mode=='delay'and i>=191 else 4
        o=past(delay+(i%4))
        return Sense(i,(j[0],j[1],j[2]),(t[0],t[3],t[4]),(o[0],o[5]),tuple(skin))

class Decision:
    """Sensor-only intervention. Same fixed pulse for schedule or first qualified slip."""
    def __init__(self,mode):
        if mode not in MODES:raise ValueError(mode)
        self.mode=mode
        self.base=PairControl('cut' if mode=='cut'else 'force')
        self.trigger=None
        self.latch=None
        self.count=0
        self.window=deque(maxlen=13)
        self.internal=np.zeros(2)
    def update(self,b):
        i=b.step
        if i!=self.count:raise ValueError('packet order')
        self.count+=1
        j,a,w=b.joint;t,y,F=b.tendon;o,rel=b.optical
        # Local interoceptive history, a dimensionless leaky integral, no physiology claim.
        if np.isfinite(F).all():
            self.internal+=(F/5.-self.internal)*(H/(.15+H))
        self.window.append(rel)
        velocity=float(np.mean(rel-self.window[0])/(12*H))
        rate=velocity if np.isfinite(velocity) else None
        fault=None
        if any(q['fault'] or q['load']=='UNKNOWN'for q,_ in b.skin):fault='skin'
        elif not np.isfinite([a,w]).all() or i-j>2 or max(abs(a))>.006 or max(abs(w))>.12:fault='joint'
        elif not np.isfinite([y,F]).all() or i-t>4 or max(abs(F))>7.5:fault='tendon'
        elif not np.isfinite(rel).all() or i-o>8:fault='stale_or_missing'
        elif abs(rel[0]-rel[1])>.00065:fault='conflict'
        elif max(abs(y-1.6*a))>.00030:fault='kinematics'
        fuse=self.mode not in ('cut','force','timed')
        if fuse and fault and self.latch is None:
            self.latch=fault
            self.base.stop=i
        # Time gate derived from the actuator's correction interval, not external pull onset.
        if self.trigger is None and self.base.stop is None and 168<=i<=455-PULSE:
            if self.mode=='timed' and i==TIMED:self.trigger=i
            if (fuse and all(q['quality']=='DETECTED' for _,q in b.skin)
                    and rate is not None and abs(rate)>.035 and abs(np.mean(rel))>.002
                    and rate*np.mean(rel)>0):self.trigger=i
        if self.base.stop is None:
            on=self.trigger is not None and 0<=i-self.trigger<PULSE
            self.base.goal=22. if on else 16.
        self.base.update(i,b.skin)
        return rate,fault
