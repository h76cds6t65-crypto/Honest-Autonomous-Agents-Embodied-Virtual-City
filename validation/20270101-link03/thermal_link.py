# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Replay the original coupled state, including thermal carry. Offline fixtures only."""
from copy import deepcopy
import numpy as np
from ledger import Conflict, digest
import day
import exchange


def resume(model, rows, i):
    row=rows[i]
    room=deepcopy(row['room'])
    body=dict(y=[row['fields'][k] for k in model.NAMES],ambient_mC=room['energy_mJ']//day.C_J_K,
              carry_mJ=row['carry_mJ'],t=i+1,credited_mJ=sum(s['room_mJ'] for s in rows[:i+1]))
    return body,room


def period(model,form,port,body,room,row):
    t=body['t']
    assert row['t']==t and body['ambient_mC']==room['energy_mJ']//day.C_J_K
    boundary=day.advance(room,t,day.boundary(t))
    new,record=exchange.step(model,form,port,room,body,t,row['prior']=='awake')
    assert record['body_input_mC']==body['ambient_mC']
    assert room['soil_mg']+room['vapour_mg']==80000 and room['battery_J']>=0
    return new,dict(t=t,prior=row['prior'],after=row['after'],room=room.copy(),boundary=boundary,
                     carry_mJ=new['carry_mJ'],**record)


def residuals(model,f,rows):
    start=model.conservation(model.init('Dragon',f))
    delta={k:max(abs(a['checks'][k]-float(x)) for a in rows) for k,x in start.items()}
    assert all(v<(1e-3 if k=='energy_J' else 1e-7) for k,v in delta.items()),delta
    return delta


def physiology(model,log):
    result={}
    for f in 'QSM':
        rows=log[f][0]
        port=exchange.connect(model,f,day.RUN)
        checked=[]
        for i in (36,96,103):
            b,r=resume(model,rows,i)
            key=digest([b,r])
            for tag,t in [('M' if f!='M' else 'Q',i+1),(f,i+2)]:
                try: exchange.step(model,tag,port,r,b,t,True)
                except Conflict: assert key==digest([b,r])
                else: raise AssertionError('form/clock mismatch allowed')
            b,nextrow=period(model,f,port,b,r,rows[i+1])
            assert nextrow==rows[i+1],(f,i)
            assert len(nextrow['fields'])==65 and model.NAMES[30:54]==model.ZNAMES
            checked.append(nextrow)
        result[f]=dict(next_windows=[a['t'] for a in checked],wrong_pair_rejected=6,
                       receipts=list(map(digest,checked)),residuals=residuals(model,f,checked))
    return result

