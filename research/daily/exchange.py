# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Bounded thermal exchange between an injected 65D surrogate and a daily room."""
from types import FunctionType
from room import DT,C_J_K,require
from streams import Physiology,Observation,Identity
import numpy as np
from scipy.integrate import solve_ivp


def connect(model,form,run):
    who=Identity(run,'A',form,'isolated-body','v2.14')
    interface=Physiology(who,1)
    def field(n):
        unit=next((u.replace('_','/') for u in ['rad_s','L_s','bpm','mol','J','mm','kPa','rad','kg']
                   if n.endswith('_'+u)),'native_unspecified')
        return ('room' if n.startswith('world_') else 'body',n,unit)
    modes={n:'external' for n in model.NAMES if n.startswith('world_')}
    modes.update({n:'proprio' for n in ('joint_angle_rad','joint_omega_rad_s','proprioception_rad','muscle_activation')})
    names={'65D':model.NAMES,'24-DPB':model.ZNAMES}
    require(len(names['65D'])==65 and names['65D'][30:54]==names['24-DPB'],'schema')
    routes={k:interface.bind(k,'v214/ode',list(map(field,v)),0,modes) for k,v in names.items()}
    return who,interface,routes


def sample(port,model,y,seconds):
    who,system,routes=port
    fields={}
    for k,rs in routes.items():
        obs=[Observation(who,r,1,seconds,seconds,(float(y[model.X[r.name.split('/',1)[1]]]),),
                         arrival_kind='simulated') for r in rs]
        system.slots[k].pending=seconds
        data=system.read(k,seconds,obs)
        require(data['status']=='OK','sensor fault')
        fields[k]=[data['value'][r.key][0] for r in rs]
    require(fields['65D'][30:54]==fields['24-DPB'],'inconsistent views')
    return dict(zip(model.NAMES,fields['65D'],strict=True))


def solve(m,form,y,t,temp_C,activity,refine=1):
    """Piecewise constant inputs. One passive quadrature for sensible heat, no extra body state."""
    rhs=m.RHS('Dragon',form,'rest')
    # Bind only the archived drive boundary in a private function namespace.
    env=dict(rhs.__globals__,drive=lambda case,sec:(activity,1.,temp_C,0.,0.))
    rhs=FunctionType(rhs.__code__,env,rhs.__name__,rhs.__defaults__,rhs.__closure__)
    gain=m.b.profile(form)['Kse']
    # Translate large external stocks to local increments to retain small fluxes.
    origin=np.zeros(65)
    for name in ('world_chemical_J','world_carbon_fuel_mol','world_O2_mol'):
        origin[m.X[name]]=y[m.X[name]]
    def fn(sec,x):
        rate=rhs(sec,x[:65]+origin)
        ts=m.b.pH_and_T(form,x[:30])[2]
        return np.append(rate,gain*(ts-temp_C))
    tol=np.full(66,1e-9)
    tol[30:65]=2e-8
    tol[26:30]=1e-15
    tol[m.HIDX]=1e-9
    tol[m.DIDX]=1e-11
    tol[m.X['alveolar_O2_mol']]=tol[m.X['alveolar_CO2_mol']]=1e-11
    sol=solve_ivp(fn,(t*DT,(t+1)*DT),np.append(y-origin,0.),method='Radau',max_step=12/refine,
                  atol=tol/refine,rtol=3e-6/refine)
    require(sol.success and np.isfinite(sol.y).all(),'integration')
    sol.y[:65]+=origin[:,None]
    idx=[m.X[n] for n in m.b.POSITIVES+['alveolar_O2_mol','alveolar_CO2_mol']]
    require(sol.y[idx].min()>=0,('negative inventory',t,[(m.NAMES[i],float(sol.y[i].min())) for i in idx if sol.y[i].min()<0]))
    return sol.y[:65,-1].copy(),float(sol.y[-1,-1])


def step(m,form,port,room,prior,t,awake,feedback=True,refine=1):
    require(port[0].form==form and prior['t']==t,'identity or clock')
    y=np.array(prior['y'],float)
    # Use only the previous committed ambient temperature. The room has since
    # integrated its wall, solar, lamp and plant terms over this interval.
    end,q=solve(m,form,y,t,prior['ambient_mC']/1000,1.04 if awake else 1.,refine)
    gross=float(end[m.X['world_heat_J']]-y[m.X['world_heat_J']])
    # Sensible transfer is reassigned from the aggregate WORLD bucket to the room.
    # Retain evaporation and protection heat in WORLD. Keep fractional mJ in a carry.
    transfer=q if feedback else 0.
    end[m.X['world_heat_J']]-=transfer
    unit=prior['carry_mJ']+transfer*1000
    heat=round(unit)
    room['energy_mJ']+=heat
    new=dict(y=end.tolist(),ambient_mC=room['energy_mJ']//C_J_K,
             carry_mJ=unit-heat,t=t+1,credited_mJ=prior['credited_mJ']+heat)
    fields=sample(port,m,end,(t+1)*DT)
    ledger={k:float(v) for k,v in m.conservation(end).items()}
    ledger['energy_J']+=(new['credited_mJ']+new['carry_mJ'])/1000
    return new,dict(world_delta_J=gross,room_mJ=heat,sensible_J=q,checks=ledger,
            fields=fields,body_input_mC=prior['ambient_mC'],awake=awake)


def seed(m,form,room):
    return dict(y=m.init('Dragon',form).tolist(),ambient_mC=room['energy_mJ']//C_J_K,
                carry_mJ=0.,t=0,credited_mJ=0)
