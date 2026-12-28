# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Public non-character fixture. Frozen thresholds, quality guard, and normal transfer."""
from check import fixture
from calibrate import calibrate
from material import Calibrated
from material_bench import train,diagnostic
from field_bench import Challenge,capture
from field import Packet
from guided import PairControl
import numpy as np

def reject(f):
    try:f()
    except ValueError:return
    raise AssertionError('accepted invalid diagnostic')

def main():
    p=fixture('pair',.25)
    p.update(valid=np.ones((65,65),bool).tolist(),inner_mm=(np.array(p['outer_mm'])-2.).tolist())
    c,f=calibrate(p)
    model=train(p,c)
    a=diagnostic(p,1.055)
    estimate=model.identify(c,a)
    assert abs(estimate[1]-1.055)<.01
    reject(lambda:model.identify(c,a[1:]))
    reject(lambda:model.identify(c,a[:-1]))
    reject(lambda:model.identify(c,diagnostic(p,1.32)))
    reject(lambda:Calibrated(c,f,('wrong',*estimate[1:])))
    bad=a.copy();bad[3]=Packet(c.site,3,a[3].strain+np.nan)
    reject(lambda:model.identify(c,bad))
    eye=Calibrated(c,f,estimate)
    errors=[]
    for x,r in capture(p,Challenge(scale=1.055)):
        d=eye.sample(x)
        if r['active']:errors.append([abs(d[k]-r['normal_N']*1e6) for k in ('normal','uN')])
    s=np.mean(errors,axis=0)
    assert s[1]<.5*s[0]
    for wrong in [None,Packet(c.site,1,a[0].strain),bad[3]]:
        eye=Calibrated(c,f,estimate)
        assert eye.sample(wrong)['fault'] and eye.sample(a[0])['uN'] is None
    ok=(dict(fault=None,uN=4.,load='LIGHT'),dict(quality='DETECTED',motion=None))
    weak=(ok[0],dict(quality='BELOW_FLOOR',motion=None))
    for bad in [weak,(dict(fault='missing'),{}),(ok[0],dict(quality='UNKNOWN'))]:
        ctrl=PairControl('adaptive')
        ctrl.update(168,[ok,ok]); z=ctrl.offset.copy()
        assert np.all(z>0)
        ctrl.update(169,[bad,ok]);ctrl.update(170,[ok,ok])
        assert ctrl.stop==169 and np.array_equal(z,ctrl.offset)
    print('PASS independent fixture, range, routing, length, finite data, fit, faults and quality latch')
if __name__=='__main__':main()
