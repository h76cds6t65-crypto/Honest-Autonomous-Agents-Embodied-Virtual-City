# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""One delayed, read-only probe on the source clock. No propagation into physiology."""
from streams import Observation,Intake,Route

class Delay:
    def __init__(self,owner,hz,site,field,unit,source,lag):
        if type(lag)!=int or lag<1:raise ValueError('lag')
        self.route=Route(site,'internal',field,source,source,'body',(unit,),(None,),lag,'simulated_readout')
        self.port=Intake(owner,hz,[self.route])
        self.lag=lag
        self.pending={}
        self.sent=-1
    def sample(self,t,value,rev=0):
        if type(t)!=int or t<0 or (t<self.sent) or type(rev)!=int:raise ValueError('sample order')
        if t<self.port.pending:raise ValueError('past')
        dest=t+self.lag
        queue=self.pending.setdefault(dest,[])
        if rev!=len(queue):raise ValueError('revision')
        queue.append(Observation(self.port.owner,self.route,self.port.hz,t,dest,(value,),
                                 arrival_kind='simulated',revision=rev))
        self.sent=t
    def read(self,t,fault=None):
        if t!=self.port.pending or type(t)!=int:raise ValueError('clock')
        rows=self.pending.pop(t,[])
        if not rows:
            self.port.accept(t,())
            return []
        out=[]
        for row in rows:
            envelope=fault(row) if fault else row
            obs,issues,new=self.port.accept(t,() if envelope is None else (envelope,),revision=row.revision)
            ok=bool(new and not issues)
            out.append(dict(sample=row.sample,arrival=t,revision=row.revision,
                      value=obs[self.route.key].values[0] if ok else None,
                      reason=None if ok else next(iter(issues.values()),'not_fresh')))
        return out
