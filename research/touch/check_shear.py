# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Self-contained checks, no character data."""
from check import fixture
from probe import *
from pad import AreaPad
import json

def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('invalid input accepted')

def main():
    a,b=fixture('a',.25),fixture('b',.40)
    pad=Strip(a)
    # Engineering shear, rigid translation and infinitesimal rigid rotation.
    U=pad.x*0.
    U[:,0]=.004*pad.x[:,2]
    assert np.allclose(pad.strain(U),.004,rtol=0,atol=1e-13)
    U[:,2]=-.004*pad.x[:,0]
    assert np.max(abs(pad.strain(U)))<1.e-13
    assert np.max(abs(pad.strain(U+1)))<1.e-10
    free=Strip(a,mu=0)
    old=AreaPad(a)
    for i in range(144):
        d=normal((i+1)/480,Trial())
        r=free.tick(i,d,i*.001)
        ref=old.tick(i,d)
        assert abs(r['normal_N']-ref['normal_N'])<1e-10
        assert r['shear_N']==0 and r['friction_J']==0
    hold=run(a,Trial(distance=0))
    forward=run(a,Trial())
    fault=run(a,Trial(fault=True))
    backward=run(a,Trial(distance=-.14))
    cut=run(a,Trial(control='cut'))
    closed=run(a,Trial(control='feedback'))
    assert not events(hold)
    for rows,sgn in [(forward,1),(backward,-1)]:
        event,=events(rows)
        assert event['direction']==sgn and .50<event['on_s']<.75<event['returned_s']<=.85
        assert not rows[-1]['active'] and rows[-1]['shear_N']==0
        assert all(x['solver_error_m']<=1e-14 and x['excess_J']<=1e-14 and x['cone_error_N']<1e-13 for x in rows)
    assert any(x.get('raw_state')=='SLIDE' and x['sample']['state']=='UNKNOWN' for x in fault)
    assert cut==[dict(r,received=None)for r in forward]
    stop=closed[-1]['received']
    assert closed[:stop+1]==forward[:stop+1] and closed[stop+1]['bulk_mm']<forward[stop+1]['bulk_mm']
    assert sum(x['friction_J']for x in closed)<sum(x['friction_J']for x in cut)
    assert run(a,Trial(),restart=301)==forward
    # Two channels share their legacy number. Interleave the strain samples.
    A,B=Readout('a',480),Readout('b',480)
    other=Strip(b)
    for i,r in enumerate(forward):
        z=other.tick(i,0)
        u=A.ingest(Skin('a',i,r['gamma_outer'],r['deep_shear'],r['sustained']))
        w=B.ingest(Skin('b',i,z['gamma_outer'],z['deep_shear'],z['sustained']))
        assert u==r['sample'] and (w is None or w['state']!='SLIDE')
    assert B.first is None and A.first==stop
    cp=json.loads(json.dumps(pad.snapshot()))
    reject(lambda:Strip(b).resume(cp))
    reject(lambda:Strip(a,mu=0).resume(cp))
    cp['data']['strip'][0]=1
    reject(lambda:Strip(a).resume(cp))
    reject(lambda:A.ingest(Skin('b',720,0,0,0)))
    reject(lambda:A.ingest(Skin('a',720,math.nan,0,0)))
    reject(lambda:A.ingest(Skin('a',721,0,0,0)))
    reject(lambda:A.ingest(forward[-1]))
    reject(lambda:pad.tick(0,.05,.201))
    reject(lambda:pad.tick(0,math.nan))
    reject(lambda:Strip(a,mu=-.1))
    print('PASS_WITH_SCOPE | shear, release, frictionless limit, forward/reverse, monitor, cut, restart, routing, 10 guards')
if __name__=='__main__':main()
