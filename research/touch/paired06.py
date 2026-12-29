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
from fusion import Decision,Devices,CASES

def experiment(profiles,calibrations,levers,case,mode,log=None):
    onset,pull_uN,mu=CASES[case]
    scales=(1.17,.94)
    start='weak'
    fault='drop' if mode=='drop' else ''
    controller=Decision(mode)
    ctl=controller.base
    devices=Devices(levers,mode)
    pads=[ScaledPad(p,Challenge(scale=k,mu=mu))for p,k in zip(profiles,scales,strict=True)]
    gauges=[Gauges(p)for p in pads]
    eyes=[(Calibrated(c,f,g),Quality(c,f,blank(c,0.,541)))for c,f,g in calibrations]
    out=[];x=v=0.;energy=0.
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
        if fault=='probe' and i>=191:pulse=0.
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
            if k==0 and i==191 and fault=='drop':p=None
            ok=True
            a=eye.sample(p,valid=ok,probe_ok=ok)
            q=quality.sample(p,valid=ok,probe_ok=ok)
            if log is not None:
                log.append([i,k,None if p is None else p.strain.mean(axis=(1,2)).tolist(),
                            a['normal'],a['lateral'],a['area'],a['fault']])
            obs.append((a,q))
            entries.append([r['stroke_mm'],r['normal_N']*1e6,a['uN'],r['weighted_abs_slip_mm'],
                r['active'],a['load'],q['motion'],q['quality'],a['fault'],r['outer_strain'],
                r['inner_strain'],r['shear_N'],r['solver_error_m'],r['cone_error_N'],r['slip_load_fraction']])
        packet=devices.sample(i,depth,pos*1000,obs)
        rate,flag=controller.update(packet)
        def channel(data):
            return [data[0]]+[[float(x) if np.isfinite(x) else None for x in vals] for vals in data[1:]]
        out.append([i,t,x*1000,v,drive,ctl.goal,ctl.stop,ctl.fired,excess,res,nit,work,loss,e,pulse,*entries,
                    rate,channel(packet.joint),channel(packet.tendon),channel(packet.optical),
                    controller.internal.tolist(),controller.latch,controller.trigger,flag,devices.totals.tolist()])
    return out
