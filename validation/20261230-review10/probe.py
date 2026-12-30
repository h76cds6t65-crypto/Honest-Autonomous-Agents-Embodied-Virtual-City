# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Audit existing daily fixtures on isolated copies only. No controller or deployment."""
from collections import Counter
from pathlib import Path
import json
import sys

if not __debug__:
    raise RuntimeError('assertions required')
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'20261230-daily03'))
from trials import (BOOK, BRANCH, CAT, LOOK, Study, advance, choose, cue, days, digest,
                    episode, exercise, frame, practice, strength)


def check_again(s,run):
    assert s['steps']==33 and s['notebooks']['A']['cue']['claim']['source']=='red2'
    def look(raw):
        after,o=episode(s,raw,run)
        return [o['people']['A']['reason'],len(after['seen']['A'])-len(s['seen']['A']),
                o['study'].get('A',{}).get('kind')]
    report=dict(direct_occluded=look(frame(33,tasks={'A':dict(LOOK,visible=False)})),
                direct_visible=look(frame(33,tasks={'A':LOOK})),
                cue_without_visibility_input=look(frame(33,choose('check'))),
                cue_without_permission=look(frame(33,choose('check'),rights=[])))
    assert report['direct_occluded'][:2]==['REJECTED',0]
    assert report['cue_without_visibility_input']==['OBSERVED',1,'reinspect']
    assert report['cue_without_permission'][1:]==[0,'blocked']
    # No occlusion input on the cue route. This cannot establish actual visibility.
    return report


def contrast(s,run):
    assert s['steps']==130
    assert strength(s['notebooks']['A'],BOOK,'lit',130)==4
    counts=Counter()
    opts=set()
    drives=set()
    for seed in range(256):
        a,out=episode(s,frame(130,cue(seed=seed,load=2)),run)
        proposal=out['study']['A']['proposal']
        counts[proposal['claim']['kind']]+=1
        opts.add(tuple(proposal['candidates']))
        b,r=episode(a,frame(131,choose('habit',distance=-20)),run)
        t=r['study']['A']
        drives.add((t['drive'],b['books'][BOOK]['position_mm']))
    assert len(counts)==3 and opts=={('check','habit')} and drives=={(-33,182)}
    # Same script-supplied goal. No signal for choosing which goal to adopt is inferred.
    calm=s
    for k in range(130,140):
        calm,o=episode(calm,frame(k),run)
        assert not o['study'] and not o['object_deltas']
    n=calm['notebooks']['A']
    assert n==s['notebooks']['A'] and strength(n,BOOK,'lit',140)==3
    a,_=episode(s,frame(130,cue()),run)
    null,z=episode(a,frame(131),run)
    refused,rr=episode(a,frame(131,choose('habit','refuse')),run)
    assert not rr['object_deltas'] and not z['object_deltas']
    assert rr['study']['A']['kind']=='refused' and not z['study']
    assert null['notebooks']['A']==refused['notebooks']['A']
    return dict(load=2,seeds=sum(counts.values()),retrieval=dict(counts),options=sorted(opts),
                matched_adoption_drive_and_position_mm=sorted(drives),no_cue_windows=10,
                strength_at_window_140=3,spontaneous_proposals=0,refusal_event_distinct=True,immediate_notebook_equal=True)


def missed_feedback(s,run):
    a,_=episode(s,frame(130,cue()),run)
    out={}
    for route in ('normal','lost','lost_then_denied','lost_then_refused'):
        status='OK' if route=='normal' else 'unavailable'
        state=a
        steps=[]
        for i in (131,134):
            if i>131:
                state,_=episode(state,frame(i-2,tasks={'A':LOOK}),run)
                state,offer=episode(state,frame(i-1,cue()),run)
                assert 'habit' in offer['study']['A']['proposal']['candidates']
            choice='refuse' if i==134 and route=='lost_then_refused' else 'adopt'
            t=frame(i,choose('habit',choice,distance=-20),feedback=status)
            if i==134 and route=='lost_then_denied':
                t['bench']['gates']['permission']=False
            state,o=episode(state,t,run)
            msg=o['study']['A']
            notes=state['notebooks']['A']
            steps.append(dict(position_mm=state['books'][BOOK]['position_mm'],valid=notes['valid'],
                              last_sample=notes['samples'][-1]['window'],
                              result=msg.get('learning',msg.get('reason',msg['kind']))))
        out[route]=steps
    assert [e['position_mm'] for e in out['lost']]==[182,162]
    assert all(e['last_sample']==42 and e['result']=='unusable' and e['valid'] for e in out['lost'])
    assert out['normal'][1]['last_sample']==134
    assert out['lost_then_denied'][1]['position_mm']==out['lost_then_refused'][1]['position_mm']==182
    return out


def stale_diagnosis(s,run):
    assert s['steps']==470
    flags={}
    states=[]
    for k in (600,1000):
        a,r=episode(s,frame(470,practice(30),gain=k),run)
        msg=r['study']['A']
        states.append(a['notebooks']['A'])
        flags[str(k)]=[msg['learning'],msg['evidence']['sensed'],a['books'][BOOK]['position_mm']]
    assert flags['600'][0]=='needs_recheck' and flags['1000'][0]=='invalidated'
    assert states[0]==states[1] and not states[0]['valid'] and not states[0]['samples']
    return dict(by_coupling=flags,immediate_notebook_equal=True,world_positions_differ=True)


def self_reports():
    """Keep the replay inputs fixed except for the two optional rating entries."""
    result={}
    worlds=set()
    for value in (None,0,100):
        raw=list(days())
        for i in (26,52):
            raw[i]=frame(i,exercise('rating',value=value) if value is not None else None)
        with Study(':memory:',BRANCH,CAT) as db:
            advance(db,raw[:133])
            n=db.state['notebooks']['A']
            a=db.rows[131][0]['output']['study']['A']['proposal']
            b=db.rows[132][0]['output']['study']['A']
            assert db.state['steps']==132 and len(n['reports'])==(0 if value is None else 2)
            worlds.add(digest([db.state['books'],db.state['seen'],n['samples'],a,b]))
            result['absent' if value is None else str(value)]=[a['candidates'],b['drive'],
                                                         db.state['books'][BOOK]['position_mm']]
    assert len(worlds)==1
    return result


def audit():
    raw=list(days())
    probes={'rating':self_reports()}
    with Study(':memory:',BRANCH,CAT) as db:
        for cut,name,fn in ((33,'visibility',check_again),(131,'recall',contrast),
                            (131,'feedback',missed_feedback),(471,'diagnosis',stale_diagnosis)):
            advance(db,raw[len(db.rows):cut])
            before=digest([db.state,db.tail])
            probes[name]=fn(db.state,db.run)
            assert before==digest([db.state,db.tail])
        advance(db,raw[len(db.rows):])
        tip=db.checkpoint()['tail']
        prior=Path(__file__).resolve().parent.parent/'20261230-daily03'/'results.json'
        assert tip==json.loads(prior.read_bytes())['tip']
        assert all(row['command']['action']=='NO_ACTION' for row,_ in db.rows)
        assert len(db.rows)==673
        activity=Counter(t['op'] for row,_ in db.rows for t in row['input'].get('scene',{}).get('tasks',{}).values())
        assert activity['sleep']==activity['wake_rest']==1
        probes.update(original_tip=tip,days=7,scripted_scene_tasks=dict(activity),
                      offline=True,changed_source=False,controller_started=False,
                      evidence='VERIFIED_OFFLINE',scope='PASS_WITH_SCOPE',full_acceptance='NOT_RUN')
    return probes


if __name__=='__main__':
    print(json.dumps(audit(),indent=2,sort_keys=True))
