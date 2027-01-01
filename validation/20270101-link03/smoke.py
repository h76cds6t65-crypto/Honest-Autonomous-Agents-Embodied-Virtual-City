# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Public, synthetic regression checks. These do not reproduce the protected trials."""
from pathlib import Path
from types import SimpleNamespace
from itertools import product
import sys
if not __debug__:raise RuntimeError('enable checks')
sys.path.insert(0,str(Path(__file__).resolve().parent))
import origins,connection,reference,responses
from ledger import Conflict,digest
from response_lab import Invitation,Reply
from work_lab import can_cover,change
from continuation import load,save
from continuity_lab import stop


def test():
    controls=origins.test()
    assert set(controls)==set('QSM') and reference.controls()==30
    responses.negatives()
    # Only a new message at the next slot can open a previously deferred opportunity.
    for first,later in product(('busy','no_slot','declined','withdrawn','unanswered'),(1,2,3)):
        i=Invitation('trial','red1',3,1)
        if first!='unanswered':
            who='scheduler' if first=='no_slot' else 'B'
            assert i.receive(Reply(i.id,who,'A',1,first),1)
        new=Reply(i.id,'B','A',later,'new_offer')
        assert i.receive(new,later)==(later==2 and first in ('busy','no_slot'))
        assert not i.receive(new,later)
    x=dict(episode={'when':1},scene=dict(steps=2,inner={'A':dict(request={'due':3},
           tracks={'other':dict(version=2)})}),ledger=[0,1])
    snap=save(x,{})
    y,_=load(snap)
    assert not stop(y,'B',2,2) and not stop(y,'A',1,2) and not stop(y,'A',True,2) and y==x
    assert stop(y,'A',2,2) and not stop(y,'A',2,2) and not y['scene']['inner']['A']['request']
    try:load(dict(snap,snapshot=snap['snapshot']+'!'))
    except Conflict:pass
    else:raise AssertionError('accepted broken snapshot')
    m=SimpleNamespace(X=dict(ATP_J=0,core_heat_J=1,world_heat_J=2))
    start=dict(y=[2.]+[0.]*64,t=4)
    for distance,denom in product((-80,-1,1,16,80),(3,4,5)):
        assert can_cover(.080*denom,denom) and not can_cover(.080*denom-.001,denom)
        p=dict(t=2,revision=5,mm=110,work_total_mJ=0)
        e=dict(t=3,revision=6,moved=True,interlock=True,mm=110+distance,work_total_mJ=abs(distance))
        charges={}
        def pay(b,record):
            return change(b,m,'M','A','trial',record,p,charges,denom)
        end,ok=pay(start,e)
        assert ok and abs(sum(end['y'])-2)<1e-12
        assert end['y'][0]==2-abs(distance)*denom/1000 and pay(end,e)==(end,False)
        assert len(charges)==1
        key=digest(charges)
        for bad in [dict(e,moved=False),dict(e,mm=1111),dict(e,t=2),dict(e,interlock=False)]:
            try:pay(end,bad)
            except Conflict:assert digest(charges)==key
            else:raise AssertionError('invalid settlement')
    print('PASS_WITH_SCOPE | public fixtures | Q S M, echo, response, withdrawal, restore, work')


if __name__=='__main__':test()

