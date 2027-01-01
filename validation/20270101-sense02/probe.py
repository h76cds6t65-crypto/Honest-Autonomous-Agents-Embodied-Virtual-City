# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Finite comparison using the daily_04 forks. No guest, no live sensing."""
from collections import Counter
from dataclasses import replace, asdict
from pathlib import Path
from unittest.mock import patch
import hashlib, json, sys, lzma

if not __debug__:
    raise RuntimeError("enable assertions")
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'20261230-source01'),str(here.parent/'20261231-link01')]
import restore
import joined
from source_branch import prepare, inspect, rumours, after
from source_check import from_hand, from_sight, DT, Packet, Observation
from travel_check import screen, ticks, interval, COUNT
from ledger import digest


def controls():
    for t in range(-16,17):
        possible=[i for i in range(-80,81) if ticks(i)==t]
        a,b=interval(t)
        assert list(range(a,b+1))==possible
        for goal in range(-45,46):
            if goal-4>b:
                assert all(goal-i>4 for i in possible)
            if goal+4<a:
                assert all(goal-i<-4 for i in possible)
    # A zero count spans both signs. A six mm error is not always visible.
    same=[(x,y) for x in range(-80,81) for y in (x-6,x+6)
          if -80<=y<=80 and ticks(x)==ticks(y)]
    assert len(same)==6 and (-3,3) in same
    return dict(signed_ticks=33,integer_displacements=161,pitch_mm=5,
                blind_signed_pairs_at_six_mm=same)


def read(p,h):
    raw=lzma.decompress(p.read_bytes())
    assert hashlib.sha256(raw).hexdigest()==h
    return raw


def fork(pri):
    p=pri/'research'
    before=[json.loads(v) for v in read(p/'source_01/branches.jsonl.xz',
        '79bd62f27f6d8114a303fe14ce7581a9a7ca515169b199d02b32e9fa97eee9df').splitlines()]
    link=json.loads(read(p/'link_01/records.json.xz',
        '709352a1e5a6aea810fd4b985617f8c88f257d0e8d8f155a11e4a4500061c6f6'))['paired']
    by_id={v['prior_receipt']:v for v in before}
    by_t={v['at']:v for v in link}
    assert len(by_t)==len(by_id)==len(before)==len(link)==82
    advance=restore.advance
    matched={}
    def watch(prev,frame,run):
        state,o=advance(prev,frame,run)
        if restore.BOOK not in o.get('object_deltas',{}):
            return state,o
        t=o['window']
        if by_t[t]['pairs']:
            pair,=by_t[t]['pairs']
            alt=pair['alternate']
            changed,obj=advance(prev,dict(frame,gain=alt),run)
            case=obj['study']['A']
            assert case['drive']==o['study']['A']['drive']
            matched[t]=dict(window=t,world=changed,gain=alt,run=run,goal=case['goal'],
                         start=prev['seen']['A'][-1],measurement=case['evidence'])
        return state,o
    with patch.object(restore,'advance',watch):
        old=restore.extract(p/'daily_04')
    assert len(matched)==79
    for v in old:
        t=v['window']
        assert by_t[t]['prior']==v['event'] and by_id[v['event']]['window']==t
        assert (v['measurement'] is not None)==(t in matched)
    return old,matched,by_id,by_t


def offset(p,amount):
    if not p:
        return None
    return replace(p,sample=replace(p.sample,values=(p.sample.values[0]+amount,)))


def capture(scene,ctx,bias):
    # A virtual roller attached at the start of a single, monotone stroke.
    # The fixture alone sees the object endpoints. It does NOT see the
    # desired position, the observer, the cause or the actuator gain.
    obj=scene['books'][ctx.book]
    delta=obj['position_mm']-ctx.start_mm
    t=(ctx.window+1)*DT
    assert abs(delta)<=80 and ctx.start_mm>=0
    return Packet(obj['object_id'],obj['revision'],Observation(ctx.subject(),COUNT,1,
                  t,t,(ticks(delta+bias),),arrival_kind='simulated',error_abs=(0,)))


def check_rejections(c,hand,eye,roller):
    now=(c.window+2)*DT
    obs=roller.sample
    def alter(**kw):return replace(roller,sample=replace(obs,**kw))
    bad={'missing':None,'empty':alter(values=()),'no_sample':replace(roller,sample=None),
         'boolean':alter(values=(True,)),'huge':alter(values=(10**400,)),
         'other_clock':alter(hz=2),'other_unit':alter(route=replace(COUNT,units=('mm',))),
         'stale':alter(sample=obs.sample-1),'future':alter(arrival=now+1),
         'other':alter(owner=replace(obs.owner,resident='B')),
         'form':alter(owner=replace(obs.owner,form='Q')),
         'same_route':alter(route=replace(COUNT,shared='shelf-read')),
         'lost':alter(status='missing'),'uncertain':alter(error_abs=None),
         'revision':replace(roller,revision=roller.revision-1),
         'wrong_item':replace(roller,book='red2'),'overscale':alter(values=(17,))}
    kw=dict(clock=now,can_read=True,can_view=True,distinct=True)
    def check(k,arg,**override):
        z=screen(c,rumours(c.start_mm),hand,eye,arg,**{**kw,**override})
        assert z.proposal is None and z.bounds is None and not z.confirmed,k
        return z.reason
    reasons={k:check(k,m) for k,m in bad.items()}
    for k in ('can_read','can_view','distinct'):
        reasons[k]=check(k,roller,**{k:False})
    return reasons


def run(pri,model,out):
    rows,matched,by_id,by_t=fork(pri)
    budgets={}
    results={}
    rejected=[]
    def attempt(x,name,drift=0,extra=0,distinct=True):
        ctx=prepare(x)
        # Isolated, finite account per test arm. One capture per attempted
        # stroke, including those later found to have missing hand feedback.
        if name not in budgets:
            budgets[name]=joined.Balance(model,out/name)
        paid=budgets[name](ctx.run,ctx.window,ctx.version,'counter/'+name)
        assert paid
        roller=capture(x['world'],ctx,extra)
        state,eye=inspect(x)
        m=offset(from_hand(ctx,x['measurement']),drift)
        v=offset(from_sight(ctx,eye),drift)
        z=screen(ctx,rumours(ctx.start_mm),m,v,roller,clock=(ctx.window+2)*DT,
                 can_view=True,can_read=True,distinct=distinct)
        assert not z.confirmed
        if name=='clean' and z.proposal is not None:
            rejected.append(check_rejections(ctx,m,v,roller))
        # The diagnosis has been made. Only the examiner now scores results.
        position=x['world']['books'][ctx.book]['position_mm']
        target=ctx.start_mm+ctx.goal_mm
        reached=abs(target-position)<=4
        action=after(x,state,z.proposal) if z.proposal is not None else None
        final=action['position_mm'] if action else position
        event=dict(at=ctx.window,diagnosis=asdict(z),counter=roller.sample.values[0],
                   blind=digest([asdict(m) if m else None,asdict(v)]),requested=z.proposal,
                   executed=bool(action and action['executed']),position=position,final=final,
                   target=target,error=abs(target-final),original_error=abs(target-position),
                   newly_wrong=bool(reached and abs(target-final)>4),
                   allowed_bad_read=bool(drift and z.proposal is not None),
                   actionable_or_within_with_bias=bool(drift and z.reason in ('within_interval','candidate')),
                   observation_key=digest([asdict(ctx),asdict(m) if m else None,
                                           asdict(v),asdict(roller),distinct]),
                   action=action)
        results.setdefault(name,[]).append(event)
        return event
    gain_check=[]
    for x in rows:
        t=x['window']
        normal=attempt(x,'clean')
        previous=by_id[x['event']]['control']['checked']
        if normal['error']!=previous['error_mm']:
            gain_check.append(t)
        if not x['measurement']:
            assert normal['diagnosis']['reason']=='no_feedback'
            continue
        pair,=by_t[t]['pairs']
        d=pair['delta']
        a=attempt(matched[t],'changed_motion')
        b=attempt(x,'shared_offset',d)
        assert a['blind']==b['blind']
        assert a['position']==b['position']+d
        assert a['position']==pair['slip']['post'] and b['position']==pair['drift']['post']
        assert abs(d)==6
        c=attempt(x,'all_offset',d,d)
        assert c['observation_key']==a['observation_key'] and c['diagnosis']==a['diagnosis']
        assert c['position']==b['position'] and c['counter']==a['counter']
        # Withhold independence for *every* trial, including genuine physical changes.
        for q in (attempt(x,'origin_unknown',d,d,None),
                  attempt(matched[t],'origin_unknown_motion',distinct=None)):
            assert q['diagnosis']['reason']=='scope_or_common_origin' and q['action'] is None
        attempt(x,'counter_offset',0,d)
        attempt(x,'small_positive',1)
        attempt(x,'small_negative',-1)
    summary={}
    for name,events in results.items():
        balance=budgets[name].finish()
        assert balance['paid']==len(events)==len(set(balance['events']))
        assert balance['credits']==500-len(events) and not balance['held']
        summary[name]=dict(n=len(events),reasons=Counter(e['diagnosis']['reason'] for e in events),
            offers=sum(e['requested'] is not None for e in events),moves=sum(e['executed'] for e in events),
            inside=sum(e['error']<=4 for e in events),absolute_error_mm=sum(e['error'] for e in events),
            newly_outside=sum(e['newly_wrong'] for e in events),paid=balance['paid'],
            wrong_read_permitted=sum(e['allowed_bad_read'] for e in events),
            original_inside=sum(e['original_error']<=4 for e in events),
            original_absolute_error_mm=sum(e['original_error'] for e in events),
            actionable_or_within_with_bias=sum(e['actionable_or_within_with_bias'] for e in events))
        results[name]=dict(events=events,balance=balance)
    assert rejected and all(d==rejected[0] for d in rejected)
    examples=[]
    for e in results['clean']['events']:
        if e['at'] in (3698,5797):
            old=by_t[e['at']]['clean']
            examples.append(dict(at=e['at'],guest_required_error_mm=old['absolute_mm'],
                                 candidate_error_mm=e['error'],moved=e['executed']))
    def score(cases):
        return dict(n=len(cases),inside=sum(c['absolute_mm']<=4 for c in cases),
                    absolute_error_mm=sum(c['absolute_mm'] for c in cases),
                    moves=sum(c['executed'] for c in cases))
    reference={'clean':score([x['clean'] for x in by_t.values()]),
               'changed_motion':score([p['slip'] for x in by_t.values() for p in x['pairs']]),
               'shared_offset':score([p['drift'] for x in by_t.values() for p in x['pairs']])}
    return dict(branches=results,denials=rejected),dict(arms=summary,matched_pairs=79,examples=examples,
                   guest_reference=reference,indistinguishable_triplets=79,
                   normal_change_from_source01=gain_check,denial_cases=len(rejected),
                   denial_types=rejected[0],unit=controls())


if __name__=='__main__':
    print(json.dumps(controls(),sort_keys=True))
