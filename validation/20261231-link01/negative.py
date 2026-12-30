# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Replay both discarded solvers with the original per-window drive."""
import numpy as np
from types import FunctionType
from scipy.integrate import solve_ivp
from room import init_room,advance,boundary,C_J_K,DT


def old(m,method):
    room=init_room()
    body=m.init('Dragon','M')
    model=m.RHS('Dragon','M','rest')
    tol=np.full(66,1e-9)
    tol[30:65]=2e-8
    tol[m.HIDX]=1e-9
    tol[m.DIDX]=1e-11
    tol[m.X['alveolar_O2_mol']]=tol[m.X['alveolar_CO2_mol']]=1e-11
    if method=='Radau':tol[27:30]=1e-16
    carry=0.
    for t in range(6):
        temp=(room['energy_mJ']//C_J_K)/1000
        advance(room,t,boundary(t))
        env=dict(model.__globals__,drive=lambda case,time:(1.04,1.,temp,0.,0.))
        rhs=FunctionType(model.__code__,env,model.__name__,model.__defaults__,model.__closure__)
        def fn(sec,x):
            return np.append(rhs(sec,x[:65]),m.b.profile('M')['Kse']*(m.b.pH_and_T('M',x[:30])[2]-temp))
        v=solve_ivp(fn,(t*DT,(t+1)*DT),np.append(body,0.),method=method,atol=tol,
                    rtol=3e-6,max_step=140 if method=='BDF' else 100)
        assert v.success
        film=v.y[m.X['film_water_kg']]
        if film.min()<0:
            return dict(solver=method,t=t,minimum_kg=float(film.min()),at_s=float(v.t[film.argmin()]),result='FAIL')
        body=v.y[:65,-1].copy()
        flux=float(v.y[65,-1])
        body[m.X['world_heat_J']]-=flux
        carry+=flux*1000
        n=round(carry)
        room['energy_mJ']+=n
        carry-=n
    raise AssertionError('old failure no longer reproduced')
