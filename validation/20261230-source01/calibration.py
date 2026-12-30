# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Known marks reveal a global shift, not a local error. Simulated treatment only."""
from dataclasses import replace
from collections import Counter
from source_check import Observation,RULER,MARKS,DT,from_hand,from_sight,assess,referenced
from source_branch import prepare,inspect,rumours,after

CASES=('clean','offset','slope','local','absent','expired','revoked','marks_shifted')


def fixture(ctx,hand,sight,case):
    # Fault settings live only in the instrument harness. There is no world position key
    # or hidden mode argument in referenced(). A spatial slope has zero offset at 50 mm.
    at=(ctx.window+2)*DT
    def transform(value):
        if case=='slope':
            return value+round((value-RULER[0])/40)
        return value+6 if case=='offset' else value
    post=sight.sample.values[0]
    y=transform(post)+(6 if case=='local' else 0)
    v=replace(sight,sample=replace(sight.sample,values=(y,)))
    m=hand
    if hand is not None:
        # A correlated offset corrupts the returned travel by the same amount.
        m=replace(hand,sample=replace(hand.sample,values=(hand.sample.values[0]+y-post,)))
    if case in ('absent','revoked'):
        return m,v,None
    marks=tuple(transform(x)+(2 if case=='marks_shifted' else 0) for x in RULER)
    t=at-int(case=='expired')
    pair=Observation(ctx.subject(),MARKS,1,t,t,marks,arrival_kind='simulated',error_abs=(0.5,0.5))
    return m,v,pair


def compare(x,record):
    ctx=prepare(x)
    s,raw=inspect(x)
    m=from_hand(ctx,x['measurement'])
    v=from_sight(ctx,raw)
    heard=rumours(ctx.start_mm)
    at=(ctx.window+2)*DT
    truth=record['scoring_only']['book_after_first_mm']
    stats={}
    for case in CASES:
        hand,eye,marks=fixture(ctx,m,v,case)
        a=assess(ctx,heard,hand,eye,view_granted=True,clock=at)
        b=referenced(ctx,heard,hand,eye,marks,view_granted=True,clock=at,reference_access=case!='revoked')
        def score(z):
            return ('unknown' if z['position_mm'] is None else
                    'right' if z['position_mm']==truth else 'wrong')
        stats[case]=dict(raw=score(a),with_marks=score(b),raw_offer=a['offer_mm'],
                         proposal=b['offer_mm'],reason=b['reason'])
        if case=='clean':
            assert b['offer_mm']==record['decision']['offer_mm'] and score(b)==score(a)
        if case in ('absent','revoked','expired','marks_shifted','offset','slope'):
            assert b['control']=='defer' and b['offer_mm'] is None
        if case=='offset':
            # One frozen prefix; same 04 consent and access for both continuations.
            for label,choice in [('unchecked',a),('guarded',b)]:
                branch=after(x,s,choice['offer_mm'])
                stats[case][label]=dict(executed=branch['executed'],
                     error_mm=abs(branch['position_mm']-record['scoring_only']['target_mm']))
            assert not stats[case]['guarded']['executed']
    return stats


def results(rows):
    table={}
    for case in CASES:
        d=Counter()
        for r in rows:
            z=r['calibration'][case]
            for k in ('raw','with_marks'):
                d[k+'_'+z[k]]+=1
            if case=='offset':
                for arm in ('unchecked','guarded'):
                    d[arm+'_moves']+=z[arm]['executed']
                    d[arm+'_inside']+=z[arm]['error_mm']<=4
                    d[arm+'_absolute_mm']+=z[arm]['error_mm']
        table[case]=d
    assert table['offset']['raw_wrong']==79 and table['offset']['with_marks_unknown']==82
    assert table['clean']['with_marks_right']==79 and table['local']['with_marks_wrong']==79
    return table


SHIFTS=(0,6,-6,1,-1,12,-12)


def compare_prior(x,record):
    from source_check import expectation
    ctx=prepare(x)
    past=x['history']
    s,sight=inspect(x)
    v=from_sight(ctx,sight)
    m=from_hand(ctx,x['measurement'])
    messages=rumours(ctx.start_mm)
    at=(ctx.window+2)*DT
    ans={}
    for bias in SHIFTS:
        def offset(p):
            if p is None:
                return None
            return replace(p,sample=replace(p.sample,values=(p.sample.values[0]+bias,)))
        # At the report boundary, after the original history is sealed. The bias is
        # absent from the immutable motor plan and the pre-movement practice samples.
        a=assess(ctx,messages,offset(m),offset(v),view_granted=True,clock=at)
        pred=expectation(ctx,a,past)
        pred['raw_offer']=a['offer_mm']
        if bias in (0,6,-6):
            # Identical proposals from the same checkpoint reuse the measured arm.
            for k,d in [('free',a),('strict',pred)]:
                offer=d['offer_mm']
                c=record['control']
                arm=(c['hold'] if offer is None else c['checked'] if
                     offer==record['decision']['offer_mm'] else after(x,s,offer))
                pred[k]=dict(moved=arm['executed'],
                            error_mm=abs(arm['position_mm']-record['scoring_only']['target_mm']))
        ans[str(bias)]=pred
    return ans


def past_results(rows):
    ans={}
    for bias in SHIFTS:
        key=str(bias)
        d=Counter()
        for r in rows:
            z=r['estimate'][key]
            d[z['state']]+=1
            if 'strict' in z:
                for k in ('free','strict'):
                    d[k+'_moves']+=z[k]['moved']
                    d[k+'_absolute_mm']+=z[k]['error_mm']
                    d[k+'_inside']+=z[k]['error_mm']<=4
        assert d['unresolved']==3
        ans[key]=d
    return ans
