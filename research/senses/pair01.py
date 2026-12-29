# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline two opposed local pads on a constrained, horizontally guided test piece.
Guide carries gravity and normal imbalance. Common x axes, independently driven strokes.
"""
import math,copy
import numpy as np
from field import Gauges,Packet
from material import Calibrated
from field_quality import Quality
from check_quality import blank
from field_bench import ScaledPad,Challenge
from protocol import smooth

from guided import H,MASS,DAMPING,START,step
from fusion import Devices,CASES
from hand import Hand,hand_id,inject
from dataclasses import asdict
from ledger import digest

def experiment(profiles,calibrations,levers,test,record):
    """T06 plant and controller gains. The recording side sees truth only after control."""
    if test not in ('normal','repeat','future','conflict','loss300'):raise ValueError('trial')
    case='pull';mode='fusion'
    adapter=Hand(hand_id(test))
    routes=tuple(adapter.port.routes.values())
    config=dict(owner=asdict(adapter.port.owner),routes=[asdict(o)for o in routes],hz=480,
        stimulus='pull',instrument='T06/729',levers_mm=list(levers),revision='senses01')
    onset,pull_uN,mu=CASES[case]
    scales=(1.17,.94)
    start='weak'
    ctl=adapter.body
    devices=Devices(levers,mode)
    pads=[ScaledPad(p,Challenge(scale=k,mu=mu))for p,k in zip(profiles,scales,strict=True)]
    gauges=[Gauges(p)for p in pads]
    eyes=[(Calibrated(c,f,g),Quality(c,f,blank(c,0.,541)))for c,f,g in calibrations]
    x=v=0.;energy=0.
    if len(pads)!=len(eyes) or len(eyes)!=2:raise ValueError('pair')
    for i in range(864):
        t=(i+1)*H
        depth=(np.asarray(START[start])+ctl.offset)*smooth((t-.045)/.21)*smooth((1.14-t)/.135)
        if ctl.stop is not None:
            # A fixed retreat after a latched fault. Non-increasing strokes until release.
            # No estimate is trusted to re-arm. Loss of grasp remains possible.
            ceiling=np.maximum(0.,last_depth-(.00012 if i-ctl.stop<=16 else 0.))
            depth=np.minimum(depth,ceiling)
        last_depth=depth.copy()
        drive=pull_uN*1e-6*smooth((t-onset)/.045)*smooth(((.807 if onset==.510 else onset+.297)-t)/.052)
        # Paired local micro-excitation is separate from the external load.
        pulse=.0006*math.sin(2*math.pi*40*t)*smooth((t-.27)/.05)*smooth((.98-t)/.05)
        pads,rows,pos,vel,res,nit=step(pads,i,depth,x,v,drive,pulse)
        e=.5*MASS*vel**2+sum(r['energy_J']for r in rows)
        work=drive*(pos-x)+sum(r['work_J']-r['shear_N']*(pos-x) for r in rows)
        loss=DAMPING*H*vel**2+sum(r['friction_J'] for r in rows)
        excess=e-energy+loss-work
        if excess>2.1e-14:raise RuntimeError('energy')
        x,v,energy=pos,vel,e
        entries=[];obs=[]
        for k,(m,z,(eye,quality),r) in enumerate(zip(pads,gauges,eyes,rows,strict=True)):
            p=z.sample(i,m.u)
            if test=='loss300' and i==300 and k==0:p=None
            ok=True
            a=eye.sample(p,valid=ok,probe_ok=ok)
            q=quality.sample(p,valid=ok,probe_ok=ok)
            obs.append((a,q))
            entries.append(dict(press_mm=r['stroke_mm'],normal_uN=r['normal_N']*1e6,
                slip_mm=r['weighted_abs_slip_mm'],active=r['active'],strain=[r['outer_strain'],r['inner_strain']],
                error_m=r['solver_error_m'],cone_N=r['cone_error_N'],shear_N=r['shear_N'],
                estimated_shear_uN=a['lateral'],area_mm2=a['area']))
        b=devices.sample(i,depth,pos*1000,obs)
        packets=inject(adapter.packet(b),test,i)
        verdict=adapter.update(i,packets)
        # Routes indexed by immutable header. Observations are data, never actuation instructions.
        evidence=[[o.sample,o.arrival,o.values,o.status,o.flags]for o in packets]
        assert tuple(o.route for o in packets)==routes
        frame=dict(run=test,step=i,command=verdict,source=evidence,
            observed_after=i-1 if i else None,stimulus_N=drive,probe_mm=pulse,
            pads=entries,location_mm=x*1000,work_J=work,loss_J=loss,stored_J=e,excess_J=excess,residual_N=res)
        if not i:frame['config']=config
        record(frame)
