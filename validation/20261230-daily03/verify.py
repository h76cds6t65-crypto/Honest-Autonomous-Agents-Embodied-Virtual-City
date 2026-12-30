# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Deterministic R-136 offline controls, no agent, services, or deployment."""
from pathlib import Path
import sys,json,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trials import (Study, BRANCH, CAT, BOOK, OTHER, PEERS, TEST, VIEWS, LOOK,
                    days, frame, exercise, choose, cue, practice, advance, reports,
                    recall_grid, measurements, episode, digest, accuracy, Conflict)
from retention import update, strength, recall
from copy import deepcopy
from collections import Counter
from itertools import permutations

if not __debug__:
    raise ValueError('assertions required')


def surface_sweep(state,run):
    # All 501 integer coupling parameters in the stated bounded lab domain.
    # Same starting state and held-out targets. No refitting between alternatives.
    assert state['steps']==470
    rows=[]
    frozen=digest(state)
    for k in range(500,1001):
        def f(i,t=None,tasks=None):
            return frame(i,t,tasks=tasks,gain=k)
        s,o=episode(state,f(470,practice(30)),run)
        v=o['study']['A']
        reason=v['learning']
        assert reason in ('invalidated','needs_recheck') and not s['notebooks']['A']['valid']
        if k==600:
            assert reason=='needs_recheck'
        sensed=v['evidence']['sensed']
        assert sensed==round(k*34/1000)
        # Identical rounded observations cannot identify the hidden parameter.
        if k==1000:
            assert reason=='invalidated'
        for i,d in [(471,20),(473,-30),(475,25)]:
            s,_=episode(s,f(i,tasks={'A':LOOK}),run)
            s,_=episode(s,f(i+1,practice(d,'instructed')),run)
        n=s['notebooks']['A']
        assert n['valid'] and len(n['samples'])==3
        err=accuracy(n['samples'],477,k)
        rows.append([k,sensed,reason,accuracy([],477,k)['mae_mm'],err['mae_mm'],err['worst_mm']])
    assert frozen==digest(state)
    pending=[k for k,_,reason,*_ in rows if reason=='needs_recheck']
    assert 600 in pending and len(pending)>1
    outcomes=Counter('worse' if a<b else 'better' if a>b else 'tie' for _,_,_,a,b,_ in rows)
    return dict(total=len(rows),recheck=len(pending),recheck_range=[min(pending),max(pending)],
                incompatible=len(rows)-len(pending),recheck_with_change=len(pending)-1,
                worst_after_mm=max(x[-1] for x in rows),versus_blank=dict(outcomes)),rows


def compare_habits(state,run):
    def branch(assent):
        s=state
        for f in list(days())[35:43]:
            t=f['exercise'].get('A')
            if t:
                t['assent']=assent
            s,_=episode(s,f,run)
        return s['notebooks']['A']
    a,b=branch('free'),branch('instructed')
    assert a['samples']==b['samples']
    assert [strength(n,BOOK,'lit',43) for n in (a,b)]==[4,0]
    assert strength(a,BOOK,'dim',43)==strength(a,OTHER,'lit',43)==0
    n=deepcopy(a)
    for origin in ('REFLEX','OWNER_TAKEOVER','EXTERNAL'):
        assert update(n,BOOK,'lit',43,a['samples'][0],origin,'free')=='unusable'
    assert n==a
    return dict(same_training=True,free=4,instructed=0,other_object=0,other_context=0)


def controls(s,run):
    assert s['steps']==130
    clone,trial=episode(s,frame(130,cue()),run)
    assert 'habit' in trial['study']['A']['proposal']['candidates']
    response={}
    for kind in ('adopt','refuse','gates','no_status','no_slot','revoked','no_feedback'):
        f=frame(131,choose('habit',distance=-20))
        if kind=='refuse':
            f['exercise']['A']=choose('habit','refuse')
        if kind=='gates':
            f['bench']['gates']['permission']=False
        if kind=='no_status':
            del f['bench']['status']
        if kind=='no_slot':
            f['scene']['budget']=0
        if kind=='revoked':
            f['scene']['rights']=[]
        if kind=='no_feedback':
            f['bench']['feedback']='unavailable'
        end,out=episode(clone,f,run)
        r=out['study']['A']
        moved=bool(out['object_deltas'])
        assert moved==(kind in ('adopt','no_feedback'))
        learned=end['notebooks']['A']['samples']!=clone['notebooks']['A']['samples']
        assert learned==(kind=='adopt')
        assert end['notebooks']['B']==clone['notebooks']['B']
        assert r['kind']=='practice_result' if moved else r['kind'] in ('refused','blocked')
        response[kind]=dict(moved=moved,learned=learned,reason=r.get('reason',r.get('learning',r['kind'])))
    return response


def paired_restart(tmp):
    """Hold distances, outcomes, actor and day-two requests fixed across eligible settings."""
    branches={}
    first=None
    for mode in ('free','instructed','decline'):
        raw=list(days())[:133]  # day two, through window 131 (includes the offline gap)
        if mode=='instructed':
            for i in (36,38,40,42):
                raw[i]['exercise']['A']['assent']='instructed'
        if mode=='decline':
            raw[-1]['exercise']['A']=choose('habit','refuse')
        path=tmp/mode
        with Study(path,BRANCH,CAT) as db:
            advance(db,raw[:96])
            pin=db.checkpoint()
        with Study.restore(path,BRANCH,CAT,pin) as db:
            advance(db,raw[96:-1])
            s=db.state
            n=s['notebooks']['A']
            # No motor, observation, skills, settings or body difference before adoption.
            observed=digest([s['books'],s['seen'],s['bodies'],n['samples'],n['cue']['claim'],s['tips']])
            if first is None:
                first=observed
            assert observed==first
            opts=n['cue']['candidates']
            assert ('habit' in opts)==(mode!='instructed')
            assert s['books'][BOOK]['position_mm']==202
            advance(db,raw[-1:])
            r=reports(db.rows)[131]
            end=db.state['books'][BOOK]
            assert (end['position_mm'],end['revision'])==((182,5) if mode=='free' else (202,4))
            assert r['kind']==dict(free='practice_result',instructed='blocked',decline='refused')[mode]
            branches[mode]=dict(candidates=opts,result=r.get('reason',r['kind']),
                                position_mm=end['position_mm'],revision=end['revision'],tip=db.tail)
    return dict(common_before=first,after=branches)


def recovery_cues(state,run):
    # Revoke only the distractor after a wrong recall. Red1 remains visible.
    start=deepcopy(state)
    active=state['notebooks']['A']['cue']
    assert active['claim']['source']==OTHER and active['object']==BOOK
    cut=[g for g in VIEWS if g!=['view','A',OTHER]]
    after,out=episode(state,frame(33,choose('check'),rights=cut),run)
    assert out['study']['A']['kind']=='blocked' and after['notebooks']['A']['cue'] is None
    assert after['seen']==state['seen'] and after['notebooks']['A']['claims']==state['notebooks']['A']['claims']
    assert state==start
    # In a second branch the observer re-checks the object without losing permission.
    verified,out=episode(state,frame(33,choose('check')),run)
    assert out['study']['A']['correction']['result']=='wrong_object'
    def hypotheses(s):
        return [recall(s['seen']['A'],BOOK,{BOOK,OTHER},34,0,i) for i in range(256)]
    count=lambda x:sum(t.get('source')==BOOK and t['guess_mm']==210 for t in x)
    a,b=map(count,(hypotheses(state),hypotheses(verified)))
    assert a==0 and b>0 and state==start
    return dict(revoked='blocked',seeds=256,correct_without_view=a,correct_after_view=b)


def variable_cost():
    # Independent accounting comparator, not a change to daily/1 scheduling.
    def execute(cost,split):
        paid=[0]*4
        done=[0]*4
        last=[0]*4
        wait=[0]*4
        elapsed=0
        while elapsed<1440:
            for i,c in enumerate(cost):
                amount=1 if split else c
                wait[i]=max(wait[i],elapsed-last[i])
                elapsed+=amount
                last[i]=elapsed
                paid[i]+=amount
                done[i]=paid[i]//c
        assert elapsed==1440 and sum(paid)==1440
        return dict(service=paid,finished=done,max_wait_units=wait)
    for costs in permutations((1,2,4,8)):
        a,b=execute(costs,False),execute(costs,True)
        assert a['finished']==[96]*4 and b['service']==[360]*4
        assert max(a['max_wait_units'])==14 and max(b['max_wait_units'])==3
    return dict(costs=[1,2,4,8],jobs=execute([1,2,4,8],False),slices=execute([1,2,4,8],True),
                total_units=1440,permutations=24,installed=False)


def run(tmp):
    raw=list(days())
    path=tmp/'main'
    with Study(path,BRANCH,CAT) as db:
        marks={}
        for i in (33,35,96,97,131,141,471,len(raw)):
            marks.update(advance(db,raw[len(db.rows):i]))
            if i==33:
                corrected=recovery_cues(db.state,db.run)
            if i==35:
                habits=compare_habits(db.state,db.run)
            if i==96:
                sleep=digest(db.state['notebooks']['A']['samples'])
                assert db.state['bodies']['A']['rest_status']=='asleep'
            if i==97:
                assert sleep==digest(db.state['notebooks']['A']['samples'])
                assert db.state['steps']==96 and db.state['bodies']['A']['rest_status']=='asleep'
                assert not any(db.state['notebooks'][p]['cue'] for p in PEERS)
            if i==131:
                decisions=controls(db.state,db.run)
            if i==141:
                grid=recall_grid(db.state)
            if i==471:
                sweep,table=surface_sweep(db.state,db.run)
        pin=db.checkpoint()
        events=deepcopy(db.rows)
        history=db.history(BOOK)
        assert db.state['steps']==672 and db.state['wall_s']==672*900+28800
        assert len(events)==673
        memory=db.state['notebooks']['A']
        assert all(not db.state['notebooks'][p]['samples'] for p in 'BCD')
        assert not db.state['seen']['C']
        assert len(memory['corrections'])==2 and memory['goals']['align']['state']=='abandoned'
        assert memory['claims'][1]['claim']['guess_mm']==340
        assert not db.state['bodies']['A']['last_recall']
        assert len(history)==9
    data=reports(events)
    assert data[29]['proposal']['candidates']==[]
    assert data[30]['reason']=='COMPUTE_STARVED' and data[90]['reason']=='sleep gate'
    assert data[33]['correction']['result']=='wrong_object' and data[33]['correction']['observed_mm']==210
    assert data[49]['correction']['result']=='old_revision'
    assert data[44]['proposal']['candidates']==['align','check','habit']
    assert data[45]['kind']=='refused' and data[47]['kind']=='deferred'
    assert 'align' not in data[48]['proposal']['candidates'] and 'align' in data[50]['proposal']['candidates']
    assert data[51]['kind']=='abandoned' and 'align' not in data[130]['proposal']['candidates']
    assert data[119]['proposal']['candidates']==['check']
    assert data[131]['choice']=='habit' and data[131]['learning']=='learned'
    assert data[132]['reason']=='view denied' and data[133]['kind']=='blocked'
    assert 'habit' not in data[420]['proposal']['candidates']
    assert data[470]['learning']=='invalidated' and data[472]['kind']=='blocked'
    assert [data[i]['learning'] for i in (474,476,478)]==['calibrating','learned','learned']
    assert marks[34]['self_rating']==100 and marks[129]['self_rating']==0
    assert marks[43]['prior']['mae_mm']==marks[129]['prior']['mae_mm']<marks[34]['prior']['mae_mm']
    assert marks[421]['prior']['mae_mm']>marks[129]['prior']['mae_mm']
    assert marks[469]['prior']['mae_mm']>marks[469]['no_history']['mae_mm']
    assert marks[479]['prior']['mae_mm']==0 and marks[479]['count']==3
    assert marks[479]['lit']==2 and marks[671]['lit']==0 and marks[479]['dim']==0
    assert 'habit' not in data[616]['proposal']['candidates']
    assert grid['loaded']['none']>grid['near']['none'] and grid['near']['partial']>0
    assert grid['distant']['none']>grid['near']['none'] and grid['near']['confused']>0
    with Study.restore(path,BRANCH,CAT,pin) as db:
        assert db.rows==events and db.history(BOOK)==history
        assert db.state['notebooks']['A']==memory
    # Restart with partial information at a day boundary and immediately after invalidation.
    resume=tmp/'restart'
    for start,end in ((0,96),(96,472),(472,len(events))):
        with Study(resume,BRANCH,CAT) as db:
            assert len(db.rows)==start
            for i in range(start,end):
                assert db.submit(db.run,i,raw[i])==(events[i][1],True)
                assert db.submit(db.run,i,raw[i])==(events[i][1],False)
    with Study.restore(resume,BRANCH,CAT,pin) as db:
        assert db.rows==events
        edited=deepcopy(raw[36])
        edited['exercise']['A']['distance']=21
        try:
            db.submit(db.run,36,edited)
        except Conflict:
            pass
        else:
            raise AssertionError('conflicting retry')
    paired=paired_restart(tmp)
    assert paired['after']['free']['tip']==events[132][1]
    assert all(r[4]<=r[3] and r[5]<=1 for r in table)
    assert table[300][0]==800 and table[300][4]<table[300][3]
    result=dict(paired=paired,retrieval_check=corrected,example_800=table[300],scope='PASS_WITH_SCOPE',evidence='VERIFIED_OFFLINE',days=7,records=len(events),
                windows=672,restored=True,duplicate_events=673,offline_gap_s=28800,tip=pin['tail'],
                skill={str(k):v for k,v in marks.items()},held_out_mm=TEST,sweep=sweep,
                habit=habits,choice_controls=decisions,recall=grid,corrections=memory['corrections'],
                competition=data[44]['proposal']['candidates'],cost=variable_cost(),
                resident_started=False,physical_validation='NOT_RUN',volition='scripted')
    return result,events,pin,table


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(run(Path(folder))[0],sort_keys=True,indent=2))
