# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Paired finite replay. Unknown-origin, isolated and transient faults remain controls."""
import sys, json, lzma
from pathlib import Path
from dataclasses import replace, asdict
from collections import Counter

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'20270101-sense02'))
import probe as old
import index_lab as strip
from reference_gate import decide, Echo, scope, DT
from travel_check import Check
from source_check import Context
from ledger import digest

if not __debug__:
    raise RuntimeError('checks required')


def echo(ctx,offsets):
    # Zero-displacement input to the same reader, alongside the motion and sight samples.
    return tuple(Echo(scope(ctx),(t+1)*DT,(t+1)*DT,1 if t%2 else -1,b)
                 for t,b in enumerate(offsets,ctx.window))


def controls():
    ctx=Context('demo','A','red',1,20,230,18)
    req=Check('candidate',6)
    pair=echo(ctx,(0,0))
    kw=dict(now=22*DT,granted=True,funded=True,calibrated_path=True)
    assert decide(ctx,req,pair,**kw)==(6,'offer_only')
    bad=[(),pair[:1],pair[::-1],pair[:1]*2,echo(ctx,(6,0)),echo(ctx,(0,-6))]
    for key,v in dict(arrived=22*DT+1,available=False,unit='cm',reading=True,
                      scope='other',sign=1,at=1).items():
        bad.append((replace(pair[0],**{key:v}),pair[1]))
    for p in bad:
        assert decide(ctx,req,p,**kw)[0] is None
    for name in kw:
        assert decide(ctx,req,pair,**{**kw,name:None})[0] is None
    assert decide(ctx,Check('disagree'),pair,**kw)[0] is None
    label=strip.Mark(ctx.run,ctx.viewer,ctx.book,ctx.version,22*DT,strip.stripe(220))
    options=dict(clock=22*DT,independent=True,paid=True,granted=True)
    def check(lab,**args):
        return strip.guard(ctx,220,lab,(6,'offer_only'),**dict(options,**args))
    assert check(label)[0]==6
    for k in options:assert check(label,**{k:None})[0] is None
    wrong=dict(source='optical',run='other',at=21*DT,revision=True,seat='B',book='blue',band=True)
    for k,v in wrong.items():assert check(replace(label,**{k:v}))[0] is None
    assert check(None)[0] is None
    assert strip.guard(ctx,220,label,(None,'abstain'),**options)[0] is None
    return len(bad)+len(kw)+1+len(options)+len(wrong)+1


def run(pri,model,out):
    rows,changed,_,pairs=old.fork(pri)
    archive=json.loads(lzma.decompress((pri/'research/sense_02/branches.json.xz').read_bytes()))['branches']
    before={n:{e['at']:e for e in a['events']} for n,a in archive.items()}
    budgets={}
    record={}
    def attempt(x,name,previous,bias=0,roller=0,offsets=(0,0),independent=True,qualified=True,blind=False,mark=None,trust=True):
        ctx=old.prepare(x)
        t=ctx.window
        if name not in budgets:
            budgets[name]=old.joined.Balance(model,out/name)
        # The comparison arms consume identical reference slots, even if ignored.
        funded=all(budgets[name](ctx.run,t+shift,ctx.version,'reference/'+name+'/'+ch)
                   for ch,shift in [('roll',0),('zero1',0),('zero2',1)])
        assert funded
        meter=old.capture(x['world'],ctx,roller)
        state,look=old.inspect(x)
        m=old.offset(old.from_hand(ctx,x['measurement']),bias)
        v=old.offset(old.from_sight(ctx,look),bias)
        key=digest([asdict(ctx),asdict(m) if m else None,asdict(v),asdict(meter),independent])
        now=(t+2)*DT
        z=old.screen(ctx,old.rumours(ctx.start_mm),m,v,meter,clock=now,
                      can_view=True,can_read=True,distinct=independent)
        samples=echo(ctx,offsets)
        proposal,why=decide(ctx,z,samples,now=now,granted=True,funded=funded,calibrated_path=qualified)
        if blind: proposal,why=z.proposal,'equal_cost_ignore'
        label=None
        if mark is not None:
            paid=budgets[name](ctx.run,t+1,ctx.version,'strip/'+name)
            assert paid
            label=strip.acquire(state,ctx.run,ctx.viewer,ctx.book,now,granted=v is not None,
                                paid=paid,offset=mark)
            if not blind:
                proposal,why=strip.guard(ctx,v.sample.values[0] if v else None,label,(proposal,why),
                                         clock=now,independent=trust,paid=paid,granted=v is not None)
        # Execute the original nine-window routine, including its own decline option.
        outcome=old.after(x,state,proposal) if proposal is not None else None
        # Only the examiner has matching keys, absolute position and the goal for scoring.
        prev=before[previous][t]
        assert prev['observation_key']==key and prev['requested']==z.proposal
        if proposal==prev['requested']:
            assert digest(outcome)==digest(prev['action'])
        start=x['world']['books'][ctx.book]['position_mm']
        final=outcome['position_mm'] if outcome else start
        target=ctx.start_mm+ctx.goal_mm
        assert start==prev['position'] and target==prev['target']
        event=dict(at=t,strip=asdict(label) if label else None,old_key=key,echoes=[asdict(s) for s in samples],reason=why,
                   old_arm=previous,proposal=proposal,executed=bool(outcome and outcome['executed']),
                   target=target,start=start,end=final,old_final=prev['final'],action=outcome)
        record.setdefault(name,[]).append(event)
        return event
    for row in rows:
        t=row['window']
        attempt(row,'clean','clean')
        attempt(row,'strip_clean','clean',mark=0)
        if t not in changed:continue
        d=pairs[t]['pairs'][0]['delta']
        a=attempt(changed[t],'physical','changed_motion')
        b=attempt(row,'persistent','all_offset',d,d,(d,d))
        c=attempt(row,'local_fault','all_offset',d,d)
        blind=attempt(row,'ignore','all_offset',d,d,(d,d),blind=True)
        assert a['old_key']==b['old_key']==c['old_key'] and a['echoes']==c['echoes']
        assert a['proposal']==c['proposal'] and b['echoes']==blind['echoes']
        assert b['reason']=='reference_drift' and b['proposal'] is None
        attempt(row,'unknown','all_offset',d,d,qualified=None)
        attempt(changed[t],'unknown_motion','changed_motion',qualified=None)
        attempt(row,'last_only','all_offset',d,d,(0,d))
        attempt(row,'hand_eye','shared_offset',d)
        attempt(row,'counter','counter_offset',0,d)
        attempt(row,'false_alarm','clean',offsets=(0,d))
        for delta,src in ((1,'small_positive'),(-1,'small_negative')):
            attempt(row,src,src,delta)
        for tag,motion in [('origin_unknown',row),('origin_unknown_motion',changed[t])]:
            err=0 if motion is not row else d
            attempt(motion,tag,tag,err,err,independent=None)
        original=attempt(row,'strip_fault','all_offset',d,d,mark=0)
        move=attempt(changed[t],'strip_motion','changed_motion',mark=0)
        control=attempt(row,'strip_ignore','all_offset',d,d,mark=0,blind=True)
        both=attempt(row,'strip_common','all_offset',d,d,mark=d)
        attempt(row,'strip_untrusted','all_offset',d,d,mark=d,trust=None)
        attempt(row,'strip_misaligned','clean',mark=1)
        assert original['old_key']==move['old_key']==both['old_key']==control['old_key']
        assert original['strip']==control['strip'] and move['strip']==both['strip']
        assert original['proposal'] is None and move['proposal']==both['proposal']
    detail,summary={},{}
    for k,events in record.items():
        b=budgets[k].finish()
        assert b['paid']==len(events)*(4 if k.startswith('strip_') else 3)==len(set(b['events']))
        assert b['credits']==500-b['paid'] and not b['held']
        def error(e,name):return abs(e[name]-e['target'])
        def inside(name):return sum(error(e,name)<=4 for e in events)
        summary[k]=dict(n=len(events),credit=b['paid'],reasons=dict(Counter(e['reason'] for e in events)),
            initial=inside('start'),prior=inside('old_final'),inside=inside('end'),
            moves=sum(e['executed'] for e in events),offers=sum(e['proposal'] is not None for e in events),
            newly_outside=sum(error(e,'start')<=4<error(e,'end') for e in events),
            absolute_error_mm=sum(error(e,'end') for e in events))
        detail[k]=dict(events=events,balance=b)
    assert summary['persistent']['newly_outside']==0
    assert summary['ignore']['newly_outside']==summary['local_fault']['newly_outside']==53
    assert summary['physical']['inside']==56 and summary['clean']['inside']==79
    assert summary['strip_ignore']['newly_outside']==summary['strip_common']['newly_outside']==53
    assert summary['strip_fault']['newly_outside']==summary['strip_untrusted']['newly_outside']==0
    assert summary['strip_motion']['inside']==56 and summary['strip_clean']['inside']==79
    # Independent component sweep. Counts across 15 integer phases, not movement trials.
    same={d:sum(strip.stripe(p)==strip.stripe(p+d) for p in range(15)) for d in range(1,17)}
    assert same[6]==0 and same[15]==15
    return detail,dict(arms=summary,negative=controls(),paired=79,same_symbol_out_of_15=same,
                       observations_equal_if_reference_bypassed=79,
                       count=sum(v['n'] for v in summary.values()))
