# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Public synthetic regression. No model data or private channels."""
import numpy as np
from check import fixture
from shear import Strip
from coupled import Coupled
from drive import Case,experiment,Monitor,Skin
from load_watch import LoadWatch


def main():
    a=fixture('rig',.25)
    p=dict(a,inner_mm=(np.array(a['outer_mm'])-2.).tolist(),valid=np.ones((65,65),bool).tolist())
    m=Coupled(p)
    base=Strip(a)
    assert np.max(abs(m.x-base.x))<1e-17 and np.allclose(m.H,base.H)
    assert np.array_equal(m.press_area,base.press_area)
    for i in range(144):
        d=min(.05,i*.0005)
        q=m.tick(i,d,i*.00025)
        r=base.tick(i,d,i*.00025)
        for k in ['normal_N','shear_N','outer_strain','inner_strain','gamma_outer']:
            assert abs(q[k]-r[k])<1.e-9
    for key,val in [('inner_mm',None),('valid',False),('inner_mm',0.)]:
        bad=np.array(p[key]);bad[32,32]=val
        try:Coupled(dict(p,**{key:bad.tolist()}))
        except ValueError:pass
        else:raise AssertionError('invalid boundary accepted')
    # Curved variable depth, with both surface coordinates checked.
    p['inner_mm']=(np.array(p['inner_mm'])-np.arange(65)[:,None]/128).tolist()
    m=Coupled(p)
    assert np.allclose(m.x[m.top,2]*1000-2,np.array(p['outer_mm'])[::8,::8].ravel())
    assert np.allclose(m.x[m.top-4,2]*1000-2,np.array(p['inner_mm'])[::8,::8].ravel())
    g=Monitor('rig',480)
    assert g.sample(Skin('rig',0,1.,1.,1.),float('nan'))['fault']=='compression'
    assert g.sample(Skin('rig',1,1.,1.,1.),.01)['state']=='UNKNOWN'
    for fault in ('drop','route','freeze','probe'):
        A=experiment(p,Case(fault=fault,live=True))
        B=experiment(p,Case(fault=fault))
        k=A[-1]['brake']
        assert A[-1]['reason']=='FAULT' and A[k]['t']<=.575
        assert all(a['bulk_mm']==b['bulk_mm'] for a,b in zip(A[:k+1],B[:k+1]))
        assert A[k+1]['bulk_mm']<B[k+1]['bulk_mm'] and A[-1]['bulk_mm']<.03
        assert all(a['decision']['state']=='UNKNOWN' for a in A[k:])
        assert not A[-1]['active']
    for dist in [0.,.14]:
        w=LoadWatch()
        rows=experiment(p,Case(target=0.,distance=dist))
        votes=[w.update(a['decision']) for a in rows]
        assert 'RELEASE' in votes
        assert not any(v=='RELEASE' and a['active'] for a,v in zip(rows,votes))
    print('PASS synthetic geometry, equivalence, invalid inputs, latch, braking and release')


if __name__=='__main__':main()
