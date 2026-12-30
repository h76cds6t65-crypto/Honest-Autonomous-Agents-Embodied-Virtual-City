# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Anonymous, scripted cases. No links to a resident history."""
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent / '20261230-daily'))
from fixture import Daybook, frame, mail, movement, PEERS, commit, boundary
from shelf import Shelf, invitation_id
from ledger import canonical, digest, Conflict

CATALOG = [('red','A',100),('blue','C',300),('gold','A',200)]
AB = ['offer','A','B','red']
AD = ['offer','A','D','red']
CD = ['offer','C','D','blue']
GOLD = ['offer','A','B','gold']
ACL = [AB,AD,CD,GOLD,['view','A','red'],['view','D','blue']]
BRANCH = 'lab/two-shelves'


def send(route,tag='L',rev=0):
    return dict(op='send',target=route[2],object=route[3],revision=rev,tag=tag)


def key(db,route,tag='L',rev=0):
    return invitation_id(db.run,route[1],route[2],route[3],rev,tag)


def look(oid):
    return dict(op='inspect',object=oid,visible=True)


def change(db,p,oid,op='move',ticket=None,target=None,dx=20):
    b = db.state['books'][oid]
    t = movement(p,db.state['steps'],dx=dx,op=op,revision=b['revision'],start=b['position_mm'])
    c = t['change']
    c['id'] = oid
    if op == 'lend':
        c.update(invitation=ticket,target=target)
    elif op == 'return':
        c['loan'] = ticket
    return t


def packet(db,tasks=None,acl=ACL,budget=4):
    return dict(boundary=boundary(db.state['steps']),rights=acl,budget=budget,
                tasks={} if tasks is None else tasks)


def step(db,tasks=None,acl=ACL,budget=4):
    return commit(db,packet(db,tasks,acl,budget))


def prior():
    """Run daily/1 directly, including its existing one-book collision rule."""
    with Daybook(':memory:','lab/keys') as db:
        for i,t in enumerate([{'A':mail('send','L')},{'A':mail('send','M'),
                              'B':mail('notice','L')},{'B':mail('notice','M')},{}]):
            out = commit(db,frame(i,t,allow=i<3))
        assert out['transport']=={'L':'revoked','M':'revoked'}
        count = len(out['transport'])
    issues=[]
    for second in ('book-01','book-02'):
        with Daybook(':memory:','lab/prior') as db:
            t=movement('C',0,op='move')
            t['change']['id']=second
            out=commit(db,frame(0,dict(A=movement('A',0,op='move'),C=t)))
            assert out['object_issue']=='contended object' and db.state['book']['revision']==0
            issues.append(out['object_issue'])
    return dict(pair_wide_revocations=count,conflicts=issues,first_revision=0)


def ready(db):
    x,y=key(db,AB),key(db,CD)
    step(db,{'A':send(AB),'C':send(CD)})
    step(db,{'B':mail('notice',x),'D':mail('notice',y)})
    step(db,{'B':mail('accept',x),'D':mail('accept',y)})
    return x,y


def both(db,x,y):
    return dict(A=change(db,'A','red','lend',x,'B'),C=change(db,'C','blue','lend',y,'D'))


def day(db):
    x,y,z,w = [key(db,r) for r in (AB,CD,GOLD,AD)]
    assert len({x,y,z,w})==4
    step(db,{'A':send(AB),'C':send(CD)})
    step(db,{'A':send(GOLD),'B':mail('notice',x),'D':mail('notice',y)})
    step(db,{'A':send(AD),'B':mail('accept',x),'D':mail('accept',y)})
    assert db.project('A')['mail'][x]['reply'] is None
    assert db.project('B')['mail'][z]=={'delivery':2}
    assert w not in db.project('B')['mail'] and x not in db.project('D')['mail']
    step(db,{'A':look('red'),'B':mail('notice',z),'D':mail('notice',w)})
    step(db,{'B':mail('accept',z),'D':mail('accept',w)})
    assert all(db.state['invites'][k]['consent']=='accept' for k in (x,y,z,w))
    # Two different objects. B exits one offer. D's other acceptance does not
    # automatically redirect the declined transfer to D.
    out=step(db,dict(both(db,x,y),B=mail('exit',x)))
    assert out['object_issues']=={'A':'no current consent'}
    assert set(out['object_deltas'])=={'blue'}
    assert db.state['invites'][x]['consent']=='exit'
    assert db.state['invites'][z]['consent']=='accept'
    assert db.state['books']['red']['holder']=='A'
    assert db.state['books']['blue']['holder']=='D'
    # A commits to the explicitly selected counterparty. D moves its previous book.
    out=step(db,{'A':change(db,'A','red','lend',w,'D'),'D':change(db,'D','blue')})
    assert set(out['object_deltas'])=={'blue','red'}
    assert db.state['loans']==dict(red=w,blue=y,gold=None)
    out=step(db,{'D':change(db,'D','red','return',y),
                 'A':change(db,'A','gold','lend',z,'B')})
    assert out['object_issues']=={'D':'wrong return'} and set(out['object_deltas'])=={'gold'}
    assert db.state['loans']==dict(red=w,blue=y,gold=z)
    # Losing a communication route cannot silently confiscate a book.
    reduced=[g for g in ACL if g!=AD]
    step(db,acl=reduced,budget=0)
    assert db.state['books']['red']['holder']=='D' and w not in db.project('D')['mail']
    step(db,{'A':look('red'),'D':look('blue')})
    assert [r['position_mm'] for r in db.project('A')['observations']]==[100,120]
    assert db.project('D')['observations'][0]['position_mm']==340
    out=step(db,{'D':change(db,'D','red','return',w,dx=-20),
                 'B':change(db,'B','gold','return',z,dx=-20)})
    assert set(out['object_deltas'])=={'red','gold'}
    step(db,{'D':change(db,'D','blue','return',y,dx=-40),
             'A':change(db,'A','red','modify',dx=0)})
    assert all(v is None for v in db.state['loans'].values())
    assert db.state['books']['red']['geometry_version']==2
    assert w not in db.project('A')['mail']
    for i in range(12,96):
        step(db,budget=1)
    commit(db,dict(gap_s=28800))
    # Midnight. The old ID and stale approvals do not follow a fresh offer.
    v=key(db,AB,rev=3)
    assert v!=x
    step(db,{'A':send(AB,rev=3)})
    step(db,{'B':mail('notice',v)})
    step(db,{'B':mail('accept',v)})
    out=step(db,{'A':change(db,'A','red','lend',x,'B')})
    assert out['object_issues']=={'A':'no current consent'}
    step(db,{'A':change(db,'A','red','lend',v,'B')})
    assert db.state['loans']['red']==v
    old=step(db,{'B':change(db,'B','red','return',x)})
    assert old['object_issues']=={'B':'wrong return'}
    step(db,{'B':change(db,'B','red','return',v,dx=-20)})
    expected={'red':('D','A','A','B','A'),'blue':('D','D','C'),'gold':('B','A')}
    for oid,holders in expected.items():
        hist=db.history(oid)
        assert tuple(x['delta']['book']['holder'] for x in hist)==holders
        assert db.state['books'][oid]['wear']==len(hist)
        assert db.state['books'][oid]['position_mm']==db.seed['books'][oid]['position_mm']
        assert db.state['books'][oid]['owner']==holders[-1]
        assert db.state['loans'][oid] is None
    assert db.state['steps']==103 and len(db.rows)==104
    assert db.project('A')['observations'][-1]['revision']==1
    return dict(simulated_windows=db.state['steps'],gap_s=28800,revision_counts={
        oid:b['revision'] for oid,b in db.state['books'].items()},tip=db.tail,
        window5='exit honored, red unchanged, blue lent',window6='red lent, blue moved',
        old_positions_mm=[r['position_mm'] for r in db.project('A')['observations']],
        observed_revisions=[r['revision'] for r in db.project('A')['observations']])
