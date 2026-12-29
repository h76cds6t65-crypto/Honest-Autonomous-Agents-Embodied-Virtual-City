# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Synthetic fault and causal ordering tests for the observation boundary, no private geometry."""
from fusion import H,Sense,Decision,Devices
import numpy as np
def sample(i,x=0.,q='DETECTED',problem=None):
    skin=tuple((dict(uN=16.,load='HOLD',fault=None),dict(quality=q,motion=None))for _ in (0,1))
    z=np.zeros(2)
    j=(i,z,z);t=(i,z,z);o=(i,np.array([x,x]))
    if problem=='joint':j=(i-3,z,z)
    if problem=='tendon':t=(i-5,z,z)
    if problem=='stale_or_missing':o=(i-9,o[1])
    if problem=='conflict':o=(i,np.array([x,-x]))
    if problem=='kinematics':t=(i,z+.0005,z)
    if problem=='skin':skin[1][0]['fault']='lost'
    return Sense(i,j,t,o,skin)
def check():
    if not __debug__:raise RuntimeError('enable assertions')
    for fault in ('joint','tendon','stale_or_missing','conflict','kinematics','skin'):
        d=Decision('fusion')
        for i in range(260):
            d.update(sample(i,.004 if i>=194 else 0.,problem=fault if i==194 else None))
        assert d.base.stop==194 and d.latch==fault and d.trigger is None and not d.base.offset.any()
    for mode,want in [('cut',None),('force',None),('timed',257),('fusion',195)]:
        d=Decision(mode);goals=[]
        for i in range(480):
            d.update(sample(i,.004 if i>=195 else 0.))
            goals.append(d.base.goal)
        assert d.trigger==want and goals.count(22.)==(84 if want else 0)
        try:d.update(sample(479))
        except ValueError:pass
        else:raise AssertionError('duplicate sample')
    sensor=Devices([21.,22.],'fusion')
    d=Decision('fusion');trace=[]
    for i in range(864):
        depth=np.array([.041 if 60<=i<220 else 0.,.0])
        b=sensor.sample(i,depth,0.,sample(i).skin)
        d.update(b)
        trace.append([b.joint[1][0],b.joint[2][0],b.tendon[1][0],b.tendon[2][0],*d.internal])
    a=np.array(trace)
    assert a[61,1]>0 and a[221,1]<0
    assert a[63,2]>a[62,2] and a[223,2]<a[222,2]
    assert a[219,3]>a[63,3]>0 and a[219,3]>a[230,3]
    assert max(a[:,4])>.2 and abs(a[-1,4])<.001 and max(abs(a[:,5]))<.001
    # The synthetic jump is deliberately too fast to qualify for actuation.
    assert d.latch=='joint' and d.base.stop==61
    print('PASS_WITH_SCOPE | sensor lags, two directions, one-sided recovery, interlock, pulse, ordering')
if __name__=='__main__':check()
