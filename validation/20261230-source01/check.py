# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Closed offline counterfactuals. Archived inputs are reconstructed via restore.extract."""
from pathlib import Path
import hashlib,json,lzma,sys,tempfile
from collections import Counter
from dataclasses import replace
from itertools import permutations
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from restore import extract,canonical,digest
from ledger import Journal,Conflict
from calibration import compare, results, compare_prior, past_results
from sections import strip_trials,summary
from source_branch import prepare,inspect,rumours,follow,after
from source_check import from_hand,from_sight,assess,resolve,Report,DT,expectation


def totals(rows):
    report={}
    for k in ('echo','hold','checked','withdraw_use','withdraw_sight'):
        cases=[r['control'][k] for r in rows if k in r['control']]
        report[k]=dict(n=len(cases),accepted=sum(r['accepted'] for r in cases),
                       moves=sum(r['executed'] for r in cases),absolute_mm=sum(r['error_mm'] for r in cases),
                       inside=sum(r['error_mm']<=4 for r in cases))
    change=Counter()
    for r in rows:
        c=r['control']
        for ref in ('echo','hold'):
            delta=c[ref]['error_mm']-c['checked']['error_mm']
            change[ref+'_'+('better' if delta>0 else 'same' if delta==0 else 'worse')]+=1
    return dict(branches=report,compared_to=change,reasons=Counter(r['decision']['reason'] for r in rows),
                adjustments=[dict(at=r['window'],prior_mm=r['control']['hold']['error_mm'],
                  offered_mm=r['decision']['offer_mm'],executed=r['control']['checked']['executed'],
                  resulting_mm=r['control']['checked']['error_mm'])
                  for r in rows if r['decision']['offer_mm'] is not None])


def reject(f,*args,**kw):
    try:
        f(*args,**kw)
    except Conflict:
        return
    raise AssertionError(f)


def ancestry():
    a=Report('1','B',245)
    b=Report('2','C',245,('1',))
    c=Report('3','D',245,('1',))
    d=Report('4','B',245,('2','3'))
    original=resolve([a,b,c,d])
    for order in permutations([a,b,c,d]):
        assert resolve(list(order)+[a,c])==original
    assert original['roots']==['B']
    reject(resolve,[b])
    reject(resolve,[a,replace(a,value=246)])
    reject(resolve,[replace(a,parents=('2',)),b])
    altered=resolve([a,replace(b,value=240)])
    assert altered['conflicting_roots']==['B'] and not altered['confirmed']
    other=Report('5','D',245)
    mixed=resolve([b,other,replace(d,parents=('2','5')),a])
    assert mixed['lineage']['4']==['B','D'] and not mixed['confirmed']
    return dict(reordered=24,roots_after_4_messages=original['roots'],
        mixed_roots=mixed['lineage']['4'],cycle_dangling_conflicting='rejected')


def faults(x):
    ctx=prepare(x)
    m=from_hand(ctx,x['measurement'])
    now=(ctx.window+2)*DT
    _,o=inspect(x)
    eye=from_sight(ctx,o)
    messages=rumours(ctx.start_mm)
    def assess_case(hand=m,sight=eye,posts=messages,access=True,clock=now):
        return assess(ctx,posts,hand,sight,view_granted=access,clock=clock)
    results={}
    def closed(name,d,reason=None):
        if reason:
            assert d['reason']==reason,(name,d)
        assert d['control']=='defer' and d['position_mm'] is None and d['offer_mm'] is None,name
        results[name]=d['reason']
    for mode in ('screen','revoked','no_slot','unavailable','decline'):
        s,z=inspect(x,mode)
        assert z is None and s['inner']['A']['last_read'] is None
        assert s['seen']['A']==x['world']['seen']['A']
        closed(mode,assess_case(sight=from_sight(ctx,z),access=mode!='revoked'))
    closed('second_permission_lost',assess_case(access=False),'not_authorized')
    closed('missing_feedback',assess_case(hand=None),'no_feedback')
    closed('older_object',assess_case(sight=replace(eye,revision=ctx.version-1)),'wrong_object_version')
    closed('wrong_book',assess_case(sight=replace(eye,book='red2')),'wrong_object_version')
    closed('expired_decision',assess_case(clock=now+1),'old_or_early')
    def adj(p,**kwargs):
        return replace(p,sample=replace(p.sample,**kwargs))
    for k,packet in {
        'future':adj(eye,sample=now+1),'delayed':adj(eye,arrival=now+1),
        'unavailable_view':adj(eye,status='unavailable'),
        'archive_read':adj(eye,sample=now-DT,arrival=now-DT),
        'wrong_viewer':adj(eye,owner=replace(eye.sample.owner,resident='B')),
        'wrong_form':adj(eye,owner=replace(eye.sample.owner,form='S')),
        'wrong_run':adj(eye,owner=replace(eye.sample.owner,run='other')),
        'unbounded':adj(eye,error_abs=None),
        'wrong_unit':adj(eye,route=replace(eye.sample.route,units=('m',))),
        'inferred':adj(eye,arrival_kind='inferred'),
        'flagged':adj(eye,flags=('suspect',))}.items():
        closed(k,assess_case(sight=packet))
    actual=x['world']['books']['red1']['position_mm']
    good=assess_case()
    assert not good['heard']['confirmed']
    if m is not None:
        reject(expectation,ctx,good,[x['measurement']])
        reject(expectation,ctx,good,[dict(x['measurement'],window=ctx.window-1,source=[])])
        reject(expectation,replace(ctx,book='red2'),good,[])
    if m is None:
        closed('unobservable_baseline',good,'no_feedback')
        return results
    assert good['reason']=='corrected' and good['position_mm']==actual
    assert assess_case(posts=rumours(actual))['reason']=='supported'
    assert assess_case(posts=rumours(ctx.start_mm,1))['control']==good['control']
    assert assess_case(posts=rumours(ctx.start_mm,32))['offer_mm']==good['offer_mm']
    closed('common_read_path',assess_case(sight=from_sight(ctx,o,shared=True)),'same_path')
    closed('misdated',assess_case(hand=adj(m,sample=now-DT-1)),'invalid_sample')
    closed('hand_lost',assess_case(hand=adj(m,status='unavailable')),'invalid_sample')
    closed('hand_wrong',assess_case(hand=adj(m,values=(m.sample.values[0]-1,))),'channel_conflict')
    closed('eye_wrong',assess_case(sight=adj(eye,values=(actual+1,))),'channel_conflict')
    reject(from_hand,ctx,dict(x['measurement'],source=['wrong']))
    # Preserve common-mode failure. Neither device reports the imposed +6 mm offset.
    biased_eye=adj(eye,values=(actual+6,))
    biased_hand=adj(m,values=(m.sample.values[0]+6,))
    shared=assess_case(hand=biased_hand,sight=biased_eye)
    assert shared['position_mm']==actual+6
    results['unreported_common_offset']='false_agreement'
    results['wrong_offer']=shared['offer_mm']!=good['offer_mm']
    return results


def journal(rows,folder):
    path=Path(folder)/'checks.sqlite'
    db=Journal(path)
    trial=digest(['source-01',rows[0]['prior_receipt']])
    prev='ROOT'
    for i,r in enumerate(rows):
        rec=dict(run=trial,step=i,parent=prev,payload=r,
                 command=dict(action='NO_ACTION',at=dict(step=i),apply_step=i+1))
        prev,fresh=db.put(rec)
        assert fresh
        if i in (0,40):
            anchor=db.verify(trial)
            db.close()
            db=Journal(path)
            assert db.verify(trial)==anchor
            assert db.put(rec)==(prev,False)
            reject(db.put,dict(rec,payload={}))
    assert db.verify(trial)==(len(rows),prev)
    db.close()
    db=Journal(path)
    decoded=[json.loads(v)['payload'] for v, in db.db.execute('select payload from frames order by step')]
    assert decoded==rows
    assert db.verify(trial)==(len(rows),prev)
    db.close()
    return prev


def checked(rows):
    details=[]
    for r in rows:
        d=r['decision']
        a=r['control']['checked']
        z=a['confirmation'] if a['executed'] else d
        assert r['private_versions'][1]['revises']==r['private_versions'][0]['version']
        if z['position_mm'] is None:
            assert d['reason']=='no_feedback' and not a['executed']
            details.append('unknown')
        else:
            assert z['position_mm']==a['position_mm']
            details.append('inside' if abs(z['position_mm']-r['scoring_only']['target_mm'])<=4 else 'outside')
    return Counter(details)


def analyze(cases,out=None):
    rows=[]
    issues={}
    for x in cases:
        v=follow(x)
        f=faults(x)
        v['faults']=f
        v['calibration']=compare(x,v)
        v["estimate"]=compare_prior(x,v)
        v["strip"]=strip_trials(x,v)
        rows.append(v)
        for k,r in f.items():
            issues.setdefault(k,Counter())[str(r)]+=1
    assert len(rows)==82 and len(set(r['prior_receipt'] for r in rows))==82
    report=totals(rows)
    assert report['branches']['hold']['inside']==73
    assert report['reasons']=={'corrected':79,'no_feedback':3}
    assert report['branches']['checked']['inside']>=report['branches']['hold']['inside']
    assert report['branches']['withdraw_use']['moves']==report['branches']['withdraw_sight']['moves']==0
    assert report['compared_to']['hold_worse']==0
    assert report['branches']['checked']==dict(n=82,inside=79,accepted=7,moves=6,absolute_mm=53)
    assert len(report['adjustments'])==9
    assert all(a['resulting_mm']<=4 for a in report['adjustments'] if a['executed'])
    assert checked(rows)==dict(inside=76,outside=3,unknown=3)
    assert all(len(r['control'][k]['steps'])<=9 for r in rows for k in r['control'])
    with tempfile.TemporaryDirectory() as tmp:
        tip=journal(rows,tmp)
    raw=''.join(canonical(row)+'\n' for row in rows).encode()
    report.update(segments=summary(rows),prior_tests=past_results(rows),reference_tests=results(rows),errors=issues,relays=ancestry(),observable=checked(rows),receipt_tip=tip,
        rows=len(rows),private_sha256=hashlib.sha256(raw).hexdigest(),private_bytes=len(raw),
        folded_reports='one origin',evidence='VERIFIED_OFFLINE',result='PASS_WITH_SCOPE',
        undeclared_common_bias='FAIL',sensors='simulated',commands=0,independent_hardware='NOT_RUN')
    if out is not None:
        with Path(out).open('xb') as f:
            f.write(lzma.compress(raw))
    return report


if __name__=='__main__':
    data=extract(Path(sys.argv[1]))
    print(json.dumps(analyze(data,sys.argv[2] if len(sys.argv)>2 else None),sort_keys=True,indent=2))
