# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Run with python3 -I -B. Uses only disposable synthetic lab journals."""
from pathlib import Path
import sys
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from cases import (PEERS, Shelf, CATALOG, BRANCH, ACL, AB, AD, CD, GOLD, key,
                   packet, step, ready, day, prior, send, mail, look, change,
                   both, Conflict, canonical, digest)
from shelf import window
from itertools import permutations, product
from collections import Counter
from copy import deepcopy
from tempfile import TemporaryDirectory
import json, os, subprocess

if not __debug__:
    raise ValueError('assertions required')


def rejected(call, reason):
    try:
        call()
    except Conflict as err:
        assert str(err)==reason,err
    else:
        raise AssertionError('should reject '+reason)


def independent():
    """Swap all four roles. Compare each object projection against the other side held fixed."""
    modes=('valid','exit','withdraw','no_route','wrong_person','wrong_id','stale',
           'missing_contact','none')
    counts=Counter()
    for a,b,c,d in permutations(PEERS):
        routes=[['offer',a,b,'red'],['offer',c,d,'blue']]
        catalog=[('red',a,100),('blue',c,300)]
        with Shelf(':memory:','lab/role',catalog) as db:
            ids=[key(db,r) for r in routes]
            step(db,{a:send(routes[0]),c:send(routes[1])},routes)
            for op in ('notice','accept'):
                step(db,{b:mail(op,ids[0]),d:mail(op,ids[1])},routes)
            before = digest(db.state)
            reference={}
            for pair in product(modes,repeat=2):
                opts=[]
                tasks={}
                for j,mode in enumerate(pair):
                    route=routes[j]
                    _,p,q,oid=route
                    if mode!='no_route':
                        opts.append(route)
                    if mode=='withdraw':
                        tasks[p]=mail('withdraw',ids[j])
                        continue
                    if mode=='none':
                        continue
                    if mode=='exit':
                        tasks[q]=mail('exit',ids[j])
                    item=change(db,p,oid,'lend',ids[1-j] if mode=='wrong_id' else ids[j],
                                routes[1-j][2] if mode=='wrong_person' else q)
                    if mode=='stale':
                        item['change']['revision']+=1
                    if mode=='missing_contact':
                        item['change']['gates'].pop('contact')
                    tasks[p]=item
                f=packet(db,tasks,opts)
                s,out=window(db.state,f,db.run)
                assert digest(db.state)==before
                for j,mode in enumerate(pair):
                    _,p,q,oid=routes[j]
                    book=s['books'][oid]
                    inv=s['invites'][ids[j]]
                    ok=mode=='valid'
                    assert book['holder']==(q if ok else p)
                    assert book['revision']==book['wear']==int(ok)
                    assert (inv['used']==3)==ok and (oid in out['object_deltas'])==ok
                    assert (p in out['object_issues'])==(mode not in ('valid','none','withdraw'))
                    if mode=='exit':
                        assert inv['consent']=='exit'
                    if mode in ('no_route','withdraw'):
                        assert inv['revoked']==3
                    # The common frame receipt can change. Local histories must not.
                    view=digest([book,inv,s['tips'][oid],s['loans'][oid],
                                 out['object_deltas'].get(oid),out['object_issues'].get(p)])
                    assert reference.setdefault((j,mode),view)==view
                counts[len(out['object_deltas'])]+=1
    assert counts=={0:1536,1:384,2:24}
    return dict(permutations=24, modes=modes, windows=sum(counts.values()),
                two_updates=counts[2],one_update=counts[1],no_update=counts[0])


def permissions():
    with Shelf(':memory:','lab/same-pair',CATALOG) as db:
        x,y,z=key(db,AB),key(db,GOLD),key(db,AB,'M')
        step(db,{'A':send(AB)})
        step(db,{'A':send(GOLD),'B':mail('notice',x)})
        step(db,{'A':send(AB,'M'),'B':mail('notice',y)})
        step(db,{'A':mail('withdraw',x),'B':mail('notice',z)})
        assert set(db.project('B')['mail'])=={y,z}
        assert not db.project('C')['mail'] and not db.project('D')['mail']
        assert db.state['invites'][x]['revoked']==3
        step(db,{'B':mail('accept',y),'C':mail('withdraw',y),'D':mail('notice',y)})
        assert db.rows[-1][0]['output']['people']['C']['reason']=='REJECTED'
        assert db.rows[-1][0]['output']['people']['D']['reason']=='REJECTED'
        assert db.project('A')['mail'][y]['reply'] is None
        step(db,{'B':mail('decline',z)})
        assert db.project('A')['mail'][y]['reply']==dict(value='accept',at=5)
        out=step(db,{'A':change(db,'A','red','lend',y,'B')})
        assert out['object_issues']=={'A':'wrong loan scope'}
        assert db.project('A')['mail'][z]['reply']==dict(value='decline',at=6)
        out=step(db,{'A':change(db,'A','gold','lend',y,'B')})
        assert set(out['object_deltas'])=={'gold'}
        assert db.state['invites'][z]['used'] is None
        assert db.state['books']['red']['revision']==0
        assert db.project('B')['mail'][z]['consent']=='decline'
        step(db,acl=[g for g in ACL if g!=AB])
        step(db,{'A':send(AB),'B':mail('accept',x)})
        assert set(db.project('B')['mail'])=={y}
        assert all(item['reason']=='REJECTED' for p,item in db.rows[-1][0]['output']['people'].items()
                   if p in ('A','B'))
    with Shelf(':memory:','lab/duplicate',CATALOG) as db:
        x=key(db,AB)
        step(db,{'A':send(AB)})
        out=step(db,{'A':mail('withdraw',x),'B':mail('notice',x)})
        assert out['people']['B']['reason']=='REJECTED' and not db.project('B')['mail']
        assert db.state['invites'][x]['attention'] is None
        out=step(db,{'B':look('red'),'A':look('red')})
        assert out['people']['B']['reason']=='REJECTED' and not db.project('B')['observations']
        assert len(db.project('A')['observations'])==1
        v=db.project('A')
        v['observations'][0]['position_mm']=0
        assert db.project('A')['observations'][0]['position_mm']==100
    with Shelf(':memory:','lab/same-book',CATALOG) as db:
        x,w=key(db,AB),key(db,AD)
        step(db,{'A':send(AB)})
        step(db,{'A':send(AD),'B':mail('notice',x)})
        step(db,{'D':mail('notice',w),'B':mail('accept',x)})
        step(db,{'D':mail('accept',w)})
        out=step(db,{'A':change(db,'A','red','lend',x,'B')})
        assert db.state['books']['red']['holder']=='B' and db.state['invites'][w]['used'] is None
        out=step(db,{'B':change(db,'B','red','return',x,dx=-20),
                     'A':change(db,'A','red','lend',w,'D')})
        assert out['object_issues']=={'A':'not held'}
        assert db.state['books']['red']['holder']=='A'
        out=step(db,{'A':change(db,'A','red','lend',w,'D')})
        assert out['object_issues']=={'A':'no current consent'}
        assert db.state['invites'][w]['used'] is None
    with Shelf(':memory:','lab/unheld',CATALOG) as db:
        out=step(db,{'A':change(db,'A','red'),'C':change(db,'C','red')})
        assert out['object_issues']=={'C':'not held'} and set(out['object_deltas'])=={'red'}
        out=step(db,{'A':change(db,'A','red'),'C':change(db,'C','blue')})
        assert set(out['object_deltas'])=={'red','blue'}
        step(db,{'A':look('red'),'B':look('gold')},acl=[])
        assert all(not db.project(p)['observations'] for p in PEERS)
        assert db.history('red')[0]['delta']['book']['revision']==1
        db.history('red')[0]['delta']['book']['revision']=100
        assert db.history('red')[0]['delta']['book']['revision']==1
    return dict(single_withdrawal_remaining=2,wrong_actor_blocked=True,
                same_version_two_consents_one_handoff=True,stale_reloan=False,
                bad_request_cannot_block_holder=True,private_views_separate=True)


def crash(path,phase):
    with Shelf(path,BRANCH,CATALOG) as db:
        def stop(at):
            if at==phase:
                os._exit(81)
        # Same recipient exits on red while the independent blue loan commits.
        tasks=both(db,key(db,AB),key(db,CD))
        tasks['B']=mail('exit',key(db,AB))
        db.submit(db.run,3,packet(db,tasks),stop)
    raise AssertionError('missing interruption')


def restore(tmp, original):
    receipts={}
    for phase,n in [('before',3),('after',4)]:
        path=tmp/phase
        with Shelf(path,BRANCH,CATALOG) as db:
            x,y=ready(db)
            f=packet(db,dict(both(db,x,y),B=mail('exit',x)))
        proc=subprocess.run([sys.executable,'-I','-B',__file__,'interrupt',str(path),phase])
        assert proc.returncode==81
        with Shelf(path,BRANCH,CATALOG) as db:
            assert len(db.rows)==n
            assert db.state['books']['blue']['holder']==('C' if n==3 else 'D')
            assert db.state['invites'][x]['consent']==('accept' if n==3 else 'exit')
            for j in range(3):
                receipt,fresh=db.submit(db.run,3,f)
                assert fresh==(j==0 and n==3)
            assert db.state['books']['red']['holder']=='A'
            assert db.state['invites'][x]['consent']=='exit'
            assert len(db.history('blue'))==1 and not db.history('red')
            receipts[phase]=receipt
    assert receipts['before']==receipts['after']
    mirror=tmp/'mirror'
    with Shelf(mirror,BRANCH,list(reversed(CATALOG))) as db:
        for i,(event,receipt) in enumerate(original):
            assert db.submit(db.run,i,event['input'])==(receipt,True)
            assert db.submit(db.run,i,event['input'])==(receipt,False)
        assert db.rows==original
        changed=deepcopy(original[0][0]['input'])
        changed['tasks']['A']['target']='D'
        rejected(lambda:db.submit(db.run,0,changed),'conflicting retry')
        rejected(lambda:db.submit('foreign',0,changed),'wrong run or gap')
        rejected(lambda:step(db,acl=None),'ACL required')
        rejected(lambda:step(db,acl=ACL+ACL),'duplicate ACL')
        assert db.j.verify(db.run)==(len(original),original[-1][1])
    rejected(lambda:Shelf(mirror,'lab/other',CATALOG),'wrong branch')
    rejected(lambda:Shelf(mirror,BRANCH,CATALOG[:-1]),'wrong branch')
    rejected(lambda:Shelf(':memory:',BRANCH,CATALOG+CATALOG),'bad catalog')
    with Shelf(mirror,BRANCH,CATALOG) as db:
        assert db.rows==original
        db.j.db.execute("UPDATE frames SET receipt='corrupt' WHERE step=6")
    rejected(lambda:Shelf(mirror,BRANCH,CATALOG),'broken prefix')
    return dict(retry_windows=len(original),mid_commit_prefixes=[3,4],
                recovered_receipts_equal=True,tamper_blocked=True,branch_binding=True)


def suffix_trial(tmp, original, pin):
    """A deliberately shortened disposable copy must not pass exact restoration."""
    path=tmp/'copy'
    with Shelf(path,BRANCH,CATALOG) as db:
        for i,(row,receipt) in enumerate(original):
            assert db.submit(db.run,i,row['input'])==(receipt,True)
        assert db.checkpoint()==pin
    with Shelf.restore(path,BRANCH,CATALOG,pin) as db:
        assert db.state['books']['red']['holder']=='A'
        db.j.db.execute('DELETE FROM frames WHERE step=?',(len(original)-1,))
    with Shelf(path,BRANCH,CATALOG) as db:
        assert db.j.verify(db.run)[0]==103 and db.state['books']['red']['holder']=='B'
    rejected(lambda:Shelf.restore(path,BRANCH,CATALOG,pin),'checkpoint mismatch')
    rejected(lambda:Shelf.restore(path,BRANCH,CATALOG,None),'missing restore input')
    with Shelf(path,BRANCH,CATALOG) as db:
        event,r=original[-1]
        assert db.submit(db.run,len(original)-1,event['input'])==(r,True)
    wrong=deepcopy(pin)
    wrong['object_tips']['blue']=pin['object_tips']['red']
    rejected(lambda:Shelf.restore(path,BRANCH,CATALOG,wrong),'checkpoint mismatch')
    with Shelf.restore(path,BRANCH,CATALOG,pin) as db:
        assert db.rows==original and db.state['books']['red']['holder']=='A'
    return dict(prefix_records=103,prefix_red_holder='B',expected_records=104,
                shortened_copy_rejected=True,restored_red_holder='A',checkpoint_match=True)


def run(tmp):
    path=tmp/'test'
    with Shelf(path,BRANCH,CATALOG) as db:
        main=day(db)
        expected=deepcopy(db.rows)
        pin=db.checkpoint()
        snapshots={p:db.project(p) for p in PEERS}
    with Shelf.restore(path,BRANCH,CATALOG,pin) as db:
        assert db.rows==expected and db.tail==main['tip']
        assert {p:db.project(p) for p in PEERS}==snapshots
        for event,_ in db.rows:
            assert event['command']['action']=='NO_ACTION'
        assert db.j.verify(db.run)==(len(expected),db.tail)
        histories={oid:db.history(oid) for oid in db.state['books']}
    return (dict(status='PASS_WITH_SCOPE',evidence='VERIFIED_OFFLINE',
                 prior=prior(),main=main,permissions=permissions(),comparisons=independent(),
                 recovery=restore(tmp,expected),suffix=suffix_trial(tmp,expected,pin),
                 actuation=0,physics='NOT_RUN',resident_started=False),
            expected,histories,pin)


if __name__=='__main__':
    if len(sys.argv)==4 and sys.argv[1]=='interrupt':
        crash(*sys.argv[2:])
    elif len(sys.argv)==1:
        with TemporaryDirectory() as tmp:
            print(json.dumps(run(Path(tmp))[0],sort_keys=True,indent=2))
    else:
        raise SystemExit('no arguments')
