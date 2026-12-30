# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""R-099 / R-144. A new observation is a separate treatment, not a repair of old inputs."""
import sys,json
from pathlib import Path
from copy import deepcopy
from collections import Counter
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from verify import ident,Rooms,Window,Sources
from lab_inner import initial,react,propose,selection
from ledger import digest

SWAP={'greeting':'bump','bump':'greeting','unclear':'unclear'}
GUARDED=('guard_correct','guard_wrong','guard_consistent','guard_repeated_error')
MODES=('original','misled','no_hint','later','inverted','revoked','occluded','not_shared','refused','expired')+GUARDED


def samples():
    # Exactly the same generation and train/holdout indices as 04 controls.blind.
    for i in range(24):
        m=initial('B' if i%2 else 'A')
        for j in range(i%8):
            react(m,j*5,'welcome')
            react(m,j*5+1,None)
        for stimulus,cue in [('impact','bump'),('welcome','greeting'),('ambiguous','unclear')]:
            x=deepcopy(m)
            visible=react(x,50,stimulus)['response']['reflex']
            reference=react(x,51,None)['interpretation']['reading']
            yield i,visible,cue,reference


def options(label,seed):
    m=initial('A')
    m['interpretation']=dict(at=55,reading=label)
    ways=propose(m,55,200,False,False,False,False)
    return dict(choices=sorted(ways),pick=selection(ways,m,'A',55,seed))


def encounter(visible,hint,followup,mode,seed,table):
    # No reference or private stimulus is provided here. Both sample values are synthetic.
    def infer(v):
        vals=table.get((visible,v),set())
        return next(iter(vals)) if len(vals)==1 else 'uncertain'
    rooms=Rooms()
    rooms.edit('B','B','A','offer')
    rooms.edit('A','B','A','accept')
    actor=ident(dict(origin='paired'), 'A')
    w=Window(rooms,'B',actor,['tile'],grantor='B')
    record=Sources(w)
    calls=[]
    def initial_read(oid):
        calls.append(oid)
        return hint
    def later_read(oid):
        calls.append(oid)
        return followup()
    try:
        assert w.look(actor,'s1',50,['tile'],initial_read)=='noticed'
        initial_label=infer(w.focus.entries()[0]['value'])
        record.record(actor,'hypothesis',initial_label,51,['s1'])
        proposal=options(initial_label,seed)
        result=dict(initial=initial_label,final=initial_label,first=proposal,after=proposal,
                    reads=1,versions=1,status='no_new_data')
        if mode in ('original','misled','no_hint'):
            return result
        # The caption alone cannot authenticate its own meaning. Either decline or request
        # a later, scoped observation. A blocked request does not dispatch an activity.
        result.update(status='held',final='uncertain',after=dict(choices=['defer'],pick='defer'))
        if mode=='refused':
            return result
        if mode=='revoked':
            w.revoke('B')
        if mode=='expired':
            rooms.edit('B','B','A','alone')
        target='book' if mode=='not_shared' else 'tile'
        state=w.look(actor,'s2',54,[target],later_read,parent='s1',visible=mode!='occluded')
        if state!='noticed':
            assert calls==['tile']
            return result
        assert w.look(actor,'s2',54,[target],later_read,parent='s1')=='duplicate'
        assert calls==['tile','tile']
        fresh=infer(w.focus.entries()[-1]['value'])
        # Same publisher, same channel. Repetition supplies no independent confirmation.
        conflict=mode in GUARDED and fresh!=initial_label
        if conflict:
            fresh='uncertain'
        record.record(actor,'revision',fresh,55,['s1','s2'])
        versions=record.versions(actor)
        assert versions[0]['text']==initial_label and not any(x['world_fact'] for x in versions)
        revised=versions[-1]['text']
        result.update(status='revisited',final=revised,after=options(revised,seed),reads=2,versions=len(versions))
        if conflict:
            result.update(status='held',after=dict(choices=['defer'],pick='defer'))
        return result
    finally:
        w.close()


def run():
    train={}
    totals={mode:Counter() for mode in MODES}
    rows=[]
    for i,signal,cue,reference in samples():
        if i<4:
            train.setdefault((signal,cue),set()).add(reference)
            continue
        paired={}
        for mode in MODES:
            hint=cue if mode in ('original','inverted','guard_wrong','guard_consistent') else None if mode=='no_hint' else SWAP[cue]
            z=encounter(signal,hint,lambda:SWAP[cue] if mode in ('inverted','guard_wrong','guard_repeated_error') else cue,mode,i,train)
            paired[mode]=z
            counts=totals[mode]
            counts['unknown' if z['final']=='uncertain' else 'right' if z['final']==reference else 'wrong']+=1
            counts['read_again']+=z['reads']==2
            counts['changed_hypothesis']+=z['final']!=z['initial'] and z['versions']==2
            counts['changed_options']+=z['first']['choices']!=z['after']['choices']
            counts['changed_pick']+=z['after']['pick']!=z['first']['pick']
            counts['deferred']+=z['status']=='held'
        assert paired['later']['first']==paired['misled']['first']
        assert paired['later']['after']==paired['original']['after']
        rows.append([i,cue,reference,paired])
    assert len(rows)==60
    ref=json.loads((here.parent/'20261230-daily04/controls.json').read_bytes())['body']['context_test']
    for mode,k in [('original','given_context'),('misled','false_context'),('no_hint','outward')]:
        for t in ('right','wrong','unknown'):
            assert totals[mode][t]==ref.get(k+'_'+t,0)
    for mode in MODES[5:10]:
        assert totals[mode]['read_again']==0 and totals[mode]['deferred']==60
    assert totals['later']['changed_hypothesis']==40 and totals['later']['changed_pick']>0
    assert totals['inverted']['wrong']==40
    for k in GUARDED[:2]:
        assert totals[k]['wrong']==0 and totals[k]['deferred']==40 and totals[k]['unknown']==60
    assert totals['guard_consistent']['right']==40 and totals['guard_repeated_error']['wrong']==40
    return dict(baseline_cases=60,history_index_count=20,arms=totals,
        latter_cue_always_reliable='FAIL',new_evidence='synthetic intervention',
        classification='PASS_WITH_SCOPE',full_acceptance='NOT_RUN',commands=0,trace_digest=digest(rows)),rows


if __name__=='__main__':
    report,rows=run()
    if len(sys.argv)>1:
        with Path(sys.argv[1]).open('x') as f:
            for row in rows:
                print(json.dumps(row,sort_keys=True,separators=(',',':')),file=f)
    print(json.dumps(report,indent=2,sort_keys=True))
