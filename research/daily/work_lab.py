# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""A discrete, end-of-window work transfer. Constant 1 N friction is a test input.

The legacy 120 mJ limiter remains a travel quota. In coupled trials it is not
a second energy supply. This examiner has no real actuator or runtime I/O.
"""
from math import isfinite
from ledger import digest
from room import require


def can_cover(atp,denominator):
    # Same 80 mm bound as the unmodified bench. Evaluate before proposing a world mutation.
    return (type(atp) in (int,float) and isfinite(atp) and type(denominator) is int
            and 2<=denominator<=5 and atp>=80*denominator/1000)


def change(body,model,form,seat,run,event,prior,receipts,denominator):
    require(form=='M' and seat=='A' and type(denominator) is int and 2<=denominator<=5,'scope')
    require(event['t']+1==body['t']==prior['t']+2 and event['moved'] is True
            and event['interlock'] is True and event['revision']==prior['revision']+1,'not committed')
    distance=event['mm']-prior['mm']
    require(type(distance) is int and 0<abs(distance)<=80
            and event['work_total_mJ']-prior['work_total_mJ']==abs(distance),'distance')
    ref=digest([run,seat,form,'red1',event['revision']])
    payload=digest([event,prior,denominator])
    if ref in receipts:
        require(receipts[ref]['payload']==payload and receipts[ref]['after']==digest(body),'conflicting retry')
        return body,False
    work=abs(distance)
    debit=work*denominator
    increments={'ATP_J':-debit,'core_heat_J':debit-work,'world_heat_J':work}
    require(sum(increments.values())==0,'work balance')
    y=body['y'].copy()
    require(len(y)==65 and all(map(isfinite,y)) and y[model.X['ATP_J']]>=debit/1000,'ATP')
    for name,value in increments.items():
        index=model.X[name]
        y[index]+=value/1000
    out=dict(body,y=y)
    receipts[ref]=dict(t=event['t'],revision=event['revision'],position_mm=event['mm'],
        work_mJ=work,delta_mJ=increments,payload=payload,before=digest(body),after=digest(out))
    return out,True

