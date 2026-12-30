# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Coarse synthetic shelf contact under a declared fault boundary."""
from dataclasses import replace
from collections import Counter
from source_check import STRIP,Observation,Packet,section_check,DT,from_hand,from_sight
from source_branch import prepare,inspect,rumours,after


def contact(ctx,scene,pitch,drift,authorized):
    # The apparatus reads only the object's shelf coordinate, never the requested target.
    # Its discrete index is exact for the synthetic point model. No fine position payload.
    if not authorized:
        return None
    obj=scene['books'][ctx.book]
    t=scene['steps']*DT
    route=replace(STRIP,name='segment-'+str(pitch))
    code=(obj['position_mm']+drift)//pitch
    return Packet(obj['object_id'],obj['revision'],Observation(ctx.subject(),route,1,t,t,
                  (code,),arrival_kind='simulated',error_abs=(0,)))


def strip_trials(x,row):
    c=prepare(x)
    scene,sight=inspect(x)
    m=from_hand(c,x['measurement'])
    v=from_sight(c,sight)
    posts=rumours(c.start_mm)
    def test(p,shift,packet,allowed=True):
        def offset(q):
            return None if q is None else replace(q,sample=replace(q.sample,values=(q.sample.values[0]+shift,)))
        return section_check(c,posts,offset(m),offset(v),packet,clock=(c.window+2)*DT,
                             view_granted=True,strip_access=allowed,pitch=p)
    ans={}
    for pitch in (5,10):
        q=contact(c,scene,pitch,0,True)
        for bad in (None,replace(q,book='red2'),replace(q,revision=q.revision-1),
                    replace(q,sample=replace(q.sample,owner=replace(q.sample.owner,resident='B'))),
                    replace(q,sample=replace(q.sample,sample=q.sample.sample-1)),
                    replace(q,sample=replace(q.sample,route=replace(q.sample.route,shared='shelf-read')))):
            assert test(pitch,0,bad)['control']=='defer'
        assert contact(c,scene,pitch,0,False) is None and test(pitch,0,q,False)['control']=='defer'
        assert test(15-pitch,0,q)['control']=='defer'
        for shift in (0,1,-1,4,-4,5,-5,6,-6,12,-12):
            z=test(pitch,shift,q)
            if not shift:
                assert z['offer_mm']==row['decision']['offer_mm']
            elif abs(shift)>=pitch:
                assert z['control']=='defer'
            ans[f'{pitch}/{shift}']=score(x,row,scene,z,shift in (0,6,-6))
    for label,drift,shift in [('shared_fault',6,6),('strip_only',6,0)]:
        ans[label]=score(x,row,scene,test(5,shift,contact(c,scene,5,drift,True)),True)
    return ans


def score(x,row,scene,z,run):
    key=row['scoring_only']
    state=('unknown' if z['position_mm'] is None else
           'right' if z['position_mm']==key['book_after_first_mm'] else 'wrong')
    out=dict(state=state,reason=z['reason'],offer_mm=z['offer_mm'])
    if run:
        # A fork depends on the proposed distance and the original state. Identical
        # forks may reuse their measured results, regardless of how they were proposed.
        offer=z['offer_mm']
        matches=row['control']
        arm=(matches['hold'] if offer is None else matches['checked'] if
             offer==row['decision']['offer_mm'] else after(x,scene,offer))
        out.update(moved=arm['executed'],error_mm=abs(arm['position_mm']-key['target_mm']))
    return out


def summary(rows):
    answer={}
    for k in rows[0]['strip']:
        d=Counter()
        for row in rows:
            r=row['strip'][k]
            d[r['state']]+=1
            if 'moved' in r:
                d['moves']+=r['moved']
                d['inside']+=r['error_mm']<=4
                d['absolute_mm']+=r['error_mm']
        answer[k]=d
    assert answer['shared_fault']['wrong']==79 and answer['strip_only']['unknown']==82
    assert answer['5/0']['right']==79 and answer['5/6']['unknown']==82
    return answer
