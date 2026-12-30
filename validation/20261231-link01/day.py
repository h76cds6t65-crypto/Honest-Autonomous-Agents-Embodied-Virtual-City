# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""One bounded trial per isolated parameter set. Never merge the three world balances."""
import sys,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here)]+[str(here.parents[1]/'research'/k) for k in ('daily','experience','senses')]
from ledger import canonical,digest
from room import DT,advance,init_room,boundary,require,C_J_K
from lab_inner import initial,rhythm,react
from actors import rest
import exchange
import numpy as np

N=112
RUN='lab/link-01'
if not __debug__:raise RuntimeError("checks must be enabled")


def fresh(m,f):
    room=init_room()
    return dict(room=room,body=exchange.seed(m,f,room),phase=dict(rest_status='awake',candidate=None),
                n=initial('A'))


def period(m,port,f,state,feedback=True,refine=1):
    b=state['body']
    n=state['n']
    t=b['t']
    room=state['room']
    require(b['ambient_mC']==room['energy_mJ']//C_J_K,'stale coupling')
    phase=state['phase']
    before=phase['rest_status']
    react(n,t,None)
    op,_=rhythm(n,'A',t,before,RUN)
    if op:
        rest(phase,op['op'],t,op.get('recall'))
    phys=advance(room,t,boundary(t))
    body,row=exchange.step(m,f,port,room,b,t,before=='awake',feedback,refine)
    state['body']=body
    h=phys['heat_mJ']
    assert room['energy_mJ']==h['before']+h['wall']+h['sun']+h['lamp']-h['latent']+row['room_mJ']
    assert room['soil_mg']+room['vapour_mg']==80000 and room['battery_J']>=0
    return dict(t=t,prior=before,after=phase['rest_status'],room=room.copy(),
                boundary=phys,carry_mJ=body['carry_mJ'],**row)


def trial(m,f,out):
    out.mkdir(parents=True)
    state=fresh(m,f)
    port=exchange.connect(m,f,RUN)
    begin=m.conservation(np.array(state['body']['y']))
    rows=[]
    for i in range(N):
        if i==96:
            (out/'checkpoint.json').write_text(canonical(state))
        r=period(m,port,f,state)
        rows.append(r)
        if i%16==0:print(f,i,flush=True)
    residuals={k:max(abs(r['checks'][k]-float(v)) for r in rows) for k,v in begin.items()}
    assert all(v<(1e-3 if k=='energy_J' else 1e-7) for k,v in residuals.items()),residuals
    # A second port reads only this form. Crossing wires must reject without an advance.
    from ledger import Conflict
    try:
        exchange.step(m,'Q' if f!='Q' else 'M',port,state['room'],state['body'],N,True)
    except Conflict:pass
    else:raise AssertionError('wrong form')
    old=fresh(m,f)
    fixed=fresh(m,f)
    a=exchange.connect(m,f,RUN+'-control')
    b=exchange.connect(m,f,RUN+'-refined')
    for t in range(3):
        ref=period(m,b,f,fixed,refine=2)
        control=period(m,a,f,old,feedback=False)
    assert ref['room']['energy_mJ']!=control['room']['energy_mJ']
    assert control['fields']['skin_heat_J']!=rows[2]['fields']['skin_heat_J']
    z=rows[2]['fields']
    scaled=max(abs(value-ref['fields'][k])/max(1,abs(value)) for k,value in z.items())
    status=dict(form=f,intervals=N,sleep=sum(not r['awake'] for r in rows),
        exchange_J=sum(r['sensible_J'] for r in rows),final_mC=rows[-1]['room']['energy_mJ']//C_J_K,
        max_residual=residuals,short_refined_scaled=scaled,
        min_film_kg=min(r['fields']['film_water_kg'] for r in rows),
        control_delta_mC=(rows[2]['room']['energy_mJ']-control['room']['energy_mJ'])/C_J_K,
        control_skin_delta_J=z['skin_heat_J']-control['fields']['skin_heat_J'],
       changing=sum(len({r['fields'][k] for r in rows})>1 for k in m.ZNAMES),
        oxygen_withdrawn_mol=float(m.init('Dragon',f)[m.X['world_O2_mol']])-rows[-1]['fields']['world_O2_mol'])
    (out/'rows.json').write_text(canonical(rows))
    (out/'status.json').write_text(canonical(status))
    return status


def resume(m,f,out):
    state=json.loads((out/'checkpoint.json').read_bytes())
    start=state['body']['t']
    assert start==96
    port=exchange.connect(m,f,RUN)
    suffix=[period(m,port,f,state) for _ in range(start,N)]
    assert suffix==json.loads((out/'rows.json').read_bytes())[start:]
    print(f,'matched',len(suffix))
