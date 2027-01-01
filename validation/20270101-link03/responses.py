# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Paired wake trial. Opt-in signals are counterfactual inputs, never inferred from absence."""
from unittest.mock import patch
from dataclasses import replace
from collections import Counter
import continuation as core
import joined,link_study as link
from ledger import digest
from response_lab import Reply,Invitation


def negatives():
    i=Invitation('trial','book',3,9)
    ok=Reply(i.id,'B','A',9,'busy')
    wrong=Invitation('trial','book',4,9)
    for field,value in [('thread',wrong.id),('author','A'),('author','scheduler'),
                        ('at',8),('at',10),('at',9.),('kind','new_offer'),('to','C')]:
        assert not i.receive(replace(ok,**{field:value}),9)
    assert not i.history and i.receive(ok,9)
    new=replace(ok,at=10,kind='new_offer')
    assert not i.receive(ok,9) and not i.receive(new,11)
    assert i.receive(new,10) and not i.receive(new,10)
    for label in ['declined','withdrawn',None]:
        other=Invitation('trial','book',3,9)
        if label:assert other.receive(replace(ok,kind=label),9)
        assert not other.receive(new,10)


def branch(model,folder,log,pads,i,at,mode,offer=False,screen=(),case='connected',meter=None):
    plan,seed=core.plan(log,i)
    x=link.cold_start(seed)
    folder.mkdir(parents=True,exist_ok=True)
    bank=joined.Balance(model,folder)
    side={}
    saved=link.visit,link.advance
    receipt=None
    calls=[]
    blocked=[]
    retried=False
    def visit(run,t,book,phase,acquire,policy='share'):
        nonlocal receipt
        if t==at:
            policy={'busy':'no_slot','silent':'decline'}.get(mode,mode)
        reads=0
        def look():
            nonlocal reads
            reads+=1
            return acquire()
        assert t not in screen
        w=saved[0](run,t,book,phase,look,policy)
        calls.append(dict(t=t,reads=reads,delivered=bool(w)))
        if t==at and w is None:
            # The sender fixture knows its own availability. This does not expose it to A.
            receipt=Invitation(run,book,x['episode']['revision'],t)
            tag={'decline':'declined','busy':'busy','no_slot':'no_slot','leave':'withdrawn'}.get(mode)
            if tag and (tag=='no_slot' or phase=='awake'):
                who='scheduler' if tag=='no_slot' else 'B'
                assert receipt.receive(Reply(receipt.id,who,'A',t,tag),t)
        return w

    def advance(s,f,run):
        if s['steps'] in screen:f=dict(f,screen=[0,500])
        if meter and not meter.ready:f=dict(f,permit=False)
        return saved[1](s,f,run)

    def pay(run,t,rev,kind):
        if t in screen:
            blocked.append(t)
            return False
        return bank(run,t,rev,kind)

    with patch.object(link,'visit',visit),patch.object(link,'advance',advance):
        for row in plan:
            t=row['t']
            if receipt and offer and t==at+1:
                # No automatic query. A separate event supplied by B under this fixture.
                news=Reply(receipt.id,'B','A',t,'new_offer')
                valid=receipt.receive(news,t)
                assert not receipt.receive(news,t)
                if valid and t not in screen and row['prior']=='awake' and x['checked']:
                    x['checked']=False
                    retried=True
            if t in screen and x['pending']:
                x['pending']=None
                blocked.append(t)
            if meter:row=meter.start(x,row)
            r=core.tick(x,row,case,pay,pads,side)
            if meter:
                if not meter.ready:
                    assert not r['moved']
                    r['interlock']=False
                meter.settle(x,r)
            if t in blocked and r['diagnosis']=='no credit':r['diagnosis']='obscured'
            if retried:
                # A deferred slot expires immediately. Do not extend the original offer deadline.
                x['checked']=True
                req=x['scene']['inner']['A']['request']
                if req and req['start']>=at:req['due']=min(req['due'],at+9)
                if r['moved']:assert t<=at+9
    assert (link.visit,link.advance)==saved
    return dict(records=x['ledger'],balance=bank.finish(),summary=joined.stats(x),
                response=vars(receipt) if receipt else None,reopened=retried,blocked=blocked,
                final=digest([x,side,vars(receipt) if receipt else None]),calls=calls)


def test(model,folder,log,pads,previous):
    negatives()
    cases={}
    pairs={}
    counts=Counter()
    def one(name,*args,**kw):
        c=branch(model,folder/name,log,pads,*args,**kw)
        cases[name]=c
        return c
    for key,t in [('screen',99),('two_screens',99),('screen',100)]:
        name=key+'_'+str(t)
        times=[99,100] if key=='two_screens' else [t]
        c=one(name,None,99,'share',screen=times)
        before=previous['fixed'][name]
        assert before['records'][:t]==c['records'][:t]
        assert not any(r['read'] or r['offer'] for r in c['records'] if r['t'] in times)
        assert c['summary']['motions']==[36] and c['blocked']
    for mode in ('leave','late_revoke','blocked','silent','busy','no_slot'):
        c=one(mode,None,99,mode,offer=mode not in ('busy','no_slot'))
        assert not c['reopened'] and not any(call['t']>99 for call in c['calls'])
        assert c['summary']['motions']==[36]
        if mode in ('silent','blocked','late_revoke'):assert c['response']['status']=='unanswered'
    for k in ('no_authority','touch_loss300','late_withdraw'):
        assert one(k,None,99,'busy',True,case=k)['summary']['motions']==[36]
    for g in previous['pairs']:
        i=g['seed']
        t=g.get('t')
        group={}
        pairs[i]=group
        def sample(mode,offer=False):
            return branch(model,folder/str(i)/mode,log,pads,i,t,mode,offer)
        base=sample('share')
        assert all(base[k]==g['normal'][k] for k in ('summary','balance','records'))
        group['normal']=base['final']
        counts['normal_recovered']+=1
        if t is None:continue
        assert g['missing']['final_state']==g['declined']['final_state']
        counts['indistinguishable_before']+=1
        for mode,expect in [('no_slot','no_slot'),('decline','declined'),('busy','busy')]:
            trial=sample(mode,True)
            group[mode]=trial
            assert trial['records'][:t]==base['records'][:t]
            assert trial['response']['history'][0]['kind']==expect
            assert not trial['records'][t]['read'] and not trial['records'][t]['offer']
            assert not next(call['reads'] for call in trial['calls'] if call['t']==t)
            assert trial['balance']['paid']==len(trial['calls']) and not trial['balance']['held']
            if mode=='decline':
                assert not trial['reopened'] and not any(r['t']>t for r in trial['calls'])
                assert all(trial[k]==g['declined'][k] for k in ('summary','balance','records'))
            else:
                assert trial['reopened']
                assert trial['records'][:t+1]==g['missing']['records'][:t+1]
                counts[mode+'_fresh_read']+=int(trial['records'][t+1]['read'] is not None)
            counts[mode+'_offer']+=int(bool(trial['summary']['next_offer']))
            counts[mode+'_second_motion']+=int(len(trial['summary']['motions'])==2)
            if len(trial['summary']['motions'])==2:
                counts[mode+'_confirmed_second']+=int(trial['summary']['confirmed_last'])
            elif trial['summary']['next_offer']:
                accepted=any(r['accepted'] for r in trial['records'][t+1:])
                counts[mode+('_accepted_without_move' if accepted else '_not_taken')]+=1
            if mode=='busy':
                counts['immediate_second_motion']+=int(len(base['summary']['motions'])==2)
                counts['immediate_inside']+=int(abs(base['summary']['mm']-base['summary']['goal'])<=4)
            counts[mode+'_inside']+=int(abs(trial['summary']['mm']-trial['summary']['goal'])<=4)
        assert len({group[k]['final'] for k in ('busy','no_slot','decline')})==3
        counts['distinct_after']+=1
    assert counts['normal_recovered']==24 and counts['distinct_after']==19
    assert counts['busy_second_motion']>0 and not counts['decline_second_motion']
    return dict(cases=cases,pairs=pairs),dict(counts=counts,controls=len(cases),
        screens={k:[previous['fixed'][k]['summary']['mm'],c['summary']['mm']]
                 for k,c in cases.items() if 'screen' in k})

