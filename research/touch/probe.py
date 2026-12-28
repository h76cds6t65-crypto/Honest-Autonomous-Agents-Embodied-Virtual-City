# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Causal bench readout and interventions. Simulated skin strains only."""
from dataclasses import dataclass, asdict
import math
import numpy as np
from protocol import smooth
from shear import Strip

@dataclass(frozen=True)
class Skin:
    site:str
    step:int
    gamma_outer:float
    deep_shear:float
    sustained:float

class Readout:
    """Fixed 40 Hz interrogation. Four baseline cycles under a settled normal stroke.
    No displacement, speed, force, yield flag or friction coefficient is supplied.
    """
    def __init__(self,site,hz,cycles=1):
        if not site or hz not in (240,480,960):raise ValueError('sensor')
        self.site=site
        if cycles not in (1,2):raise ValueError('cycles')
        self.cycles=cycles
        self.period=hz//40
        self.prev=[0.]*self.period
        self.step=0
        self.block=[]
        self.ref=[]
        self.low=0
        self.sign=0
        self.first=None
        w=2*math.pi/self.period
        v=np.arange(2,self.period)*w
        self.project=np.linalg.pinv(np.stack([np.cos(v),np.sin(v)],1))/(4*math.sin(w/2)**2)
        if self.cycles==2:
            t=np.arange(1,2*self.period+1)/self.period
            angle=t*2*math.pi
            # Fit a constant, linear and quadratic drift alongside the two harmonics.
            columns=np.stack([np.cos(angle),np.sin(angle),np.ones_like(t),t,t*t],1)
            self.project=np.linalg.pinv(columns)[:2]
    def ingest(self,s):
        if (type(s) is not Skin or s.site!=self.site or type(s.step)!=int or s.step!=self.step
            or not all(math.isfinite(x)for x in (s.gamma_outer,s.deep_shear,s.sustained))
            or s.sustained<0):raise ValueError('invalid sensory sample')
        self.step+=1
        self.block.append(s.gamma_outer)
        if len(self.block)<self.period:return None
        # Remove offset and linear creep, fit the sinusoidal component on one completed cycle.
        y=np.diff(self.block,2) if self.cycles==1 else np.asarray(self.prev+self.block)
        amp=float(np.linalg.norm(self.project@y))
        self.prev=self.block
        self.block=[]
        cycle=self.step//self.period
        ratio=None
        if 15<=cycle<=18:
            self.ref.append((amp,s.deep_shear,s.sustained))
        if not 19<=cycle<=38:
            state='REFERENCE' if 15<=cycle<=18 else 'OUTSIDE'
            self.low=self.sign=0
        else:
            base,bias,pressed=np.mean(self.ref,axis=0)
            if (base<1.e-6 or pressed<1.e-6 or not .65*pressed<s.sustained<1.5*pressed
                or np.ptp(np.array(self.ref)[:,0])>.3*base):
                self.low=self.sign=0
                state='UNKNOWN'
            else:
                ratio=float(amp/base)
                change=s.deep_shear-bias
                if ratio>.65:
                    self.sign=self.low=0
                elif ratio<.35 and abs(change)>4.e-6:
                    self.low+=1
                    if self.low>=2 and self.sign==0:self.sign=1 if change>0 else -1
                else:self.low=0
                state='SLIDE' if self.sign else ('COUPLED' if ratio>.65 else 'UNCERTAIN')
                if self.sign and self.first is None:self.first=s.step
        return dict(response=amp,ratio=ratio,state=state,direction=self.sign)

@dataclass(frozen=True)
class Trial:
    distance:float=.14
    start:float=.50
    duration:float=.25
    depth:float=.05
    mu:float=.45
    amplitude:float=.0006
    hz:int=480
    n:int=8
    control:str='observe'
    noise:float=0.
    fault:bool=False
    cycles:int=1

def normal(t,case):
    return case.depth*smooth((t-.1)/.2)*smooth((1.10-t)/.10)

def motion(t,c):
    return c.distance*smooth((t-c.start)/c.duration)

def position(t,c,trip):
    if trip is None or c.control=='observe':return motion(t,c)
    # Continue with a 25 ms linear reduction of last sampled velocity.
    start=(trip+1)/c.hz
    vel=(motion(start,c)-motion(start-1/c.hz,c))*c.hz
    ramp=min(.025,max(0.,t-start))
    return motion(start,c)+vel*ramp*(1.-ramp/.05)

def run(profile,c=Trial(),watch=None,restart=None):
    if c.control not in ('observe','feedback','cut'):raise ValueError('mode')
    m=Strip(profile,hz=c.hz,n=c.n,mu=c.mu)
    eye=Readout(profile['site'],c.hz,c.cycles)
    rng=np.random.default_rng(133)
    rows=[]
    received=None
    diagnostic=[]
    for i in range(c.hz*3//2):
        t=(i+1)/c.hz
        x=position(t,c,received)
        dither=c.amplitude*math.sin(2*math.pi*40*t)*smooth((t-.3)/.05)*smooth((1.-t)/.05)
        if c.fault and t>.825:dither=0.
        r=m.tick(i,normal(t,c),x+dither)
        r['bulk_mm']=x
        value=r['gamma_outer']+float(rng.normal())*c.noise
        packet=Skin(r['site'],i,value,r['deep_shear'],r['sustained'])
        r['read_gamma']=value
        r['sample']=eye.ingest(packet)
        # Separate diagnostic for the interrogation source, never the gross drive.
        # This idealized displacement monitor is NOT a skin signal.
        diagnostic.append(dither)
        r['probe_ok']=None
        if r['sample'] is not None:
            r['raw_state']=r['sample']['state']
            if 15<=eye.step//eye.period<=38:
                r['probe_ok']=.0010<=max(diagnostic)-min(diagnostic)<=.0014
                if not r['probe_ok']:
                    r['sample']=dict(r['sample'],state='UNKNOWN',direction=0)
            diagnostic.clear()
            if c.control!='cut' and received is None and r['sample']['state']=='SLIDE':
                received=i
        # Cut only the wire to the bench drive. Sensor and monitor keep running.
        r['received']=received
        if watch is not None:watch(m,r)
        rows.append(r)
        if restart is not None and i+1==restart:
            import json
            saved=json.loads(json.dumps(m.snapshot(),allow_nan=False))
            m=Strip(profile,hz=c.hz,n=c.n,mu=c.mu)
            m.resume(saved)
    return rows

def events(rows):
    out=[]
    for r in rows:
        s=r['sample']
        if s and s['state']=='SLIDE' and (not out or 'returned_s' in out[-1]):
            out.append(dict(on_s=r['time_s'],direction=s['direction']))
        if s and s['state']=='COUPLED' and out and 'returned_s' not in out[-1]:
            out[-1]['returned_s']=r['time_s']
    return out

def mechanical_windows(rows,hz):
    """Score after the run, independently of the observer. Ignore loading and unloading."""
    p=hz//40
    out=[]
    for cycle in range(19,39):
        part=rows[(cycle-1)*p:cycle*p]
        frac=sum(r['slip_load_fraction']for r in part)/p
        speed=sum(r['weighted_abs_slip_mm']for r in part)*40
        label='slide' if frac>=.8 and speed>=.02 else 'coupled' if frac<=.01 and speed<=.002 else 'mixed'
        out.append(dict(time_s=part[-1]['time_s'],fraction=frac,speed_mm_s=speed,label=label,**part[-1]['sample']))
    return out
