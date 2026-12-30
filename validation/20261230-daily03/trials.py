# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Anonymous study scripts. No choice in this file is a resident's biography."""
import sys
from pathlib import Path
from copy import deepcopy
from collections import Counter

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parents[1]/'research'/d) for d in ('daily','senses','experience')]
from study import Study, episode
from room import boundary, PEERS
from retention import recall, strength, predict, slide, blank, candidates
from ledger import canonical, digest, Conflict

BOOK='red1'
OTHER='red2'
CAT=[(BOOK,'A',210),(OTHER,'B',340)]
BRANCH='lab/retention'
VIEWS=[['view','A',BOOK],['view','A',OTHER],['view','B',OTHER]]
LOOK=dict(op='inspect',object=BOOK,visible=True)
# Separate absolute movement distances. No scored target goes into any update.
TRAIN=(20,-30,25,-15)
TEST=(-39,-34,-27,-22,-18,-11,11,18,22,27,34,39)


def exercise(op,**kwargs):
    return dict(op=op,object=BOOK,**kwargs)


def cue(seed=0,load=0):
    return exercise('cue',seed=seed,load=load)


def choose(name,choice='adopt',distance=20):
    return exercise('choose',name=name,choice=choice,distance=distance)


def frame(i,exercise_a=None,*,tasks=None,budget=4,rights=VIEWS,gain=600,feedback='OK'):
    gates=dict.fromkeys(('force','contact','material','permission','reach'),True)
    return dict(scene=dict(boundary=boundary(i),tasks=tasks or {},budget=budget,rights=rights),
                exercise={'A':exercise_a} if exercise_a else {},
                bench=dict(enabled=True,status='OK',coupling=gain,feedback=feedback,gates=gates))


def practice(distance,assent='free'):
    return exercise('practice',distance=distance,assent=assent)


def days():
    # Independent exposure, goal declarations, false self-rating and body rest.
    timeline={
        26:dict(exercise_a=exercise('rating',value=100)),
        27:dict(exercise_a=exercise('file',name='check',purpose='read')),
        28:dict(exercise_a=exercise('file',name='align',purpose='place')),
        29:dict(exercise_a=cue(load=3)),
        30:dict(exercise_a=cue(),budget=0),
        31:dict(tasks={'A':dict(LOOK,object=OTHER),'B':dict(LOOK,object=OTHER),'C':LOOK}),
        32:dict(exercise_a=cue()),
        33:dict(exercise_a=choose('check')),
        44:dict(exercise_a=cue()),
        45:dict(exercise_a=choose('habit','refuse')),
        46:dict(exercise_a=cue()),
        47:dict(exercise_a=choose('align','defer')),
        48:dict(exercise_a=cue()),
        49:dict(exercise_a=choose('check')),
        50:dict(exercise_a=cue()),
        51:dict(exercise_a=choose('align','abandon')),
        52:dict(exercise_a=exercise('rating',value=0)),
        80:dict(tasks={'A':dict(op='settle')}),
        81:dict(tasks={'A':dict(op='sleep')}),
        90:dict(exercise_a=cue()),
        100:dict(tasks={'A':dict(op='dream_sample')}),
        117:dict(tasks={'A':dict(op='wake_rest',recall=False)}),
        119:dict(exercise_a=cue()),
        129:dict(tasks={'A':LOOK}),
        130:dict(exercise_a=cue()),
        131:dict(exercise_a=choose('habit',distance=-20)),
        132:dict(exercise_a=cue(),rights=[]),
        133:dict(exercise_a=choose('habit')),
        228:dict(exercise_a=cue()),
        324:dict(exercise_a=cue()),
        420:dict(exercise_a=cue()),
        468:dict(exercise_a=cue(load=3)),
        469:dict(tasks={'A':LOOK}),
        470:dict(exercise_a=practice(30)),
        471:dict(exercise_a=cue()),
        472:dict(exercise_a=choose('habit')),
        473:dict(tasks={'A':LOOK}),
        474:dict(exercise_a=practice(20,'instructed')),
        475:dict(tasks={'A':LOOK}),
        476:dict(exercise_a=practice(-30,'instructed')),
        477:dict(tasks={'A':LOOK}),
        478:dict(exercise_a=practice(25,'instructed')),
        616:dict(exercise_a=cue()),
    }
    for n,dist in enumerate(TRAIN):
        timeline[35+2*n]=dict(tasks={'A':LOOK})
        timeline[36+2*n]=dict(exercise_a=practice(dist))
    for i in range(672):
        if i==96:
            yield {'gap_s':28800}
        yield frame(i,gain=600 if i<469 else 1000,**timeline.get(i,{}))


def accuracy(samples,now,gain):
    # A read-only bench. All policies face the same held-out positions.
    err=[]
    for d in TEST:
        u=predict(samples,now,d)
        actual=slide(u,gain)
        err.append(abs(actual-d))
    return dict(mae_mm=round(sum(err)/len(err),4),worst_mm=max(err),errors=err)


def measurements(state,gain):
    now=state['steps']
    n=state.get('notebooks',{}).get('A',blank())
    samples=n['samples']
    assert not set(map(abs,TEST)) & {abs(r['goal']) for r in samples}
    assert all(r['window']<now for r in samples)
    snapshot=digest(state)
    result=dict(at=now,scale_per_mille=gain,count=len(samples),
                prior=accuracy(samples,now,gain),no_history=accuracy([],now,gain),
                lit=strength(n,BOOK,'lit',now),dim=strength(n,BOOK,'dim',now),
                self_rating=n['reports'][-1]['rating'] if n['reports'] else None)
    assert digest(state)==snapshot
    return result


def advance(db,items,cut=None):
    scores={}
    for raw in items:
        step=len(db.rows)
        if cut is not None and step==cut:
            break
        if 'gap_s' not in raw:
            now=db.state['steps']
            if now in (34,43,129,231,327,421,469,471,479,615,671):
                scores[now]=measurements(db.state,600 if now<469 else 1000)
            if now==469:
                scores['unchanged']=measurements(db.state,600)
        assert db.submit(db.run,step,raw)[1]
    return scores


def reports(rows):
    return {e['output']['window']:e['output']['study']['A'] for e,_ in rows
            if 'A' in e['output'].get('study',{})}


def recall_grid(state):
    # Identical observation archive, cue, age and seed pairs. Vary concurrent load only.
    seen=state['seen']['A']
    def sample(when,load):
        tokens=[recall(seen,BOOK,{BOOK,OTHER},when,load,i) for i in range(256)]
        hist=Counter(t['kind'] for t in tokens)
        return {**{k:hist[k] for k in ['none','partial','hypothesis']},
                'confused':sum(t.get('source')==OTHER and t['kind']=='hypothesis' for t in tokens)}
    return dict(near=sample(140,0),loaded=sample(140,3),distant=sample(440,0))
