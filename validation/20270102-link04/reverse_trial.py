# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Examiner separates simulated sensor readings from blind decision and eventual score."""
from dataclasses import asdict,replace
from collections import Counter
from random import Random
import windows
import reference
from opposed_lab import request,review,Sample
from ledger import digest
from room import DT


def controls():
    ctx=reference.Context('demo','A','book',1,30,245,30)
    now=32*DT
    k=request(ctx,14,now,granted=True)
    a=Sample(k,now,now,1,16)
    b=Sample(k,now,now,-1,-16)
    def use(p,paid=True,granted=True):return review(ctx,14,now,p,paid=paid,granted=granted)[0]
    assert use((a,b))==14 and use((a,b),False) is None and use((a,b),granted=False) is None
    for p in ((a,),(b,a),(a,a),(a,replace(b,mm=-22)),(replace(a,mm=22),replace(b,mm=-22))):
        assert use(p) is None
    for f,v in [('at',0),('arrival',now+1),('channel','eye'),('unit','m'),('key','foreign'),
                ('uncertainty_mm',2),('mm',True),('polarity',True)]:
        assert use((replace(a,**{f:v}),b)) is None
    assert not request(ctx,None,now,granted=True)


def scan(x,key,now,noise1,noise2):
    # A mechanical sign reversal is an assumption. These are not independent votes.
    obj=x['world']['books'][x['start']['object_id']]
    stroke=obj['position_mm']-x['start']['position_mm']
    return (Sample(key,now,now,1,stroke+noise1),Sample(key,now,now,-1,-stroke+noise2))


def test(pri,model,out,base,obs):
    controls()
    old=reference.old
    rows,changed,_,_=old.fork(pri)
    fixed={x['window']:x for x in rows}
    left,right=[base[k]['events'] for k in ('strip_common','strip_motion')]
    assert len(left)==len(right)==len(changed)==79
    rng=Random(17004)
    arms={}
    original=[]
    tasks=[]
    for a,b in zip(left,right,strict=True):
        assert all(a[k]==b[k] for k in ('at','strip','echoes','old_key','proposal'))
        t=a['at']
        dx=b['start']-a['start']
        assert abs(dx)==6
        if abs(a['end']-a['target'])>4>=abs(a['start']-a['target']) and abs(b['start']-b['target'])>4>=abs(b['end']-b['target']):
            original.append(t)
        n,m=rng.randint(-1,1),rng.randint(-1,1)
        c=rng.choice([-11,-8,-5,-3,3,5,8,11])
        for name,op,noise in [('movement',True,(0,0)),('bias',False,(dx,dx)),
                  ('drift',False,(c,c+rng.choice([-2,0,2]))),('movement_noise',True,(n,m)),
                  ('movement_shift',True,(c,c)),('opposed_error',False,(dx,-dx)),
                  ('bypass',False,(dx,dx)),('drop',True,(0,0))]:
            tasks.append((name,changed[t] if op else fixed[t],b if op else a,noise))
    assert sorted(original)==sorted(obs['windows_with_opposite_outcomes']) and len(original)==47
    rng.shuffle(tasks)
    wallets={}
    for name,x,e,(da,db) in tasks:
        ctx=old.prepare(x)
        now=(ctx.window+2)*DT
        if name not in wallets:wallets[name]=windows.joined.Balance(model,out/name)
        wallet=wallets[name]
        def pay(label,offset):
            return wallet(ctx.run,ctx.window+offset,ctx.version,'bench04/'+label)
        assert all(pay(what,n) for what,n in (('roll',0),('zero1',0),('zero2',1),('strip',1)))
        suggestion=e['proposal']
        k=request(ctx,suggestion,now,granted=True)
        pair=()
        if k:
            assert pay('forward',1) and pay('reverse',1)
            pair=scan(x,k,now,da,db)
            if name=='drop':pair=pair[:1]
        # No ground truth, experiment label, arm-specific budget ID, or future outcome.
        proposal,why=review(ctx,suggestion,now,pair,granted=True,paid=bool(k))
        if name=='bypass':proposal,why=suggestion,'equal cost ignore'
        state,_=old.inspect(x)
        outcome=old.after(x,state,proposal) if proposal is not None else None
        begin=state['books'][ctx.book]['position_mm']
        assert begin==e['start'] and ctx.start_mm+ctx.goal_mm==e['target']
        if proposal==suggestion:assert digest(outcome)==digest(e['action'])
        end=outcome['position_mm'] if outcome else begin
        inside=lambda mm:abs(mm-e['target'])<=4
        arms.setdefault(name,[]).append(dict(t=e['at'],pair=[asdict(v) for v in pair],reason=why,
            offer=proposal,corrected=not inside(begin) and inside(end),harmed=inside(begin) and not inside(end),
            missed=not inside(begin) and not inside(end),acted=bool(outcome and outcome['executed']),
            before=begin,after=end,receipt=digest(outcome),target=e['target']))
    scores={}
    for k,events in arms.items():
        events.sort(key=lambda x:x['t'])
        budget=wallets[k].finish()
        summary={f:sum(x[f] for x in events) for f in ('corrected','harmed','missed','acted')}
        assert budget['paid']==4*79+2*sum(bool(x['pair']) for x in events)
        scores[k]=dict(summary,paid=budget['paid'],credits=budget['credits'],reasons=Counter(x['reason'] for x in events))
    assert all(x['paid']==scores['bypass']['paid'] for x in scores.values())
    assert scores['bypass']['harmed']==scores['opposed_error']['harmed']==53
    assert scores['bias']['harmed']==scores['drift']['harmed']==0
    assert scores['movement']['corrected']==scores['movement_noise']['corrected']>=47
    assert scores['drop']['acted']==scores['movement_shift']['acted']==0
    assert all(u['pair']==v['pair'] and u['offer']==v['offer'] for u,v in zip(arms['movement'],arms['opposed_error']))
    return arms,scores

