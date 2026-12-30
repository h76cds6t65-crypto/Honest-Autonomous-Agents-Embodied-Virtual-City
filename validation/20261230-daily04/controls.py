# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Matched counterfactuals from daily/3 and small negative tests for daily/4."""
import sys,tempfile,json
from collections import Counter
from pathlib import Path
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from long_run import (advance,BOOK,conditions,Cycle,CAT,BRANCH,digest,Conflict,private_view,
                      commons,DAY)
from lab_inner import (initial,draw,react,revise,note,interest,neglect,propose,selection,rhythm)
import lab_commons as c
from shelf import genesis
base=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(base/'20261230-daily03'),str(base/'20261230-review10')]
import trials as prev
import probe


def rejected(fn,*args,**kwargs):
    try:
        fn(*args,**kwargs)
    except Conflict:
        return
    raise AssertionError(fn)


def bench():
    # Start all arms at the archived pre-cue snapshot, not a newly positioned book.
    with prev.Study(':memory:',prev.BRANCH,prev.CAT) as book:
        prev.advance(book,list(prev.days())[:131])
        state=book.state
        assert book.state['steps']==130
        ref=probe.missed_feedback(state,book.run)
    frozen=digest(state)
    assert state['books'][BOOK]['position_mm']==202
    arms={}
    # Seed selected for two accepted requests under normal feedback; never retune per arm.
    key=digest(['control',6])
    for route in ('normal','loss','occluded','unknown','denied','revoked','pulse'):
        s=state
        path=[]
        for j in range(130,135):
            f=conditions(gain=600,offer=-20 if j in (130,132) else None,budget=0 if j==133 else 4,
                         feedback='unavailable' if route=='loss' else 'OK',
                         permit=route!='denied',access=route!='revoked' or j not in (131,134),
                         pulse={'A':'impact'} if route=='pulse' and j==131 else {},
                         screen={'occluded':[150,230],'unknown':None}.get(route,[]))
            s,o=advance(s,f,key)
            a=o['lab'].get('A',{}).get('choice')
            if j==133:
                assert not o['lab'] and o['people']['A']['reason']=='COMPUTE_STARVED'
            path.append([a,s['books'][BOOK]['position_mm']])
        arms[route]=path
        if route=='loss':
            assert s['inner']['A']['lock']==131 and s['notebooks']['A']['samples']==state['notebooks']['A']['samples']
            locked=s
        if route in ('unknown','occluded'):
            assert s['seen']['A']==state['seen']['A'][-1:]
    assert digest(state)==frozen
    assert [arms['normal'][i][1] for i in (1,4)]==[182,162]
    assert [arms['loss'][i][1] for i in (1,4)]==[182,182]
    for k in ('occluded','unknown','revoked','denied','pulse'):
        assert {x[1] for x in arms[k]}=={202}
    for k in ('duplicate_sign','starvation','gap','normal'):
        s=locked
        s,_=advance(s,conditions(calibration=1),key)
        assert s['inner']['A']['lock']==131
        if k=='gap':
            s,_=advance(s,dict(gap_s=3600),key)
        s,o=advance(s,conditions(calibration=1 if k=='duplicate_sign' else -1,
                               budget=0 if k=='starvation' else 4),key)
        assert (s['inner']['A']['lock'] is None)==(k=='normal')
        assert not o['object_deltas'] and s['books'][BOOK]['position_mm']==182
        if k=='normal':
            assert 'move' not in o['lab']['A']['options']
    return dict(at_130=frozen,daily03_loss=[z['position_mm'] for z in ref['lost']],
                daily04=arms,reference_windows=2,calibration_controls=4,seed_index=6)


def compare():
    # No task offer or preference input in these paired controls.
    key=digest(['blank'])
    s=genesis(CAT)
    for _ in range(36):
        s,_=advance(s,conditions(),key)
    assert s['inner']['A']['work']['accepted']==0
    assert any(n['tracks'].get('self') for n in s['inner'].values())
    z=private_view(s,'A','A')
    z['notes']=999
    assert s['inner']['A']['notes']!=999
    rejected(private_view,s,'A','B')
    rejected(revise,z,36,'dream',subject='B')
    rejected(revise,z,36,'dream',active_avatar='Q')
    rejected(advance,s,dict(conditions(),choice='move'),key)
    rejected(advance,s,conditions(budget=True),key)
    assert not commons(s)['charter'] and not commons(s)['accepted']
    assert not set(commons(s)).intersection({'inner','note','notebooks','work','self_view'})
    a,o=advance(s,conditions(report={'A':'Q'}),key)
    v=a['inner']['A']['self_view']
    assert v['preferred']=='Q' and v['active_avatar']=='M'
    assert a['books']==s['books'] and a['inner']['B']['self_view']==s['inner']['B']['self_view']
    first=note(z,30,22,'hypothesis','first')
    second=note(z,31,22,'reflection','alternative',first['version'])
    rejected(note,z,32,22,'reflection','stale',first['version'])
    third=note(z,33,22,'reflection','unresolved',second['version'])
    assert third['revises']==second['version'] and first['reading']=='first'
    m=initial('A')
    for t in range(4):
        interest(m,'self',t,'solo')
    assert m['tracks']['self']['state']=='sustained'
    assert neglect(m,3+DAY*2)[0]['state']=='dormant'
    assert neglect(m,3+DAY*7)[0]['state']=='dropped'
    assert interest(m,'self',3+DAY*8,'new')['count']==1
    # Interest, confidence and reflective attention have distinguishable effects.
    vote=Counter()
    for seed in range(128):
        def pick(n,t):
            opts=propose(n,t,180,False,False,True,False)
            return selection(opts,n,'A',t,seed)
        n=initial('A')
        interest(n,'self',1,'obs')
        a=pick(n,19)
        interest(n,'self',2,'obs')
        b=pick(n,19)
        vote['track_effect']+=a!=b
        n.update(request=dict(due=22),last_read=18)
        c1=pick(n,19)
        revise(n,19,'failed practice',confidence='shaken')
        vote['confidence_effect']+=c1!=pick(n,19)
        n=initial('A')
        d=pick(n,40)
        n['wake_hint']=dict(at=40,expires=45,from_dream=36)
        vote['recall_effect']+=d!=pick(n,40)
        n.update(wake_hint=None,insight=39)
        vote['post_reflection_effect']+=d!=pick(n,40)
    assert min(vote.values())>0
    return dict(paired_per_mechanism=128,changed_choices=vote,
                no_offer_topics=sum('self' in n['tracks'] for n in s['inner'].values()),
                fixed_boundaries='PASS',stale_revision='rejected')


def dreams():
    rows=Counter()
    for seed in range(192):
        n=initial('B')
        n.update(pressure=64,recent=[dict(owner='B',at=0,kind='sky'),dict(owner='B',at=1,kind='travel')])
        rhythm(n,'B',2,'drowsy',seed)
        for t in range(3,46):
            if n['pressure']==4 and n['dream'] and n['dream']['end']>t:
                alt=deepcopy(n)
                alt['dream']=None
                assert rhythm(alt,'B',t,'asleep',seed)[0]['op']=='wake_rest'
                rows['delayed_windows']+=1
            task,r=rhythm(n,'B',t,'asleep',seed)
            if task and task['op']=='wake_rest':
                rows['wake']+=1
                rows['recall']+=int(task['recall'])
                break
        assert not n['dream'] and not n['fragment']
        assert n['self_view']['active_avatar']=='M'
    assert rows['wake']==192 and 0<rows['recall']<192 and rows['delayed_windows']>0
    return rows


def blind():
    # Public observer gets only outward response; reference is a synthetic internal inference.
    def observe(visible):
        assert set(visible)=={'reflex','fast'}
        return 'uncertain'
    rows=[]
    for pulse in ('impact','welcome','ambiguous'):
        n=initial('A')
        r=react(n,0,pulse)
        assert 'interpretation' not in r
        shown={k:r['response'][k] for k in ('reflex','fast')}
        guess=observe(shown)
        label=react(n,1,None)['interpretation']
        options=propose(n,1,200,False,False,False,False)
        react(n,2,None)
        rows.append(dict(shown=shown,observer=guess,internal=label['reading'],
                         explore='explore' in options,residual=n['fast']))
    assert len({digest(x['shown']) for x in rows})==1
    assert len({x['internal'] for x in rows})==3
    assert rows[0]['residual']<rows[1]['residual'] and not rows[0]['explore'] and rows[1]['explore']
    # Independent cue is an optional public observation. Fit only a toy majority table.
    # Hold out other stimulus histories. The hidden interpretation is used for scoring.
    def observations(n):
        data=[]
        for i in range(n):
            m=initial('B' if i%2 else 'A')
            for j in range(i%8):
                react(m,j*5,'welcome')
                react(m,j*5+1,None)
            for stimulus,cue in [('impact','bump'),('welcome','greeting'),('ambiguous','unclear')]:
                x=deepcopy(m)
                v=react(x,50,stimulus)['response']
                truth=react(x,51,None)['interpretation']['reading']
                data.append((v['reflex'],cue,truth,i))
        return data
    table={}
    observations_all=observations(24)
    for sign,cue,truth,i in observations_all:
        if i<4:
            for name in ((sign,None),(sign,cue)):
                table.setdefault(name,set()).add(truth)
    def predict(sign,cue):
        pool=table.get((sign,cue),set())
        return next(iter(pool)) if len(pool)==1 else 'uncertain'
    tests=Counter()
    for sign,cue,truth,i in observations_all:
        if i<4:
            continue
        for channel,x in [('outward',None),('given_context',cue),('false_context',
                          {'bump':'greeting','greeting':'bump','unclear':'unclear'}[cue])]:
            label=predict(sign,x)
            tests[channel+('_unknown' if label=='uncertain' else '_right' if label==truth else '_wrong')]+=1
    assert tests['outward_unknown']==60 and tests['given_context_right']==40
    assert tests['false_context_wrong']==40
    return dict(comparison=rows,context_test=tests,held_out=60,
                synthetic_only=True,emotion_recognition='NOT_RUN')


def cooperative():
    p=c.empty()
    c.settle(p,1,['A','B'],{},12,[])
    proposal=p['proposal']
    rejected(c.ratify,p,'A',1,proposal)
    c.settle(p,2,['A','B'],{'A':'join','B':'join'},12,[])
    rejected(c.ratify,p,'A',3,proposal)
    sample=dict(source='room',at=3,light=12)
    rejected(c.commit,p,'D',3,0,sample)
    marks={'A':'compose','B':'compose'}
    fork=deepcopy(p)
    a=c.settle(p,3,['A','B'],marks,12,[])
    b=c.settle(fork,3,['B','A'],dict(reversed(list(marks.items()))),12,[])
    assert a==b and p==fork and p['remaining']==c.INK and a['A']['kind']=='conflict'
    c.settle(p,4,['A','B'],{'B':'compose'},12,[])
    rejected(c.commit,p,'A',5,0,dict(sample,at=5))
    old=deepcopy(p['tiles'])
    c.settle(p,5,['A','B'],marks,12,['B'])
    assert p['tiles']==old and old[0]['author']=='B' and p['charter'] is None
    rejected(c.ratify,p,'B',6,proposal)
    rejected(c.commit,p,'A',6,1,dict(sample,at=6))
    assert p['remaining']==c.INK-1
    return dict(after_exit=len(old),kept_author=old[0]['author'],conflict_cost=0,post_exit_write=False)


def replication():
    # All seeds, same 12-window offer, no post-selection. Reuse the original 202 mm state.
    with prev.Study(':memory:',prev.BRANCH,prev.CAT) as db:
        prev.advance(db,list(prev.days())[:131])
        state=db.state
    totals=Counter()
    for i in range(32):
        key=digest(['holdout',i])
        for route in ('loss','intact'):
            s=state
            count=0
            for j in range(12):
                s,out=advance(s,conditions(offer=-20 if j in (0,4,8) else None,gain=600,
                                  feedback='unavailable' if route=='loss' else 'OK'),key)
                count+=bool(out['object_deltas'])
            totals[route+'_moves_'+str(count)]+=1
            if route=='loss':
                assert count<=1
    assert totals['intact_moves_2']+totals['intact_moves_3']>0
    return dict(seeds=32,distribution=totals)


def restore():
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'trial'
        with Cycle(path,BRANCH,CAT) as db:
            db.submit(db.run,0,conditions())
            first=db.checkpoint()
            assert not db.submit(db.run,0,conditions())[1]
            rejected(db.submit,db.run,0,conditions(budget=1))
            db.submit(db.run,1,conditions(pulse={'C':'impact'}))
            second=db.checkpoint()
        rejected(Cycle.restore,path,BRANCH,CAT,first)
        with Cycle.restore(path,BRANCH,CAT,second) as db:
            assert db.checkpoint()==second
    return dict(duplicate='ignored',conflicting_retry='rejected',wrong_anchor='rejected')


if __name__=='__main__':
    print(json.dumps(dict(book=bench(),choices=compare(),sleep=dreams(),body=blind(),
                          collaboration=cooperative(),persistence=restore(),replication=replication()),sort_keys=True,indent=2))
