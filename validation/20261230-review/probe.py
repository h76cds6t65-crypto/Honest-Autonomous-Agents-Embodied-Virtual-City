# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Audit-only contrasts. No new control path, persistent state, or further physical solves."""
from pathlib import Path
import json,sys,tempfile,inspect
if not __debug__:raise ValueError('run without -O')
here=Path(__file__).resolve().parent
root=here.parents[1]
sys.path[:0]=[str(root/'research'/d) for d in ('experience','senses')]
from sequence import Ordered, Identity, Context, Observation, Conflict
from cues import Cues
from focus import Focus
from recheck import inspect_pair
from reobserve import review,BRANCHES
from uncertainty import protection
from practice import Routine
owner=Identity('audit09','lab','M','one','09')
context=Context('lab','M','index+middle','unlabelled','balance')

def simultaneous(tmp):
    f=Focus(tmp/'focus',owner,4)
    def read(k,t,word):
        assert f.receive(owner,k,t,'desk',permit=True,quality='clear',read=lambda:word)=='noticed'
    read('paper',0,'book')
    read('rest',1,'chair')
    read('reminder',10,'book')
    c=Cues(tmp/'one',f)
    def put(k,t,kind,ref=None):return c.event(owner,k,t,kind,permit=True,ref=ref)
    put('copy',0,'remember','paper')
    put('one',2,'new','paper')
    put('start',3,'activate')
    put('hold',4,'shelve')
    try:put('second',5,'new','rest')
    except Conflict as e:blocked=str(e)
    else:raise AssertionError('review previous single-goal finding')
    assert blocked=='transition' and c.state()=='shelved'
    # A separate trace can represent a second goal. It does not arbitrate with the first.
    other=Cues(tmp/'two',f)
    assert other.event(owner,'second',5,'new',permit=True,ref='rest')['after']=='created'
    other.close()
    query=put('read',10,'cue','reminder')
    assert query['hits']==['copy'] and query['after']=='awakened'
    c.close()
    c=Cues(tmp/'one',f)
    assert c.state()=='awakened' and put('read',10,'cue','reminder')=='duplicate'
    result=dict(memory_hits=len(query['hits']),first_goal=c.state(),
                second_in_same_trace=blocked,second_in_separate_trace='created',
                replay='duplicate',full_competition='NOT_RUN')
    c.close();f.close()
    return result

def series(tmp,name,r,width):
    # Three distinct synthetic packet identities replay ONE archived numerical pair.
    # No assertion of three actual acquisitions or real-world frequency.
    pair=r['measured_uN']
    gate=inspect_pair(r['forecast_uN'],pair,'OK')
    margin=protection(gate,width)
    ids=['a','b','c']
    def reopen():return Ordered(tmp/name,owner,context,ids)
    s=reopen()
    for i,k in enumerate(ids):
        o=Observation(owner,s.route,1,i,i,tuple(pair),'OK',arrival_kind='simulated')
        assert s.deliver(k,o)=='accepted'
        assert s.deliver(k,o)=='duplicate'
        if i<2:assert s.summary()['prompt']=='pending'
    summary=s.summary()
    s.close()
    s=reopen()
    assert summary==s.summary() and not summary['commands']
    s.close()
    routine=Routine(context)
    for k in ids:routine.record(k,context,pair)
    assert routine.suggest(context,True)==summary['prompt']
    veto=routine.suggest(context,True,veto=True)
    assert veto=='inhibited'
    return dict(standalone_prompt=summary['prompt'],streak=summary['streak'],
        prior_model_block=gate['block_reuse'],margin=margin['kind'],
        explicit_veto=veto,commands=summary['commands'])

def compare(tmp):
    def prior(file):return json.loads((here.parent/file).read_bytes())
    b=prior('20261229-attention/materials.json')['cases']
    rows={k:v['first'] for k,v in prior('20261230-recheck/readings.json')['cases'].items()}
    rows.update({n:v['fixed']for n,v in zip('0ABC',b)})
    width=prior('20261230-recheck/results.json')['width']
    tests={n:series(tmp,n,r,width)for n,r in sorted(rows.items())}
    diverge=[n for n,t in tests.items() if t['prior_model_block'] and t['standalone_prompt']=='suggest_reuse']
    assert diverge==list('BEFIMNPQ')
    assert not tests['0']['prior_model_block'] and tests['0']['standalone_prompt']=='suggest_reuse'
    assert tests['A']['prior_model_block'] and tests['A']['standalone_prompt']=='unformed'
    # Different laboratory reasons can have the same no-op command.
    curr=rows['B']
    choices={}
    for b in BRANCHES:
        z=review(tmp/('case_'+b),curr['forecast_uN'],curr['measured_uN'],
                 lambda:(curr['measured_uN'],'OK'),b)
        choices[b]=[z['outcome'],z['command']]
    assert {v[1] for v in choices.values()}=={'NO_ACTION'}
    assert len({v[0]for v in choices.values()})==len(BRANCHES)
    return dict(kind='review_only',checks='VERIFIED_OFFLINE',physical_trials=0,
                goals=simultaneous(tmp),synthetic_series=tests,
                difference=diverge,branch_results=choices,live_dispatch='NOT_RUN',
                autonomy='NOT_RUN',summary_inputs=list(inspect.signature(Ordered.summary).parameters))
with tempfile.TemporaryDirectory()as path:
 print(json.dumps(compare(Path(path)),ensure_ascii=False,indent=2,sort_keys=True))
