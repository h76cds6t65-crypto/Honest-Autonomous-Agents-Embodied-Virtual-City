# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Fixed challenge set for pressure, slide, loss and reacquisition. Offline only."""
from dataclasses import dataclass
import math
from field import Gauges
from coupled import Coupled
from protocol import smooth

@dataclass(frozen=True)
class Challenge:
    travel:float=.117
    start:float=.467
    duration:float=.32
    mu:float=.45
    scale:float=1.
    depth:float=.045
    target:float=.045
    return_at:float=0.
    ramp:float=.12


CASES={
    'quiet':Challenge(travel=0.),
    'quiet_light':Challenge(travel=0.,depth=.013,target=.013),
    'stronger':Challenge(travel=-.132,mu=.63,target=.058),
    'weaker':Challenge(mu=.29,target=.021),
    'soft_pad':Challenge(scale=.87,target=.027),
    'firm_pad':Challenge(scale=1.13,target=.036,travel=-.144),
    'short_gap':Challenge(travel=0.,target=0.,ramp=.035,return_at=.598),
    'long_gap':Challenge(target=0.,ramp=.035,return_at=.713),
    'lift':Challenge(travel=-.08,target=0.,ramp=.09),
    'swift':Challenge(travel=.162,start=.564,duration=.137,target=.037),
    'creep':Challenge(travel=.078,start=.527,duration=.381,target=.034),
    'thin':Challenge(target=.0075,ramp=.139),
    'low_friction':Challenge(mu=.12,travel=-.132,target=.032),
    'frictionless':Challenge(mu=0.,travel=.132,target=.032),
    'air':Challenge(depth=0.,target=0.),
}


class ScaledPad(Coupled):
    def __init__(self,profile,case):
        self.modulus_scale=case.scale
        super().__init__(profile,mu=case.mu)

    def geometry(self,*args):
        x,t,top,area,k,m,inv,vol,free=super().geometry(*args)
        return x,t,top,area,k*self.modulus_scale,m,inv,vol,free


def stimulus(t,c):
    down=smooth((t-.065)/.207)*smooth((1.109-t)/.108)
    depth=c.depth+(c.target-c.depth)*smooth((t-.515)/c.ramp)
    if c.return_at:
        depth+=(c.depth-c.target)*smooth((t-c.return_at)/.047)
    probe=.0006*math.sin(2.*math.pi*40*t)*smooth((t-.30)/.05)*smooth((1.-t)/.05)
    return depth*down,c.travel*smooth((t-c.start)/c.duration)+probe


def capture(profile,case):
    m=ScaledPad(profile,case)
    g=Gauges(m)
    for i in range(720):
        truth=m.tick(i,*stimulus((i+1)/480,case))
        yield g.sample(i,m.u),truth
