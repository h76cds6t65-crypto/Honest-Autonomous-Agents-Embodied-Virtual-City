# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline paired experiments. Only standards supply reference forces during fitting."""
import numpy as np
from field_bench import Challenge,ScaledPad,CASES
from field import Gauges,Packet
from material import STEPS,stroke,Transfer

STANDARDS=(.8,.9,1.,1.1,1.2)
HELD=(.83,.94,1.055,1.17)
TESTS={
  'rise':Challenge(depth=.022,target=.050,ramp=.274,travel=0.),
  'fall':Challenge(depth=.054,target=.017,ramp=.302,travel=-.109),
  'light':Challenge(depth=.013,target=.013,travel=0.),
  'edge_i':Challenge(depth=.045,target=.036,travel=-.144),
  'edge_m':Challenge(depth=.022,target=.019,travel=.115),
  'weak':Challenge(mu=.12,travel=-.132,target=.032),
  'gap':CASES['short_gap'],
  'zero':CASES['frictionless'],
  'air':CASES['air'],
}
def diagnostic(profile,scale,standard=False,sigma=0.,seed=1785):
    m=ScaledPad(profile,Challenge(scale=scale))
    g=Gauges(m)
    inputs=[]; ref=[]
    rng=np.random.default_rng(seed)
    for i in range(STEPS):
        state=m.tick(i,stroke(i),0.)
        a=g.sample(i,m.u)
        if sigma:a=Packet(a.site,i,a.strain+rng.normal(0.,sigma,a.strain.shape))
        inputs.append(a)
        if standard:ref.append(state['normal_N']*1e6)
    return (inputs,ref) if standard else inputs

def train(profile,cal):
    return Transfer.fit(cal,(diagnostic(profile,x,True) for x in STANDARDS))
