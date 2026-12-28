# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""A self-contained pair of parabolic fixtures. Does not load private geometry."""
from protocol import *
from channels import isolation
def fixture(site,curvature):
    x,y=(np.indices((65,65))-32)/16
    return dict(site=site,receptor=1008,outer_mm=(-.05*(x*x+y*y)).tolist(),
                obstacle_mm=(.005+curvature*(x*x+y*y)).tolist())
def check():
    a,b=fixture('test/A',.25),fixture('test/B',.40)
    assert a['receptor']==b['receptor']
    cases={mode:run(a,mode,hz=240)[0]for mode in ['hover','gentle','press','fast','feedback','cut']}
    h,g,p,f,l,c=cases.values()
    assert h['peak_force_N']==h['peak_sustained']==0 and h['onset_s']is None
    assert 0<g['peak_sustained']<p['peak_sustained']
    assert f['change_rise']>p['change_rise']>0>p['change_fall']
    assert p['held_sustained']>0 and abs(p['held_change'])<p['change_rise']*.15
    assert c==p and l['trip_s'] is not None and l['impulse_Ns']<p['impulse_Ns']
    assert p['residual_mm']<.001 and p['max_energy_excess_J']<=1e-10
    result=isolation(a,b,240)
    assert result['cross_talk']==result['mismatches']==0 and result['guarded']==4
    assert all(result[k]>0 for k in ['a_only','b_only','quiet','both'])
    state=state_test(a,b)
    assert state['replayed']==414 and len(state['rejected'])==8
    # A constant normal gradient has the same mean in either layer.
    pad=AreaPad(a)
    assert np.allclose(pad.carrier@(-.01*pad.x[:,2]),[.01,.01],atol=1e-14,rtol=0)
    assert np.allclose(pad.carrier@np.ones(len(pad.x)),0.,atol=1e-9,rtol=0)
    # Identical surface compliance, same node locations. Integration and nodal fixture must agree.
    rigid=Pad(a);qp=AreaPad(a,resolution=8,stiffness=1e18)
    for j in range(40):
        x=rigid.tick(j,.001*(j+1));y=qp.tick(j,.001*(j+1))
        assert abs(x['normal_N']-y['normal_N'])<1.e-10
    print('PASS_WITH_SCOPE | synthetic pads, transfer, stimulus, feedback, isolation, restart')
if __name__=='__main__':check()
