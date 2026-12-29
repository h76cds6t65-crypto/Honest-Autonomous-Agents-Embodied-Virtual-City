# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Both archived and live paired observations enter through the same gate."""
from dataclasses import replace
import numpy as np
from streams import Identity,Route,Observation,Intake,Physiology,stamp
from fusion import Decision,Sense

SITES=('right/index/distal','right/middle/distal')
def hand_id(run):
    return Identity(run,'Dragon','M','M14/pair','touch06-frame51')
def routes():
    for site in SITES:
        for kind,sense,source,shared,units,precision,age,grade in (
          ('skin','external','T05-grid','strain/'+site,('uN',),(None,),0,'calibrated_proxy'),
          ('joint','proprio','encoder','stroke/'+site,('rad','rad/s'),(2e-6,None),2,'kinematic_proxy'),
          ('tendon','proprio','spring','stroke/'+site,('mm','uN'),(5e-6,.004),4,'kinematic_proxy'),
          ('markers','external','marker/'+site,'guided-slider',('mm',),(.0001,),8,'quantized_proxy')):
            yield Route(site,sense,kind,source,shared,'pad-local',units,precision,age,grade)

def clean(x):
    return float(x) if x is not None and np.isfinite(x) else None

class Hand:
    def __init__(self,owner,mode='fusion',origin='simulated'):
        if owner!=hand_id(owner.run):raise ValueError('wrong body')
        self.port=Intake(owner,480,routes())
        self.ports=Physiology(owner,480)
        self.decision=Decision(mode)
        self.body=self.decision.base
        self.origin=origin
        self.reason=None
        self.n=0
        self.history_at=None
    def packet(self,b):
        # First availability derived from the 06 sampling schedule. Arrival is not a wall-clock reading.
        out=[]
        for j,site in enumerate(SITES):
            a,q=b.skin[j]
            def send(key,s,t,v,flags=(),status='OK'):
                out.append(Observation(self.port.owner,self.port.routes[site,key],480,s,t,
                    tuple(clean(x)for x in v),status,flags,self.origin))
            send('skin',b.step,b.step,[a['uN']],(a['load'],q['quality'],q['motion']),
                 a['fault']or ('missing'if a['load']=='UNKNOWN'else 'OK'))
            for key,values,lag in [('joint',b.joint,1),('tendon',b.tendon,3),('markers',b.optical,4)]:
                s=values[0]
                send(key,s,0 if s==0 else s+lag,[x[j]for x in values[1:]])
        return tuple(out)
    def unpack(self,i,m):
        def pair(key):
            x,y=[m[s,key]for s in SITES]
            return (x.sample,*(np.array(v) for v in zip(x.values,y.values)))
        skin=[]
        for site in SITES:
            a=m[site,'skin'];load,quality,motion=a.flags
            skin.append((dict(uN=a.values[0],fault=None,load=load),dict(quality=quality,motion=motion)))
        return Sense(i,pair('joint'),pair('tendon'),pair('markers'),tuple(skin))
    def check(self,m):
        issues={}
        for k in ('joint','tendon','markers'):
            if m[SITES[0],k].sample!=m[SITES[1],k].sample:issues[('pair',k)]='unsynchronized'
        for site in SITES:
            f=m[site,'skin'].flags
            if (len(f)!=3 or f[0]not in ('AIR','GAP','LIGHT','PRESS','HOLD','RELEASED') or
                f[1]not in ('DETECTED','BELOW_FLOOR') or f[2]not in
                (None,'UNRESOLVED','SLIDE_POS','SLIDE_NEG','UNKNOWN')):
                issues[site,'skin']='invalid_skin'
            a,w=m[site,'joint'].values
            y,t=m[site,'tendon'].values
            if abs(a)>.006 or abs(w)>.12:issues[site,'joint']='range'
            if abs(t)>7.5:issues[site,'tendon']='range'
            if abs(y-1.6*a)>.00030:issues[site,'tendon']='kinematics'
        if abs(m[SITES[0],'markers'].values[0]-m[SITES[1],'markers'].values[0])>.00065:
            issues['pair','markers']='conflict'
        return issues
    def update(self,i,observations):
        d=self.decision;ctl=self.body
        obs,issues,fresh=self.port.accept(i,observations,self.check)
        reason=','.join('/'.join(k)+'='+v for k,v in sorted(issues.items()))
        rate=None
        if issues and ctl.stop is None:
            self.reason=reason
            ctl.stop=i
            ctl.goal=16.
        if ctl.stop is None:
            # Delegate only accepted data. The original observer owns the thresholds.
            rate,flag=d.update(self.unpack(i,obs))
            self.history_at=i
            if ctl.stop is not None:self.reason=flag or 'contact_quality'
        self.n+=1
        seen={s:dict(load=o.flags[0],quality=o.flags[1],slip=o.flags[2])for (s,k),o in obs.items()
              if k=='skin'and (s,k)not in issues and len(o.flags)==3}
        return dict(at=stamp(i,480),apply_step=i+1,accepted=not issues,issues=reason or None,
                    contact=seen,used=sorted([list(k)for k in fresh]),trigger=d.trigger,
                    stop=ctl.stop,reason=self.reason,goal=float(ctl.goal),
                    action='RETREAT'if ctl.stop is not None else 'BOOST'if ctl.goal>16. else 'BASE',
                    offset=ctl.offset.tolist(),rate=rate,history=d.internal.tolist(),
                    history_at=self.history_at,history_valid=self.history_at==i and ctl.stop is None,
                    physiology={k:'UNCONNECTED' for k in self.ports.slots})

def inject(batch,kind,i):
    if i!=264 or kind=='normal':return batch
    result=[]
    for o in batch:
        k=o.route.name
        if k=='markers':
            if kind=='missing':continue
            if kind=='future':o=replace(o,sample=265)
            if kind=='stale':o=replace(o,sample=255,arrival=259)
            if kind=='repeat':o=replace(o,sample=256,arrival=260)
            if kind=='conflict' and o.route.site==SITES[1]:o=replace(o,values=(-o.values[0],))
        if k=='tendon'and kind in ('expired','changed'):
            o=replace(o,sample=259,arrival=262,values=(o.values[0],o.values[1]+float(kind=='changed')))
        result.append(o)
    return tuple(result)
