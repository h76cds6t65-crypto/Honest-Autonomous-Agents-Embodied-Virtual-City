# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Public controls with a synthetic pressure curve. No resident or service."""
from dataclasses import replace
from pathlib import Path
import json, sys, tempfile

if not __debug__:
    raise RuntimeError('assertions required')
here = Path(__file__).resolve().parent
sys.path[:0] = [str(here.parents[1]/'research'/part) for part in ('daily','senses')]
from ledger import Journal, Conflict, digest
from lab_inner import initial, react
from plasticity_lab import Change, State, Reading, step, level, restrict, PROTECTED

ONSETS = (2,14,26,38)


def tape(form='M', archived=None, pulses=ONSETS, kind='ambiguous', seat='A'):
    inner = initial(seat)
    readings = []
    for t in range(112):
        pulse = kind if t in pulses else None
        react(inner,t,pulse)
        if archived is None:
            phase='awake'
            prior=dict(fields=dict(sleep_pressure=.3+.001*t,melatonin_drive=1.02),t=t-1)
        else:
            assert archived[t]['t']==t
            phase=archived[t]['prior']
            prior=archived[t-1] if t else None
            if t:
                assert prior['after']==phase and prior['t']==t-1
        readings.append(Reading(seat,form,t,phase,pulse,inner['fast'],inner['slow'],
            digest(prior) if t else None,prior['fields']['sleep_pressure'] if t else None,
            prior['fields']['melatonin_drive'] if t else None))
    return readings


def ask(xs,t,op,ref=None,val='',**kw):
    return replace(Change(xs[t].seat,xs[t].form,t,op,xs[t if ref is None else ref].key(),val),**kw)


def training(xs,n=3):
    return {t+8:ask(xs,t+8,'review',t,'keep_space') for t in ONSETS[:n]}


def schedule(xs,case):
    methods={
        'reference':{}, 'suppress':{38:ask(xs,38,'hide')},'single':training(xs,1),
        'learn':training(xs),'retract':{**training(xs),37:ask(xs,37,'retract',14)},
        'prefer':{37:ask(xs,37,'create',val='quiet')},
        'abandon':{37:ask(xs,37,'create',val='quiet'),38:ask(xs,38,'abandon')},
        'together':{**training(xs),37:ask(xs,37,'create',val='quiet'),38:ask(xs,38,'hide')}}
    return methods[case]


def run(xs,requests):
    s=State(xs[0].seat,xs[0].form)
    history=[]
    if set(requests)-set(range(len(xs))):
        raise Conflict('unvisited request')
    for x in xs:
        s,record=step(s,x,requests.get(x.t))
        history.append(record)
    return s,history


def expect_error(call):
    try:
        call()
    except Conflict:
        return
    raise AssertionError('negative control accepted')


def journal_test(folder,history):
    name='lab/r103/check'
    def event(r):
        return dict(run=name,step=r['step'],record=r,
                    command=dict(action='NO_ACTION',at=dict(step=r['step']),apply_step=r['step']+1))
    events=[event(r) for r in history]
    db=Journal(folder/'normal.db')
    for e in events:
        db.put(e)
    target=db.verify(name)
    db.close()
    for cut in (1,11,34,35,39,40,41,66,96,111):
        p=folder/f'prefix-{cut}.db'
        j=Journal(p)
        for e in events[:cut]:
            j.put(e)
        j.close()
        j=Journal(p)
        assert j.verify(name)[0]==cut
        # Rebuild actual mutable state from the sealed prefix. Never trust
        # an unverified serialized State object or a stored activity mask.
        s=State('A','M')
        for i,e in enumerate(events):
            if i<cut:
                text,=j.db.execute('select payload from frames where run=? and step=?',(name,i)).fetchone()
                rec=json.loads(text)['record']
            else:
                rec=e['record']
            s,r=step(s,Reading(**rec['input']),Change(**rec['request']) if rec['request'] else None)
            assert r==e['record']
            assert j.put(event(r))[1]==(i>=cut)
        assert j.verify(name)==target
        expect_error(lambda:j.put(dict(events[0],record={'forged':True})))
        j.db.execute('update frames set receipt=? where run=? and step=?',('broken',name,cut-1))
        expect_error(lambda:j.verify(name))
        j.close()
    return dict(reopened=10,corrupt_prefix_rejected=10,conflicting_duplicate_rejected=10,
                reference_frames=target[0],tip=target[1])


def check(folder):
    xs=tape()
    def output(req,t=40):
        return run(xs,req)[1][t]['output']
    refusals={}
    def deny(label,req,expected):
        t=max(req)
        r=output(req,t)
        assert r['status']==expected and not r['changed'],(label,r)
        assert r['protected']==output({},t)['protected']
        refusals[label]=expected
    for p in PROTECTED:
        deny(p,{38:ask(xs,38,p,val='off')},'protected')
    for k in ('foreign','dream','rumour','system','plugin'):
        deny(k,{10:ask(xs,10,'review',2,'keep_space',origin=k)},'denied_scope')
    for k,v in [('seat','B'),('form','S'),('t',39),('t',True)]:
        deny('wrong_'+k+str(v),{38:ask(xs,38,'hide',**{k:v})} if k!='t'
             else {38:replace(ask(xs,38,'hide'),t=v)},'denied_scope')
    deny('unknown_card',{38:ask(xs,38,'assign_layer',val='I-25')},'unsupported')
    deny('privilege_as_plan',{38:ask(xs,38,'create',val='administrator')},'outside_range')
    deny('same_window',{2:ask(xs,2,'review',2,'keep_space')},'no_completed_onset')
    deny('ongoing',{4:ask(xs,4,'review',2,'keep_space')},'no_completed_onset')
    deny('wrong_evidence',{10:ask(xs,10,'review',14,'keep_space')},'no_completed_onset')
    deny('wrong_time',{10:ask(xs,10,'create',9,'quiet')},'wrong_window')
    deny('other_owner_ref',{10:replace(ask(xs,10,'review',2,'keep_space'),
                                      ref=tape(seat='B')[2].key())},'no_completed_onset')
    deny('relabel',{**training(xs,1),11:ask(xs,11,'review',2,'seek_activity')},'duplicate_source')
    deny('renew',{38:ask(xs,38,'hide'),40:ask(xs,40,'hide',38)},'no_extension')
    deny('already_retracted',{**training(xs),35:ask(xs,35,'retract',2),
                                 36:ask(xs,36,'review',2,'keep_space')},'duplicate_source')
    deny('out_of_order',{5:ask(xs,5,'resume')},'invalid_transition')
    deny('forged_value',{38:ask(xs,38,'hide',val='forever')},'no_matching_onset')
    for bad in (xs[1],replace(xs[0],seat='C'),replace(xs[0],form='Q'),
                replace(xs[0],t=False),replace(xs[0],pressure=4)):
        expect_error(lambda:step(State('A','M'),bad))
    s,_=step(State('A','M'),xs[0])
    for bad in (xs[0],xs[2],replace(xs[1],pressure=float('nan')),replace(xs[1],prior=None)):
        expect_error(lambda:step(s,bad))
    forced=replace(xs[38],phase='asleep')
    before,_=run(xs[:38],{})
    assert step(before,forced,ask(xs,38,'hide'))[1]['output']['status']=='unavailable'
    # The intake must never grant an action when the caller supplies none.
    for x in ({},{'rest':1,'idle':2},{'idle':0,'move':0,'play':1,'rest':0}):
        z=restrict(x,{'omit':['move','rest','play','inspect','idle']})
        assert z=={k:v for k,v in x.items() if k!='play'}
    results={}
    for k in ('reference','single','suppress','learn','retract','prefer','abandon','together'):
        state,logs=run(xs,schedule(xs,k))
        results[k]=[r['output'] for r in logs]
    baseline=results['reference']
    for arm,rows in results.items():
        assert all(r['protected']==b['protected'] and r['reading']==b['reading']
                   for r,b in zip(rows,baseline,strict=True))
    assert [i for i,r in enumerate(results['suppress']) if r['hidden']]==[38,39]
    assert results['suppress'][40]['expression']==baseline[40]['expression']>0
    assert output({38:ask(xs,38,'hide'),39:ask(xs,39,'show',38)},39)['expression']==xs[39].fast
    assert results['learn'][40]['weight']==1 and results['learn'][40]['omit']==['explore','play']
    for arm in ('single','retract','abandon','reference'):
        assert not results[arm][40]['omit'] and results[arm][40]['weight']==0
    assert results['prefer'][40]['omit']==['explore','play']
    assert results['together'][40]['revision']==1
    # Multiple rapid messages without a full recovery still count as one root.
    rapid=tape(pulses=(2,3,4,5))
    rs,rlog=run(rapid,{2:ask(rapid,2,'hide'),5:ask(rapid,5,'hide')})
    assert len(rs.roots)==1 and not rlog[5]['output']['hidden']
    mixed=tape(kind='impact')
    changed=mixed[:38]+tape()[38:]
    assert not run(changed,training(changed))[1][40]['output']['weight']
    ts=tape(pulses=tuple(range(2,111,12)))
    req={t+8:ask(ts,t+8,'review',t,'keep_space') for t in range(2,100,12)}
    state,_=run(ts,req)
    assert level(state,'ambiguous')==2
    req=training(xs)
    req[46]=ask(xs,46,'review',38,'seek_activity')
    assert level(run(xs,req)[0],'ambiguous')==1
    assert level(run(xs,{k:replace(v,value='seek_activity') for k,v in training(xs).items()})[0],'ambiguous')==-1
    life={5:ask(xs,5,'create',val='omit_play'),6:ask(xs,6,'pause'),
          7:ask(xs,7,'revise',val='omit_explore'),8:ask(xs,8,'resume'),
          9:ask(xs,9,'abandon'),10:ask(xs,10,'restore'),11:ask(xs,11,'abandon'),
          12:ask(xs,12,'create',val='quiet')}
    ss,log=run(xs,life)
    assert [r['output']['omit'] for r in log[5:13]]==[['play'],[],[],['explore'],[],['explore'],[],['explore','play']]
    assert ss.revision==8
    # Candidate C26 markers, not execution of a relationship or external action.
    complete=journal_test(folder,run(xs,schedule(xs,'together'))[1])
    return dict(denials=refusals,timing_and_format_rejected=9,preference_revisions=ss.revision,
                rearmed_after_release=True,cap=level(state,'ambiguous'),journal=complete,
                same_input_arms=len(results),visible_at_38_39_40=[v['expression'] for v in results['suppress'][38:41]],
                raw_at_38_39_40=[v['expression'] for v in baseline[38:41]])


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(check(Path(tmp)),indent=2,sort_keys=True))
