# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Typed, source-addressed offline observations. Epoch is an experiment, never a saved person."""
from dataclasses import dataclass,asdict
from fractions import Fraction
import math

def tick(i,hz,offset=1):
    if type(offset)!=int or offset not in (0,1) or type(i)!=int or i<0 or type(hz)!=int or hz<1:raise ValueError('clock')
    return Fraction(i+offset,hz)

def stamp(i,hz,offset=1):
    t=tick(i,hz,offset)
    return {'step':i,'hz':hz,'end_s':[t.numerator,t.denominator],
            'world_completed':int(t*120),'body_completed':int(t*10)}

@dataclass(frozen=True)
class Identity:
    run:str
    resident:str
    form:str
    instance:str
    revision:str
    def __post_init__(self):
        if any(type(v)!=str or not v.strip() for v in vars(self).values()) or self.form not in ('Q','S','M'):
            raise ValueError('identity')

@dataclass(frozen=True)
class Route:
    site:str
    sense:str
    name:str
    source:str
    shared:str
    frame:str
    units:tuple
    precision:tuple     # nominal steps only. None means not quantified
    max_age:int         # source ticks
    confidence:str     # provenance grade, not probability
    def __post_init__(self):
        if type(self.units)!=tuple or type(self.precision)!=tuple:raise ValueError('schema')
        if self.sense not in ('external','proprio','internal') or not self.units:raise ValueError('sense')
        if len(self.units)!=len(self.precision) or type(self.max_age)!=int or self.max_age<0:raise ValueError('spec')
        if not all(isinstance(v,str) and v for v in (self.site,self.source,self.name,self.shared,self.frame,self.confidence,*self.units)):
            raise ValueError('metadata')
        if any(x is not None and (not math.isfinite(x) or x<0)for x in self.precision):raise ValueError('precision')

    @property
    def key(self):return self.site,self.name

@dataclass(frozen=True)
class Observation:
    owner:Identity
    route:Route
    hz:int
    sample:int
    arrival:int
    values:tuple
    status:str='OK'
    flags:tuple=()
    arrival_kind:str='inferred'
    revision:int=0
    error_abs:tuple|None=None  # same units as values, None when the instrument has no bound
    @property
    def transit_ticks(self):return self.arrival-self.sample
    @property
    def event(self):
        return (self.owner.run,self.owner.resident,self.owner.form,self.owner.instance,
                self.owner.revision,*self.route.key,self.route.source,self.hz,self.sample,self.revision)

class Intake:
    """One sequenced stream per trial. Identical repeated values with a new sample ID are distinct.
    An accepted hold is usable but does not count as a new observation. No partial writes.
    """
    def __init__(self,owner,hz,routes):
        tick(0,hz)
        self.owner=owner;self.hz=hz;self.routes={}
        for r in routes:
            if r.key in self.routes:raise ValueError('alias')
            self.routes[r.key]=r
        if not self.routes:raise ValueError('empty')
        self.latest={};self.counts=dict.fromkeys(self.routes,0);self.pending=0;self.revision=-1
    def stage(self,i,batch,revision):
        if type(i)!=int or type(revision)!=int or not (
            (i==self.pending and revision==0) or (self.pending>0 and i==self.pending-1 and revision==self.revision+1)
        ):raise ValueError('order')
        obs={};issues={};fresh=[]
        for o in batch:
            k=o.route.key
            a=self.latest.get(k)
            if k in obs:
                if obs[k]!=o:issues[k]='conflicting_duplicate'
                continue
            obs[k]=o
            if o.owner!=self.owner or o.hz!=self.hz or type(o.hz)!=int or o.route!=self.routes.get(k):
                issues[k]='routing_or_units'
            elif type(o.revision)!=int or o.revision!=revision:issues[k]='revision'
            elif type(o.sample)!=int or type(o.arrival)!=int or min(o.sample,o.arrival)<0:
                issues[k]='clock'
            elif max(o.sample,o.arrival)>i:issues[k]='future'
            elif o.arrival<o.sample:issues[k]='impossible_arrival'
            elif o.arrival_kind not in ('inferred','simulated','recorded'):issues[k]='provenance'
            elif i-o.sample>o.route.max_age:issues[k]='stale'
            elif o.status!='OK':issues[k]='unavailable'
            elif not isinstance(o.flags,tuple) or not isinstance(o.values,tuple):issues[k]='payload'
            elif o.error_abs is not None and (
                not isinstance(o.error_abs,tuple) or len(o.error_abs)!=len(o.route.units)
                or any(v is not None and (type(v)not in(int,float) or not math.isfinite(v) or v<0)for v in o.error_abs)
            ):issues[k]='uncertainty'
            elif len(o.values)!=len(o.route.units) or any(type(x)not in (int,float) or not math.isfinite(x) for x in o.values):
                issues[k]='invalid_value'
            elif a and a.sample>o.sample:issues[k]='backwards'
            elif a and a.sample==o.sample and a.revision==o.revision:
                if a!=o:issues[k]='conflicting_duplicate'
            else:fresh.append(k)
        for k in self.routes.keys()-obs.keys():issues[k]='missing'
        return obs,issues,fresh
    def accept(self,i,batch,check=None,revision=0):
        obs,issues,fresh=self.stage(i,batch,revision)
        if not issues and check is not None:issues.update(check(obs))
        self.pending=i+1;self.revision=revision
        if not issues:
            for k in fresh:
                self.latest[k]=obs[k];self.counts[k]+=1
        return obs,issues,tuple(fresh if not issues else ())

class Physiology:
    """Read-only slots. Each binding declares a complete source vector and revision.
    No field layout, units, or subdivision of the 24-DPB system are invented here.
    """
    def __init__(self,owner,hz):
        self.owner,self.hz=owner,hz
        self.slots={'65D':None,'24-DPB':None}
    def bind(self,system,source,fields,age,modalities=None):
        if system not in self.slots or self.slots[system] is not None:raise ValueError('binding')
        if not fields or (system=='65D' and len(fields)!=65):raise ValueError('layout')
        if system=='24-DPB' and len(fields)!=24:raise ValueError('layout')
        routes=[Route(site,(modalities or {}).get(name,'internal'),system+'/'+name,source,source,'local',(unit,),(None,),age,'declared')
                for site,name,unit in fields]
        self.slots[system]=Intake(self.owner,self.hz,routes)
        return tuple(routes)
    def read(self,system,i,batch=(),revision=0):
        stream=self.slots[system]
        if stream is None:return {'status':'UNCONNECTED','value':None}
        obs,errors,_=stream.accept(i,batch,revision=revision)
        return {'status':'UNKNOWN','value':None} if errors else {'status':'OK','value':{k:o.values for k,o in obs.items()}}
