# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Separate limiting cases for nonlinearity, slip and bad inputs, never tissue measurements."""
import json, csv, sys
from pathlib import Path
import numpy as np
from fem import Patch, Specimen
from arm import ArmSector
from experiment import require,save

def constitutive():
    # Exact incompressible uniaxial stretch. Compare nominal stress to its tangent.
    mu=4000.
    result=[]
    for l in [.80,.9,.98,1.,1.02,1.1,1.2]:
        A=np.diag([l,l**(-.5),l**(-.5)])
        W=lambda x:.5*mu*(x*x+2/x-3.)
        P=mu*(l-l**-2)
        dW=(W(l+1e-6)-W(l-1e-6))/2.e-6
        require(abs(P-dW)<1.e-5 and abs(np.linalg.det(A)-1)<1.e-12,'stress or volume')
        result.append(dict(stretch=l,stress_Pa=P,energy_Pa=W(l),tangent_Pa=3*mu*(l-1),
                           det=float(np.linalg.det(A))))
    return result

def slider(rows,friction):
    # Prescribed tangential excursion, one-way normal load from the computed platen.
    k=400.
    slip=0.
    previous=0.
    energy=0.
    work=0.
    dissipated=0.
    peak=total=0.
    for row in rows:
        t=float(row['t_s'])
        cap=friction*float(row['total_normal_N'])
        x=.0015*np.sin(2*np.pi*2*(t-.2)) if .2<t<.7 else 0.
        force=min(max(k*(x-slip),-cap),cap)
        new_slip=x-force/k
        new_energy=.5*force**2/k
        delta=force*(x-previous)
        loss=force*(new_slip-slip)
        require(loss>=-1.e-13 and new_energy-energy+loss<=delta+1.e-13,'slider work')
        work+=delta
        dissipated+=loss
        peak=max(peak,abs(force))
        total+=abs(new_slip-slip)
        slip,previous,energy=new_slip,x,new_energy
    return dict(mu=friction,k_N_m=k,peak_N=peak,total_slide_mm=total*1000,
                dissipated_J=dissipated,external_work_J=work,residual_J=energy)

def controls(output):
    bad=0
    for action in [lambda:Patch(3,.01),lambda:Patch(4,0),lambda:Patch(4,.01,Specimen(nu=.5)),
                   lambda:Patch(4,.01).step(float('nan')),lambda:Patch(4,.01).step(-.008),
                   lambda:Patch(4,.01).step(.001,[0.,float('inf'),0.])]:
        try:action()
        except ValueError:bad+=1
        else:raise AssertionError('bad input accepted')
    m=Patch(4,1/240)
    u=np.zeros_like(m.u)
    u[m.q]=-.03
    bad_bound=m.injectivity_bound(u)
    require(m.injectivity_bound(m.u)<1 and bad_bound>=1,'fold must fail')
    # Reproduce the old copy-on-ravel failure on a non-C-contiguous array.
    a=np.zeros_like(m.x,order='F')
    a.ravel()[m.free]=1.
    require(not a.any() and np.all(m.expand(np.ones_like(m.u)).ravel()[m.free]==1.),'scatter control')
    with (output/'trace.csv').open() as f:rows=list(csv.DictReader(f))
    slip=[slider(rows,j) for j in [0.,.3]]
    require(slip[0]['peak_N']==0 and slip[1]['dissipated_J']>0,'sliding controls')
    # Different history, same depth. Keep the load over an additional interval.
    slow=Patch(4,1/240)
    fast=Patch(4,1/240)
    for i in range(1,121):
        slow.step(-.0006*min(1.,i/80))
        fast.step(-.0006*min(1.,max(0.,(i-105)/12)))
    h=[float(m.p.sum()) for m in (slow,fast)]
    require(h[1]>h[0] and np.max(abs(slow.u[slow.q]-fast.u[fast.q]))<1.e-11,'time dependence')
    report=dict(invalid_inputs_rejected=bad,folded_negative_bound=bad_bound,
        scatter_control='PASS',slow_fast_N=h,one_way_slip=slip,uniaxial_neo_hookean=constitutive())
    save(output/'controls.json',report)
    print('controls',bad,bad_bound,h,slip[1])
if __name__=='__main__':controls(Path(sys.argv[1]))
