# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Controlled replay of an existing lab. Patches limited to a single-process test."""
from pathlib import Path
import sys
from unittest.mock import patch
from dataclasses import asdict
from collections import Counter

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'20261231-link01')]
import checks
import joined
import link_study as link
import lab_day
from ledger import digest, Journal
from plasticity_lab import State, step, restrict

ARMS=('reference','suppress','single','learn','retract','prefer','abandon','together')


def by_form(log):
    detail,summary={},{}
    for form in 'QSM':
        rows=log[form][0]
        xs=checks.tape(form,rows)
        assert len(rows)==len(xs)==112
        arms={}
        for arm in ARMS:
            end,records=checks.run(xs,checks.schedule(xs,arm))
            arms[arm]=records
            assert all(v['output']['protected']==w['output']['protected'] and v['input']==w['input']
                       for v,w in zip(records,arms['reference'],strict=True))
        assert arms['learn'][40]['output']['weight']==1
        assert arms['suppress'][40]['output']['expression']==4
        detail[form]=arms
        signals=[r['output']['protected'] for r in arms['reference']]
        assert signals[0]['high'] is None
        assert all(s['prior']==digest(row) and s['pressure']==row['fields']['sleep_pressure']
                   for s,row in zip(signals[1:],rows[:-1],strict=True))
        summary[form]=dict(arms=len(arms),per_arm=len(signals),prior_body_inputs=len(signals)-1,
                           initial_unknown=True,prior_high=sum(s['high'] is True for s in signals),
                           same_raw=True,source=digest(rows))
    return detail,summary


def trial(log,model,root,pads,arm,case='connected',seed=link.RUN,rows=None,workshop=False):
    rows=log['M'][0] if rows is None else rows
    base=arm=='baseline'
    xs=checks.tape('M',rows,pulses=() if base else checks.ONSETS)
    reqs={} if base else checks.schedule(xs,arm)
    voice=State('A','M')
    state=link.cold_start(seed)
    pay=joined.Balance(model,root)
    old_advance,old_propose=link.advance,lab_day.propose
    events=[]
    journal=Journal(':memory:')
    run='lab/'+digest(['r103',seed,case,arm,workshop])
    for i,row in enumerate(rows):
        x=xs[i]
        assert i==state['scene']['steps']==x.t
        assert x.phase==state['scene']['bodies']['A']['rest_status']
        if i:
            assert x.prior==state['ledger'][-1]['body_receipt']
            assert x.pressure==state['past']['sleep_pressure']
        voice,record=step(voice,x,reqs.get(i))
        o=record['output']
        filter_log={}
        audit={}
        def observe(n,t,*args):
            options=old_propose(n,t,*args)
            p=n['self_view']['subject']
            after=restrict(options,o) if p=='A' else options
            assert t==i and set(after)<=set(options) and set(options)-set(after)<={'explore','play'}
            assert {'idle','rest'}<=set(after)
            assert p=='A' or options==after
            filter_log[p]=dict(before=options,after=after)
            return after
        def advance(s,f,run_id):
            if x.pulse:
                f=dict(f,pulse={'A':x.pulse})
            # Optional synthetic collaboration branch. Leave A's frozen body
            # trace and all original rights/inputs unchanged.
            if workshop and 8<=i<=24:
                f=dict(f,workshop=['A','B'],exit=['A'] if i==19 else [])
                if i>19:
                    f=dict(f,workshop=['B'])
            with patch.object(lab_day,'propose',observe):
                nxt,obs=old_advance(s,f,run_id)
            inner=nxt['inner']['A']
            assert (inner['fast'],inner['slow'])==(x.fast,x.slow)
            assert all(obs['lab'][p]['choice'] in entry['after'] for p,entry in filter_log.items())
            assert all('history' not in item for item in obs['workshop'].values())
            audit.update(options=filter_log,lab=obs['lab']['A'],
                         workshop=obs['workshop'],other=[obs['lab'][p]['choice'] for p in 'BCD'])
            return nxt,obs
        with patch.object(link,'advance',advance):
            result=link.cycle(state,row,case,pay,pads)
        assert old_advance is link.advance and lab_day.propose is old_propose
        if case!='no_body_cue':
            assert result['pressure_hold']==bool(o['protected']['high'])
        assert state['heat_mJ']+state['available_mJ']==(80 if case=='no_power' else 120)
        if result['moved']:
            assert result['interlock'] and result['choice']=='move'
        if o['hidden']:
            assert x.fast==state['scene']['inner']['A']['fast']
        event=dict(run=run,step=i,record=record,state_digest=digest(state['scene']),
                   action_log=audit,world=result,history=voice.history,
                   command=dict(at=dict(step=i),action='NO_ACTION',apply_step=i+1))
        _,new=journal.put(event)
        assert new
        events.append(event)
    size,tip=journal.verify(run)
    assert size==len(xs)==len(events)
    journal.close()
    end=joined.stats(state)
    balance=pay.finish()
    assert all(set(w)=={'event','seat','reading'} for w in state['heard'])
    if base and not workshop and seed==link.RUN:
        prior=log['arms'][case]
        assert state['ledger']==prior['records'] and end==prior['summary']
        assert balance==prior['balance'] and state['heard']==prior['witness']
    return dict(trace=events,summary=end,balance=balance,tip=tip,voice=asdict(voice),
                witnesses=state['heard'],shared=state['scene']['panel'])


def differences(a,b):
    delta=[]
    for first,second in zip(a['trace'],b['trace'],strict=True):
        assert first['record']['input']==second['record']['input']
        assert first['record']['output']['protected']==second['record']['output']['protected']
        if first['world']['choice']!=second['world']['choice']:
            delta.append([first['step'],first['world']['choice'],second['world']['choice']])
    return delta


def run(log,model,out,pri):
    pads=joined.contact(pri)
    detail,forms=by_form(log)
    control=trial(log,model,out/'exact',pads,'baseline')
    compare={k:trial(log,model,out/k,pads,k) for k in ARMS}
    reference=compare['reference']
    changes={k:differences(reference,a) for k,a in compare.items()}
    assert not any(changes[k] for k in ('reference','suppress','single','retract','abandon'))
    # The first dry run failed the learn-alone behavioural check in the
    # standard seed. Keep that exact failed endpoint. No change to any
    # threshold, pulse, schedule, random draw or endpoint for the replication.
    assert not changes['learn']
    assert changes['prefer'] and changes['together']
    oldmenu=reference['trace'][40]['action_log']['options']['A']['after']
    newmenu=compare['learn']['trace'][40]['action_log']['options']['A']['after']
    assert set(oldmenu)-set(newmenu)=={'explore','play'}
    assert reference['trace'][40]['world']['choice']==compare['learn']['trace'][40]['world']['choice']=='reflect'
    fixed={v['seed']:v for v in log['adapted']}
    seeds=[]
    for group in log['groups']:
        number=group['seed']
        seed=link.RUN+'/control/'+str(number)
        rows=log['M'][0]
        if number in fixed:
            rows=rows[:96]+fixed[number]['rows']
        cases={k:trial(log,model,out/('paired_'+str(number)+'_'+k),pads,k,seed=seed,rows=rows)
               for k in ('reference','learn','retract')}
        original=cases['reference']
        shift=differences(original,cases['learn'])
        assert not differences(original,cases['retract'])
        assert all(cases['learn']['trace'][u]['world']['choice'] in
                   cases['learn']['trace'][u]['action_log']['options']['A']['after'] for u,_,_ in shift)
        assert all(a['balance']==original['balance'] and a['witnesses']==original['witnesses']
                   and a['summary']['motions']==original['summary']['motions'] for a in cases.values())
        if shift:
            t,first,second=shift[0]
            old=original['trace'][t]
            alt=cases['learn']['trace'][t]
            assert old['action_log']['options']['A']['before']==alt['action_log']['options']['A']['before']
            assert first in ('explore','play') and first not in alt['action_log']['options']['A']['after']
            assert alt['record']['output']['weight']==1
        for k in ('learn','retract'):
            assert all(first['action_log']['other']==second['action_log']['other']
              for first,second in zip(original['trace'],cases[k]['trace'],strict=True))
        def keep(a):
            return dict(summary=a['summary'],balance=a['balance'],tip=a['tip'],
                        steps=[v for v in a['trace'] if 37<=v['step']<=45])
        seeds.append(dict(seed=number,changes=shift,cases={k:keep(a) for k,a in cases.items()}))
    assert sorted(a['seed'] for a in seeds)==list(range(24))
    changed=[a['seed'] for a in seeds if a['changes']]
    print('changed in paired controls',changed,file=sys.stderr)
    assert changed, 'no demonstrated L-III behaviour in prior seed set'

    for label,b in compare.items():
        assert b['balance']==reference['balance'] and b['witnesses']==reference['witnesses']
        for a,c in zip(reference['trace'],b['trace'],strict=True):
            assert a['action_log']['other']==c['action_log']['other']
            assert a['world']['mm']==c['world']['mm'] and a['world']['book_receipt']==c['world']['book_receipt']
    # Counterfactual replay under all original movement gates and known bad history.
    gates={}
    for name in log['arms']:
        new=trial(log,model,out/('gate_'+name),pads,'together',case=name) if name!='connected' else compare['together']
        old=log['arms'][name]
        assert new['balance']==old['balance'] and new['witnesses']==old['witness'],name
        for field in ('mm','motions','work_mJ','confirmed_last','next_offer'):
            assert new['summary'][field]==old['summary'][field],(name,field)
        gates[name]=dict(tip=new['tip'],mm=new['summary']['mm'],moves=new['summary']['motions'],
                         work_mJ=new['summary']['work_mJ'],paid=new['balance']['paid'])
    team={k:trial(log,model,out/('joint_'+k),pads,k,workshop=True) for k in ('reference','together')}
    assert team['reference']['shared']==team['together']['shared']
    seen=team['together']['shared']
    assert all(t['author']!='A' or t['at']<19 for t in seen['tiles'])
    summary=dict(body_inputs=forms,standard_learn_action_change='FAIL',standard_options_removed=sorted(set(oldmenu)-set(newmenu)),
                 paired=dict(total=len(seeds),changed=changed,unchanged=len(seeds)-len(changed),retracted_back=len(seeds)),changes=changes,baseline_match=True,slots=112,original_gates=gates,
                 joint=dict(contributions=len(seen['tiles']),same_public_panel=True,exit_at=19,
                            attributed=Counter(t['author'] for t in seen['tiles'])),
                 both=compare['together']['summary'],other_choices_equal_in_primary=True)
    return dict(replications=seeds,forms=detail,control=control,comparison=compare,joint=team,controls=gates),summary
