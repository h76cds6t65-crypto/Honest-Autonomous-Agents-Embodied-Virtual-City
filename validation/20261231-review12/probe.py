# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Read-only experiment on Link 01. No revision to the decision logic or archive.
The test injects one input condition into an existing observation call, then
restores the normal fixture. The private harness supplies the pinned time series.
"""
from unittest.mock import patch
from collections import Counter
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'20261231-link01'))
import joined
import link_study as link
from day import RUN,digest,N


def observe(model,work,rows,touch,seed=RUN,condition='normal',at=99):
    work.mkdir(parents=True)
    pay=joined.Balance(model,work)
    state=link.cold_start(seed)
    orig_visit,orig_adv=link.visit,link.advance
    calls=[]
    regular=[]

    def visit(run,t,book,phase,acquire,mode='share'):
        if t==at and condition not in ('normal','screen','two_screens'):
            mode=condition
        count=0
        def sample():
            nonlocal count
            count+=1
            return acquire()
        event=orig_visit(run,t,book,phase,sample,mode)
        calls.append(dict(t=t,mode=mode,phase=phase,reads=count,delivered=event is not None))
        return event

    def advance(s,f,run):
        t=s['steps']
        if (condition=='screen' and t==at) or (condition=='two_screens' and t in (at,at+1)):
            f=dict(f,screen=[0,500])
        nxt,output=orig_adv(s,f,run)
        if t==at or output['lab']['A'].get('choice')=='inspect':
            regular.append(dict(t=t,screen=f['screen'],choice=output['lab']['A'].get('choice'),
                               reason=output['people']['A']['reason']))
        return nxt,output

    with patch.object(link,'visit',visit),patch.object(link,'advance',advance):
        for row in rows:
            link.cycle(state,row,'connected',pay,touch)
    assert link.visit is orig_visit and link.advance is orig_adv
    assert len(state['ledger'])==N
    balance=pay.finish()
    return dict(calls=calls,ordinary=regular,records=state['ledger'],witness=state['heard'],
                balance=balance,summary=joined.stats(state),final_state=digest(state))


def run(model,root,archive,touch):
    rows=archive['M'][0]
    results={}
    observed={}
    plan=[('normal',99),('no_slot',99),('decline',99),('leave',99),('blocked',99),
          ('late_revoke',99),('no_slot',37),('no_slot',104),('screen',99),('screen',100),('two_screens',99)]
    for k,t in plan:
        name=k+'_'+str(t)
        a=observe(model,root/name,rows,touch,condition=k,at=t)
        old=archive['arms']['connected']
        assert a['records'][:t]==old['records'][:t]
        if k=='normal':
            for key in ('summary','records','witness','balance'):
                assert old[key]==a[key]
        results[name]=a
        rec=a['records'][t]
        observed[name]=dict(at=t,mm=a['summary']['mm'],moved=a['summary']['motions'],
            paid=a['balance']['paid'],label=rec['diagnosis'],read=rec['read'] is not None,
            later_calls=sum(c['t']>t for c in a['calls']),
            delivered=sum(c['delivered'] for c in a['calls']),
            ordinary=next(r for r in a['ordinary'] if r['t']==t),
            confirmed_latest_revision=a['summary']['confirmed_last'])
    two=results['two_screens_99']
    checks=two['ordinary']
    assert all(any(o['t']==t and o['screen']==[0,500] for o in checks) for t in (99,100))
    contrast=dict(extra_diagnostic=two['records'][99]['diagnosis'],
                  next_ordinary_inspect=next(o['reason'] for o in checks if o['t']==100),
                  last_move=two['summary']['motions'][-1])
    modes=['no_slot','decline','leave','blocked','late_revoke']
    alias=[results[k+'_99'] for k in modes]
    assert all(not next(c for c in a['calls'] if c['t']==99)['delivered'] for a in alias)
    assert not any(c['reads'] for a in alias[:-1] for c in a['calls'] if c['t']==99)
    # late_revoke operates after acquisition and before disclosure.
    assert next(c for c in alias[-1]['calls'] if c['t']==99)['reads']==1
    groups=archive['groups']
    fixed={b['seed']:b for b in archive['adapted']}
    counts=Counter()
    paired=[]
    for g in groups:
        i=g['seed']
        target=fixed.get(i,g)
        plan=rows[:96]+fixed[i]['rows'] if i in fixed else rows
        seed=RUN+'/control/'+str(i)
        ref=observe(model,root/str(i)/'normal',plan,touch,seed)
        assert ref['summary']==target['summary'] and ref['balance']==target['balance']
        item=dict(seed=i,normal=ref)
        paired.append(item)
        wake=next((c for c in ref['calls'] if c['t']>=96),None)
        if not wake or not wake['delivered']:
            counts['no_available_wake_check']+=1
            continue
        t=wake['t']
        absent=observe(model,root/str(i)/'missing',plan,touch,seed,'no_slot',t)
        refusal=observe(model,root/str(i)/'declined',plan,touch,seed,'decline',t)
        item.update(t=t,missing=absent,declined=refusal)
        assert ref['records'][:t]==absent['records'][:t]==refusal['records'][:t]
        for a in (absent,refusal):
            assert any(c['t']==t and not c['delivered'] and not c['reads'] for c in a['calls'])
        counts['matched']+=1
        counts['null_label_on_missing']+=absent['records'][t]['diagnosis'] is None
        counts['regular_inspections_later']+=any(o['t']>t and o['choice']=='inspect' for o in absent['ordinary'])
        counts['declined_second_move']+=len(refusal['summary']['motions'])==2
        counts['same_balance']+=absent['balance']==refusal['balance']
        counts['after_decline']+=any(c['t']>t for c in refusal['calls'])
        counts['same_end_state']+=absent['final_state']==refusal['final_state']
        counts['same_ledger']+=absent['records']==refusal['records']
        counts['other_calls_after_absence']+=any(c['t']>t for c in absent['calls'])
        counts['normal_second_move']+=len(ref['summary']['motions'])==2
        counts['absent_second_move']+=len(absent['summary']['motions'])==2
        counts['normal_offer']+=bool(ref['summary']['next_offer'])
        counts['absent_offer']+=bool(absent['summary']['next_offer'])
    # Equality here describes information lost to the day, never an acceptance target.
    return dict(fixed=results,pairs=paired),dict(fixed=observed,paired=counts,two_screens=contrast,
        same_state_count=len(set(a['final_state'] for a in alias)),
        same_ledger_count=len(set(digest(a['records']) for a in alias)),
        conditions_at_wake=modes,controller_changed=False)
