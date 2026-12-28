# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline pressure stimulus and signal-only release experiments."""
from pad import *
def smooth(t):
    a=max(0.,min(1.,t))
    return a*a*(3.-2.*a)
def drive(t,depth=0.05,fast=False):
    duration=.05 if fast else .20
    return depth*smooth((t-.30+duration)/duration)*smooth((.70-t)/.10)
def control(t,trip,hz):
    if trip is None:return drive(t)
    # The controller can change only the following commands. No saved trajectory rewrite.
    start=(trip+1)/hz
    return drive(start)*smooth((start+.10-t)/.10)
def sample(m,stop,mode):
    j=m.count;t=(j+1)/m.hz
    travel=control(t,stop.trip,m.hz) if stop else drive(t,{'hover':0.,'gentle':.025}.get(mode,.05),mode=='fast')
    row=m.tick(j,travel)
    if stop:stop.observe(row['site'],j,0. if mode=='cut' else row['sustained'])
    row['trip']=None if not stop else stop.trip
    return row
def run(profile,mode='press',hz=480,n=8,record=False):
    if mode not in ('hover','gentle','press','fast','feedback','cut'):raise ValueError(mode)
    m=AreaPad(profile,hz,n)
    stop=Stop(m.site) if mode in ('feedback','cut') else None
    trace=[]
    minJ=1.;max_grad=0.
    for j in range(5*hz//4):
        row=sample(m,stop,mode)
        if record:
            F=m.deformation()
            minJ=min(minJ,float(np.linalg.det(F).min()))
            max_grad=max(max_grad,float(np.linalg.norm(F-np.eye(3),axis=(1,2)).max()))
        trace.append(row)
    def seq(k):return np.array([r[k]for r in trace])
    live=[r for r in trace if r['active']]
    result=dict(samples=len(trace),hz=hz,onset_s=live[0]['time_s']if live else None,
       last_contact_s=live[-1]['time_s']if live else None,
       trip_s=(stop.trip+1)/hz if stop and stop.trip is not None else None,
       max_mm=float(max(seq('stroke_mm'))),peak_force_N=float(max(seq('normal_N'))),
       impulse_Ns=float(seq('normal_N').sum()/hz),peak_outer=float(max(seq('outer_strain'))),
       peak_inner=float(max(seq('inner_strain'))),peak_sustained=float(max(seq('sustained'))),
       change_rise=float(max(seq('change_per_s'))),change_fall=float(min(seq('change_per_s'))),
       held_sustained=trace[hz//2-1]['sustained'],held_change=trace[hz//2-1]['change_per_s'],
       peak_area_mm2=float(max(seq('nominal_area_mm2'))),final_sustained=trace[-1]['sustained'],
       max_violation_mm=float(max(seq('penetration_mm'))),max_energy_excess_J=float(max(seq('excess_J'))),
       residual_mm=float(np.linalg.norm(m.expand(m.u),axis=1).max()*1e3),work_J=m.history,
       min_J=minJ if record else None,gradient_bound=max_grad if record else None)
    return result,trace

def screen(profile):
    # Identical 40-step, 480 Hz travel for each control, starting at the same positive gap.
    out={}
    for kind in ['rigid_nodes','compliant_nodes','compliant_area']:
        out[kind]=[]
        for n in (4,8,16):
            m=Pad(profile,n=n) if kind=='rigid_nodes' else AreaPad(profile,n=n,resolution=n if kind=='compliant_nodes'else 64)
            for step in range(40):r=m.tick(step,(step+1)*.001)
            out[kind].append(dict(n=n,normal_N=r['normal_N'],support=r['support_samples'],
               strain_inner=r['inner_strain'],strain_outer=r['outer_strain']))
    return out

def state_test(profile,other):
    m=AreaPad(profile)
    stop=Stop(m.site)
    for _ in range(186):sample(m,None,'press')
    cp=json.loads(json.dumps(m.snapshot(),allow_nan=False))
    ref=[sample(m,None,'press') for _ in range(414)]
    new=AreaPad(profile);new.resume(cp)
    assert ref==[sample(new,None,'press') for _ in range(414)]
    stale=json.loads(json.dumps(cp));stale['data']['scalars'][1]+=1.
    bad=[]
    for name,action in [('cross_site',lambda:AreaPad(other).resume(cp)),('damage',lambda:AreaPad(profile).resume(stale)),
           ('wrong_step',lambda:new.tick(0,0)),('invalid_number',lambda:new.tick(new.count,math.nan)),
           ('wrong_rate',lambda:AreaPad(profile,240).resume(cp)),('misrouted',lambda:stop.observe(other['site'],0,.1)),
           ('skip',lambda:stop.observe(m.site,2,.1)),('range',lambda:new.tick(new.count,.16))]:
        try:action()
        except ValueError:bad.append(name);continue
        raise AssertionError(name)
    return dict(checkpoint_after=186,replayed=len(ref),rejected=bad)
