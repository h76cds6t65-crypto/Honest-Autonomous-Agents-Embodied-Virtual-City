# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Public reference checks with an artificial indenter and no character mesh."""
import numpy as np
from check import fixture
from calibrate import calibrate
from field import Packet,Gauges
from coupled import Coupled
from field_watch import Reader,mobility
from field_bench import CASES,capture


def main():
    p=fixture('synthetic',.25)
    p.update(valid=np.ones((65,65),bool).tolist(),
             inner_mm=(np.array(p['outer_mm'])-2.-.05*np.sin(np.arange(65)/64)).tolist())
    c,foot=calibrate(p)
    m=Coupled(p)
    g=Gauges(m)
    # Rigid translation and infinitesimal rotation cannot produce strain.
    xyz=m.x
    v=np.c_[xyz[:,2],np.zeros(len(xyz)),-xyz[:,0]]
    for target,vec in [([0.,0.],v+.01),([.02,.03],xyz[:,2,None]*np.array([.03,0.,-.02]))]:
        all_gauges=np.zeros((g.B.shape[0],m.x.size))
        all_gauges[:,m.free]=g.B.toarray()
        # Test only the physical surface gauges. Lower gauges at the clamp are excluded.
        outer=(all_gauges@vec.ravel()).reshape(2,8,8,2)[0]
        assert np.max(abs(outer-target))<1e-12
    block=[(1.,.45,True)]*12
    assert mobility(block)=='SLIDE_POS'
    assert mobility(block[:-1]+[(1.,.45,False)])=='UNKNOWN'
    assert mobility([(0.,0.,True)]*12)=='NO_LOAD'
    assert mobility([(1.,.4*(-1)**i,True) for i in range(12)])=='UNRESOLVED'
    x=np.zeros(c.shape)
    good=Packet(c.site,0,x)
    for bad in (None,Packet('foreign',0,x),Packet(c.site,2,x),Packet(c.site,0,x+np.nan),
                Packet(c.site,0,x[0]),Packet(c.site,0,x+2)):
        eye=Reader(c,foot)
        assert eye.sample(bad)['fault'] and eye.sample(good)['load']=='UNKNOWN'
    for name in ['quiet','quiet_light','short_gap','long_gap','swift','air']:
        eye=Reader(c,foot)
        pairs=[(eye.sample(sample),reference)for sample,reference in capture(p,CASES[name])]
        assert not any(d['fault'] for d,r in pairs)
        assert not any(d['load']=='RELEASED' and r['active'] for d,r in pairs)
        events=[d['event'] for d,r in pairs if d['event']]
        if name=='air':assert not events
        else:assert events[0]=='ONSET' and events[-1]=='RELEASE'
        if name=='short_gap':assert 'RECONTACT' in events and events.count('RELEASE')==1
        if name=='long_gap':assert events.count('ONSET')==events.count('RELEASE')==2
        if name=='swift':
            assert any(d['motion']=='SLIDE_POS' for d,r in pairs[255:350])
        if name.startswith('quiet'):
            assert not any((d['motion'] or '').startswith('SLIDE') for d,r in pairs)
            assert all(d['load']==('HOLD' if name=='quiet' else 'LIGHT') for d,r in pairs[215:449])
    print('PASS synthetic field, invariance, data loss, dwell, sliding, temporary and lasting release')


if __name__=='__main__':main()
