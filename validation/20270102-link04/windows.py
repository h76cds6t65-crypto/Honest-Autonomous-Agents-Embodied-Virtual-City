# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Scoped counterfactuals over the original 112-window bench. One process per trial group."""
from pathlib import Path
import sys
from unittest.mock import patch
from copy import deepcopy
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'20270101-link03'))
import origins,connection,continuation as core
import joined,link_study as link
from ledger import digest,Conflict
from deferred_lab import ticket, signal, collect, renew, cancel_open


def one(model,path,log,pads,i,at,mode='busy',*,case='connected',checkpoint=None,
        meter=None,intervene=None,screen=()):
    plan,run=core.plan(log,i)
    path.mkdir(parents=True)
    bank=joined.Balance(model,path)
    original=link.visit,link.advance
    x=link.cold_start(run)
    side={}
    state=dict(threads=[],calls=[],receipt=None,accepted=None,committed=None,
               opened=[],blocks=[],decisions=[])
    def rev():return x['scene']['books'][link.BOOK]['revision']
    def latest():return state['threads'][-1] if state['threads'] else None
    def receive(t,tags,delay=0):
        q=latest()
        batch=[signal(q,t-delay,k,author='scheduler' if k=='no_slot' else 'B') for k in tags]
        ok=collect(q,t,batch,revision=rev(),awake=plan[t]['prior']=='awake',
                   willing=mode!='opt_out' and t not in screen)
        if ok:
            x['checked']=False
            state['opened'].append(t)
        if q['closed'] is not None:
            cancel_open(x,q,state['receipt'],state['accepted'])
        return ok

    def visit(seed,t,book,phase,acquire,policy='share'):
        assert t not in screen
        reads=0
        def look():
            nonlocal reads
            reads+=1
            return acquire()
        if t==at:
            policy='decline' if mode in ('decline','silent') else 'no_slot'
            q=ticket(seed,book,rev(),t)
            state['threads'].append(q)
            tag={'decline':'declined','no_slot':'no_slot','silent':None}.get(mode,'busy')
            receive(t,[tag] if tag and (phase=='awake' or tag=='no_slot') else [])
        elif latest():
            assert latest()['closed'] is None
            if state['committed'] is None:
                assert latest()['used']==t
                if mode=='before_share':policy='late_revoke'
        w=original[0](seed,t,book,phase,look,policy)
        if latest() and t>at and mode=='before_share':
            assert reads==1 and w is None
            receive(t,['withdrawn'])
        state['calls'].append(dict(t=t,reads=reads,delivered=bool(w)))
        if latest() and w and state['committed'] is None:state['receipt']=w['event']
        return w

    def pay(seed,t,revision,kind):
        if t in screen or (latest() and latest()['closed'] is not None):
            state['blocks'].append(t)
            return False
        return bank(seed,t,revision,kind)

    def advance(s,f,seed):
        if s['steps'] in screen:f=dict(f,screen=[0,500])
        if meter and not meter.ready:f=dict(f,permit=False)
        if intervene:f=intervene(x,s,f,state,meter)
        return original[1](s,f,seed)

    def cut(stage,t):
        nonlocal bank,x,side,state
        if checkpoint and checkpoint.wants(stage,t):
            balance=bank.finish()
            x,side,state=checkpoint.save(stage,t,x,side,state,balance,meter)
            bank=joined.Balance(model,path)
            assert bank.finish()==balance
            bank=joined.Balance(model,path)

    with patch.object(link,'visit',visit),patch.object(link,'advance',advance):
        for row in plan:
            t=row['t']
            q=latest()
            if q and t==at+1:
                tags={'reverse':['offer','withdrawn'],'conflict':['withdrawn','offer'],
                      'new':['withdrawn','offer'],'new_commit':['withdrawn','offer'],'stale':['withdrawn','offer'],
                      'decline_late':['offer','declined'],'pause':[]}.get(mode,['offer'])
                receive(t,tags)
                cut('inbox',t)
            elif q and t==at+2 and mode in ('new','new_commit','stale'):
                if mode in ('new','new_commit'):
                    fresh=renew(q,t,rev(),initiated_by='B',willing=True)
                    assert fresh and fresh['key']!=q['key']
                    state['threads'].append(fresh)
                receive(t,['offer'])
            elif q and t==at+2 and mode in ('before_offer','delayed'):
                receive(t,['withdrawn'],int(mode=='delayed')*2)
            elif q and state['committed'] is None and t>q['through'] and q['closed'] is None:
                receive(t,[])
            if t in screen and x['pending']:x['pending']=None
            if meter:row=meter.start(x,row)
            r=core.tick(x,row,case,pay,pads,side)
            if meter:
                if not meter.ready:
                    assert not r['moved']
                    r['interlock']=False
                meter.settle(x,r)
            if latest() and t>at:
                x['checked']=True
                req=x['scene']['inner']['A']['request']
                if r['accepted']:state['accepted']=t
                if req and req['start']==state['accepted']:req['due']=min(req['due'],at+9)
                if r['offer'] is not None and mode=='after_offer':
                    assert not r['moved']
                    receive(t,['withdrawn'])
                if r['moved']:
                    assert state['receipt'] and t<=at+9 and latest()['closed'] is None
                    state['committed']=t
                    if mode in ('after_commit','new_commit'):
                        # Withdraw future disclosure after a committed world change.
                        collect(latest(),t,[signal(latest(),t,'withdrawn')],
                                revision=latest()['scope'][5],awake=True,willing=False)
            cut('end',t)
    assert original==(link.visit,link.advance)
    return dict(records=x['ledger'],balance=bank.finish(),summary=joined.stats(x),state=state,
                final=digest([x,side,state]),history=x['history'])


def controls():
    count=0
    for why in ('busy','no_slot'):
        for end in ('withdrawn','declined'):
            for rev in (False,True):
                q=ticket('unit','red1',1,99)
                opts=dict(revision=1,awake=True,willing=True)
                first=signal(q,99,why,author='scheduler' if why=='no_slot' else 'B')
                assert not collect(q,99,[first],**opts)
                a=signal(q,100,'offer')
                b=signal(q,100,end)
                assert not collect(q,100,[a,b] if rev else [b,a],**opts)
                assert not collect(q,100,[a],**opts) and q['status']==end
                assert len(q['history'])==3 and not renew(q,101,1,initiated_by='A',willing=True)
                count+=1
    q=ticket('unit','red1',1,99)
    first=signal(q,99,'busy')
    assert not collect(q,99,[first],**opts)
    news=signal(q,100,'offer')
    for k,v in [('author','scheduler'),('author','C'),('to','B'),('thread','other'),('issued',True),
                ('issued',101),('kind','other')]:
        assert not collect(q,100,[dict(news,**{k:v})],**opts)
    for k,v in [('revision',2),('awake',False),('willing',False)]:
        assert not collect(deepcopy(q),100,[news],**{**opts,k:v})
    assert not collect(deepcopy(q),110,[news],**opts)
    alt=deepcopy(q)
    assert not collect(alt,100,[dict(news,nonce=first['nonce'])],**opts) and alt['status']=='conflict'
    assert collect(q,100,[news],**opts) and not collect(q,100,[news],**opts)
    assert not collect(q,101,[signal(q,99,'withdrawn')],**opts) and q['closed']==101
    return count


def sweep(model,path,log,pads,old,base,obs,make=None):
    from collections import Counter
    orders=controls()
    pairs={}
    totals={}
    count=0
    for item in old['pairs']:
        i=item['seed']
        at=item.get('t')
        if at is None:
            a=one(model,path/str(i),log,pads,i,None)
            assert not a['state']['threads']
            for k in ('summary','balance','records'):assert a[k]==item['normal'][k]
            count+=1
            continue
        archive=base['pairs'][str(i)]
        witness=next(g for g in obs['trials'] if g['seed']==i)
        assert witness['cut']==at and witness['withdrawal_ledger']==archive['busy']['records'][at+1:]
        def sample(name,**kw):
            p=path/str(i)/name
            ck=make(p,at) if make else None
            a=one(model,p,log,pads,i,at,name,checkpoint=ck,**kw)
            r=a['records']
            assert r[:at]==archive['busy']['records'][:at] and not r[at]['read']
            if name in ('busy','decline','no_slot'):
                for k in ('summary','balance','records'):assert a[k]==archive[name][k],(i,k)
            s=a['state']
            suffix=r[at+1:]
            reads=sum(z['read'] is not None for z in suffix)
            offers=sum(z['offer'] is not None for z in suffix)
            motion=sum(z['moved'] for z in suffix)
            calls=[z for z in s['calls'] if z['t']>at]
            if name in ('conflict','reverse','decline_late','stale','opt_out','silent','decline','pause'):
                assert not any([calls,reads,offers,motion,s['opened']])
            if name in ('conflict','reverse','stale'):
                assert s['threads'][0]['status']=='withdrawn'
            if name=='before_share':
                assert not any([reads,offers,motion]) and calls==[dict(t=at+1,reads=1,delivered=False)]
            if name in ('delayed','before_offer'):assert reads==1 and not offers and not motion
            if name=='after_offer':assert reads==offers==1 and not motion
            if name=='after_commit':
                assert a['summary']['motions']==archive['busy']['summary']['motions']
                assert a['summary']['work_mJ']==archive['busy']['summary']['work_mJ']
                assert reads==1 and len(calls)==1
            if name=='new':
                assert s['threads'][0]['status']=='withdrawn' and s['opened']==[at+2]
                assert calls[0]['delivered'] and calls[0]['t']==at+2
            if name=='silent':assert [h['msg']['kind'] for h in s['threads'][0]['history']]==['offer']
            assert a['balance']['paid']==len(s['calls']) and not a['balance']['held']
            totals.setdefault(name,Counter()).update(trials=1,read=int(bool(reads)),move=motion,
                    proposed=offers,accepted=sum(z['accepted'] for z in suffix),
                    verified_after_move=int(bool(motion and reads>1)))
            return dict(state=s,balance=a['balance'],summary=a['summary'],suffix=suffix,
                        final=a['final'],cuts=ck.trace if ck else [])
        pairs[str(i)]={name:sample(name) for name in
            ('busy','no_slot','decline','conflict','reverse','before_share','before_offer',
             'delayed','after_offer','after_commit','new','stale','opt_out','silent','pause','decline_late')}
        if make:
            assert len({pairs[str(i)][k]['cuts'][0]['tip'] for k in ('busy','no_slot','decline')})==3
    assert count==5 and len(pairs)==19 and totals['new']['move']>0
    assert totals['busy']['move']==totals['after_commit']['move']==11
    extra={}
    for case in ('touch_loss300','touch_conflict','no_view','no_authority','no_contact',
                 'late_withdraw','no_power','touch_repeat','touch_future'):
        a=one(model,path/case,log,pads,None,99,'new',case=case)
        assert a['summary']['motions']==[36],case
        extra[case]=a['summary']
    a=one(model,path/'covered',log,pads,None,99,'new',screen=[101])
    assert a['summary']['motions']==[36] and not a['records'][101]['read']
    extra['covered']=a['summary']
    return pairs,dict(conditions=totals,unpaired=count,pairs=len(pairs),vetoes=extra,permutations=orders)
