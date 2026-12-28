# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline two opposed local pads on a constrained, horizontally guided test piece.
Guide carries gravity and normal imbalance. Common x axes, independently driven strokes.
"""
import math,copy
import numpy as np
from field import Gauges,Packet
from material import Calibrated
from field_quality import Quality
from check_quality import blank
from field_bench import ScaledPad,Challenge
from protocol import smooth

H=1/480
MASS=.0002
DAMPING=.04
TARGET=16.
MODES=('cut','force','adaptive')
START={'weak':(.033,.019),'strong':(.052,.033),'steady':(.041,.025)}

class PairControl:
    """Only two sensor readings and a clock. Changes are effective on the following tick."""
    def __init__(self,mode):
        if mode not in MODES:raise ValueError(mode)
        self.mode=mode
        self.goal=TARGET
        self.stop=None
        self.offset=np.zeros(2)
        self.fired=0
    def update(self,i,obs):
        if self.stop is not None:return
        if len(obs)!=2 or any(r['fault'] for r,q in obs):
            self.stop=i
            return
        if self.mode=='cut' or not 168<=i<480:return
        if any(q['quality']!='DETECTED' or r['load'] not in ('LIGHT','HOLD','PRESS')
               for r,q in obs):
            self.stop=i
            return
        # Ignore votes after the correction interval. Opposite directions cannot
        # command a common squeeze on this 1-D fixture.
        if i>=456:return
        votes={q['motion'] for _,q in obs if (q['motion'] or '').startswith('SLIDE')}
        if self.mode=='adaptive' and len(votes)==1:
            self.goal=min(26.,self.goal+4.)
            self.fired+=1
        v=np.array([r['uN']for r,q in obs])
        self.offset=np.clip(self.offset+np.clip((self.goal-v)*.000018,-.00012,.00012),-.015,.015)

def step(pads,i,depth,x,v,drive,dither):
    """Backward Euler. Solve common speed and both local tractions together.
    Each trial tick assigns fresh arrays (Strip.tick), no in-place state mutations.
    """
    vel=v
    prev=None
    for j in range(15):
        pos=x+H*vel
        trial=[copy.copy(m) for m in pads]
        data=[m.tick(i,float(d),float(pos*1000+dither))for m,d in zip(trial,depth)]
        res=MASS*(vel-v)/H+DAMPING*vel+sum(r['shear_N']for r in data)-drive
        if abs(res)<1e-12:
            return trial,data,pos,vel,res,j+1
        slope=(MASS/H+DAMPING) if prev is None else (res-prev[1])/(vel-prev[0])
        if not math.isfinite(slope) or slope<=0:raise RuntimeError('contact tangent')
        prev=(vel,res)
        vel-=res/slope
    raise RuntimeError('velocity residual')

def run(profiles,calibrations,scales,start,mode,pull_uN,fault='',mu=.45):
    if fault not in ('','drop','frozen','route','probe'):raise ValueError('fault')
    ctl=PairControl(mode)
    pads=[ScaledPad(p,Challenge(scale=k,mu=mu))for p,k in zip(profiles,scales,strict=True)]
    gauges=[Gauges(p)for p in pads]
    eyes=[(Calibrated(c,f,g),Quality(c,f,blank(c,0.,541)))for c,f,g in calibrations]
    out=[];x=v=0.;energy=0.
    if len(pads)!=len(eyes) or len(eyes)!=2:raise ValueError('pair')
    for i in range(864):
        t=(i+1)*H
        depth=(np.asarray(START[start])+ctl.offset)*smooth((t-.045)/.21)*smooth((1.14-t)/.135)
        if ctl.stop is not None:
            # A fixed retreat after a latched fault. Non-increasing strokes until release.
            # No estimate is trusted to re-arm. Loss of grasp remains possible.
            ceiling=np.maximum(0.,last_depth-(.00012 if i-ctl.stop<=16 else 0.))
            depth=np.minimum(depth,ceiling)
        last_depth=depth.copy()
        drive=pull_uN*1e-6*smooth((t-.51)/.045)*smooth((.807-t)/.052)
        # Paired local micro-excitation is separate from the external load.
        pulse=.0006*math.sin(2*math.pi*40*t)*smooth((t-.27)/.05)*smooth((.98-t)/.05)
        if fault=='probe' and i>=191:pulse=0.
        pads,rows,pos,vel,res,nit=step(pads,i,depth,x,v,drive,pulse)
        e=.5*MASS*vel**2+sum(r['energy_J']for r in rows)
        work=drive*(pos-x)+sum(r['work_J']-r['shear_N']*(pos-x) for r in rows)
        loss=DAMPING*H*vel**2+sum(r['friction_J'] for r in rows)
        excess=e-energy+loss-work
        if excess>2.1e-14:raise RuntimeError('energy')
        x,v,energy=pos,vel,e
        entries=[];obs=[]
        for k,(m,z,(eye,quality),r) in enumerate(zip(pads,gauges,eyes,rows,strict=True)):
            p=z.sample(i,m.u)
            if k==0 and i==190:frozen=p.strain.copy()
            if k==0 and i>=191:
                if fault=='frozen':p=Packet(p.site,i,frozen)
                if i==191 and fault=='route':p=Packet(gauges[1].site,i,p.strain)
                if i==191 and fault=='drop':p=None
            ok=not(fault=='probe' and i>=191)
            a=eye.sample(p,valid=ok,probe_ok=ok)
            q=quality.sample(p,valid=ok,probe_ok=ok)
            obs.append((a,q))
            entries.append([r['stroke_mm'],r['normal_N']*1e6,a['uN'],r['weighted_abs_slip_mm'],
                r['active'],a['load'],q['motion'],q['quality'],a['fault'],r['outer_strain'],
                r['inner_strain'],r['shear_N'],r['solver_error_m'],r['cone_error_N'],r['slip_load_fraction']])
        ctl.update(i,obs)
        out.append([i,t,x*1000,v,drive,ctl.goal,ctl.stop,ctl.fired,excess,res,nit,work,loss,e,pulse,*entries])
    return out
