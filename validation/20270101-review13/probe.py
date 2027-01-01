# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Read-only review of finite link_03 experiments. No persistent actors or controller changes."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch

if not __debug__:raise RuntimeError('enable assertions')
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'20270101-link03'))
import origins,connection,continuation,responses
from response_lab import Invitation,Reply
from work_lab import change
from ledger import digest,Conflict
from room import C_J_K


def order_controls():
    """Diagnostic only. Is withdrawal sticky across a one-slot deferral?"""
    cases={}
    for initial in ['busy','no_slot']:
        for order in [('withdrawn','new_offer'),('new_offer','withdrawn'),
                      ('declined','new_offer'),('new_offer','declined')]:
            i=Invitation('control','red1',1,10)
            who='B' if initial=='busy' else 'scheduler'
            assert i.receive(Reply(i.id,who,'A',10,initial),10)
            seen=[i.receive(Reply(i.id,'B','A',11,word),11) for word in order]
            cases['/'.join((initial,)+order)]=dict(accepted=seen,status=i.status)
    for label in ('withdrawn','declined'):
        i=Invitation('control','red1',1,10)
        assert i.receive(Reply(i.id,'B','A',10,label),10)
        assert not i.receive(Reply(i.id,'B','A',11,'new_offer'),11)
        assert i.status==label
    return cases


def replay_pair(model,folder,prior,pads,i,t,mode,expected,late_stop=False):
    # Observe the exact checkpoint exposed by continuation.save. The invitation
    # remains with the harness. Never remove it from a stored source.
    oldtick=continuation.tick
    oldreceive=Invitation.receive
    snap=[]
    withdrawals=[]
    def watch(x,row,case,pay,pad,side):
        r=oldtick(x,row,case,pay,pad,side)
        if row['t']==t:
            q=continuation.save(x,side)
            assert continuation.save(*continuation.load(q))==q
            snap.append(q)
        return r

    def receive(self,msg,now):
        if late_stop and msg.kind=='new_offer' and not withdrawals:
            # B's explicit withdrawal is supplied BEFORE the scheduled opportunity.
            # The room permission mechanism is unmodified. This is an offline conflict test.
            withdrawals.append(oldreceive(self,Reply(self.id,'B','A',now,'withdrawn'),now))
        return oldreceive(self,msg,now)

    with patch.object(continuation,'tick',watch),patch.object(Invitation,'receive',receive):
        result=responses.branch(model,folder,prior,pads,i,t,mode,True)
    assert continuation.tick is oldtick and Invitation.receive is oldreceive
    assert len(snap)==1 and len(withdrawals)==int(late_stop)
    if not late_stop:assert result==expected
    return snap[0],result,withdrawals


def social(model,folder,prior,pads,older,new):
    paired=[]
    count=Counter()
    for example in older['pairs']:
        if 't' not in example:continue
        i,t=example['seed'],example['t']
        archived=new['pairs'][str(i)]
        a,b,c=[archived[k] for k in ('busy','decline','no_slot')]
        def run(name,mode,base,late=False):
            return replay_pair(model,folder/str(i)/name,prior,pads,i,t,mode,base,late)
        busy,b1,_=run('busy','busy',a)
        refusal,b2,_=run('decline','decline',b)
        unavailable,b3,_=run('no_slot','no_slot',c)
        stop,b4,accepted=run('withdrawal_first','busy',a,True)
        assert stop==busy and b1['records'][:t+1]==b4['records'][:t+1]
        assert b2['response']['status']=='declined'
        assert not any(z['t']>t for z in b2['calls'])
        assert not any(z['moved'] for z in b2['records'][t+1:])
        def moved(arm):
            return any(z['moved'] for z in arm['records'][t+1:])
        def read(arm):
            return any(z['read'] is not None for z in arm['records'][t+1:])
        assert [z['response']['history'][0]['kind'] for z in (b1,b2,b3)]==['busy','declined','no_slot']
        now=moved(example['normal'])
        later=moved(b1)
        label={(True,True):'both',(True,False):'immediate_only',
               (False,True):'deferred_only',(False,False):'neither'}[now,later]
        flags=dict(same_base_checkpoint=busy==refusal==unavailable,
                   divergent_after_identical_follow_up=b1['records'][t+1:]!=b2['records'][t+1:],
                   same_busy_no_slot_actions=b1['records']==b3['records'],
                   declined_new_reads=read(b2),withdrawal_recorded=accepted[0],
                   after_withdrawal_read=read(b4),after_withdrawal_motion=moved(b4),
                   after_withdrawal_offer=any(r['offer'] is not None for r in b4['records'][t+1:]),
                   withdrawal_same_as_busy=b4==b1)
        count[label]+=1
        for k,v in flags.items():count[k]+=int(v)
        paired.append(dict(seed=i,cut=t,tips=[p['tip'] for p in [busy,refusal,unavailable]],
            before=digest(example['normal']['records']),after=[z['final'] for z in (b1,b2,b3,b4)],
            withdrawal_attempt=dict(author='B',at=t+1,kind='withdrawn',accepted=accepted[0]),
            withdrawal_ledger=b4['records'][t+1:],crossover=label,flags=flags))
    assert len(older['pairs'])==24 and len(paired)==19
    assert count['both']+count['immediate_only']==13
    assert count['both']+count['deferred_only']==11
    return paired,dict(count,matched=len(paired),outside_comparison=5)


def receipt_controls():
    """Synthetic one-step charged receipt kept, lost or presented to the wrong state."""
    class Model:
        X={'ATP_J':0,'core_heat_J':1,'world_heat_J':2}
    before={'t':37,'y':[1.0]+[0.]*64}
    p=dict(t=35,revision=0,mm=245,work_total_mJ=0)
    e=dict(t=36,revision=1,moved=True,interlock=True,mm=261,work_total_mJ=16)
    bank={}
    def pay(body,receipts):return change(body,Model,'M','A','control',e,p,receipts,4)
    after,posted=pay(before,bank)
    assert posted and pay(after,bank)==(after,False)
    try:pay(before,bank)
    except Conflict:pass
    else:raise AssertionError('inconsistent state accepted')
    retry,again=pay(after,{})
    return dict(complete_repeat=False,stale_body_rejected=True,missing_receipt_posts=again,
                extra_mJ=round((after['y'][0]-retry['y'][0])*1000))


def payments(m,archive,log):
    """Independently fork each committed body. No missing receipt in the original."""
    rows=[]
    for name,arm in archive.items():
        trial=arm['trial']
        events=trial['records']
        run=None
        if name=='ordinary':run=continuation.day.RUN
        if name=='new_slot':run=continuation.day.RUN+'/control/0'
        assert run and len(events)==112
        for key,entry in arm['charges'].items():
            t=entry['t']
            record=next(a for a in arm['records'] if a['t']==t)
            body=dict(y=[record['fields'][field] for field in m.NAMES],t=t+1,
                      ambient_mC=record['room']['energy_mJ']//C_J_K,carry_mJ=record['carry_mJ'],
                      credited_mJ=record['cumulative_room_mJ'])
            a,b=events[t],events[t-1]
            assert digest(body)==entry['after']==record['body']
            assert key==digest([run,'A','M','red1',a['revision']])
            def post(book):
                return change(body,m,'M','A',run,a,b,book,4)
            kept=deepcopy(arm['charges'])
            assert post(kept)==(body,False) and kept==arm['charges']
            missing=deepcopy(kept)
            del missing[key]
            fork,posted=post(missing)
            assert digest(body)==entry['after']
            err=round(1000*(body['y'][m.X['ATP_J']]-fork['y'][m.X['ATP_J']]))
            assert not posted or err==-entry['delta_mJ']['ATP_J']
            rows.append(dict(branch=name,t=t,source=entry['after'],repeat_when_complete=False,
                             repeat_when_detached=posted,extra_mJ=err,after=digest(fork),
                             work_event=digest(a)))
    assert len(rows)==3
    original=log['arms']['connected']['records']
    measured=archive['ordinary']['trial']['records']
    same=sum(all(a[k]==b[k] for k in ('choice','accepted','offer','moved','mm'))
             for a,b in zip(original,measured,strict=True))
    return rows,dict(commits=len(rows),intact_second_cost=0,detached_second_cost=sum(r['repeat_when_detached'] for r in rows),
                     per_fork_extra_mJ=sorted(r['extra_mJ'] for r in rows),unchanged_action_windows=same)


if __name__=='__main__':
    z=order_controls()
    print('Explicit refusal at invitation time stays closed.')
    print('Next-window conflicts using busy or no slot first:',Counter(x['status'] for x in z.values()))
    print('Synthetic receipt test',receipt_controls())

