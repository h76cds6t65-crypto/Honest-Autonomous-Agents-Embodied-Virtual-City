# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Repeat the public contrasts. No access to the protected mesh or its solver."""
from pathlib import Path
import sys,json,tempfile,math
from statistics import fmean
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parents[1]/'research'/n)for n in ('experience','senses')]
from recheck import inspect_pair
from uncertainty import protection
from reobserve import review,BRANCHES
from residual import gap

def rates(data):
    truth=sum(x['truth'] for x in data)
    report={}
    for field in ('legacy','current','margin','bias_margin'):
        false=[r['id']for r in data if r[field] and not r['truth']]
        missed=[r['id']for r in data if not r[field] and r['truth']]
        ok=not(false or missed) and 0<truth<len(data)
        report[field]=dict(false=false,missed=missed,protected=sum(r[field]for r in data),
                           result='PASS_WITH_SCOPE' if ok else 'FAIL')
    return dict(count=len(data),over=truth,methods=report)

def entry(key,r,width,bias):
    f=r['forecast_uN']
    a,b=r['measured_uN']
    obs=[a+bias,b]
    m=gap(obs)
    y=gap(r['actual_uN'])
    legacy=abs(m)>1 or abs(m-gap(f))>.65
    split=inspect_pair(f,obs,'OK')
    assert split['block_reuse']==legacy and split['protect']==(abs(m)>1)
    g=protection(split,width)
    b=protection(split,width+.25)
    assert g['proposal'] is None and (not legacy or g['block_reuse'])
    return dict(id=key+(('+'if bias>0 else '-')if bias else ''),bias=bias,measured=m,actual=y,
                legacy=legacy,current=split['protect'],truth=abs(y)>1,stale=split['stale'],
                margin=g['protect'],status=g['kind'],bias_margin=b['protect'],
                bias_status=b['kind'],outside=abs(m-y)>width)

def contrasts(group,width):
    clean=[entry(k,r,width,0.)for k,r in group.items()]
    disturbed=[entry(k,r,width,z)for k,r in group.items()for z in [-.25,.25]]
    return dict(clean=rates(clean),disturbed=rates(disturbed),raw=clean+disturbed)

def paired(rows):
    keys='DEFGHIJK'
    cases=[]
    for i,k in enumerate(keys):
        item=rows[k];a=item['first'];z=item['control'];t=item['locked']
        assert z['per_mille']==a['per_mille']==609
        error=gap(a['measured_uN'])-gap(a['forecast_uN'])
        assert t['baseline']==gap(z['forecast_uN']) and t['updated']==t['baseline']+error
        y=gap(z['actual_uN'])
        different=rows[keys[(i+1)%8]]['locked']['updated']
        v=dict(key=k,control=y,baseline=abs(t['baseline']-y),updated=abs(t['updated']-y),
               wrong=abs(different-y),first_nJ=a['positive_work_nJ'],control_nJ=z['positive_work_nJ'])
        assert ('new'in item)==(abs(gap(a['measured_uN']))>1)==(t['adjustment'] is not None)
        if 'new'in item:
            extra=item['new']
            n=extra['per_mille']
            assert n==t['adjustment']['per_mille'] and 599<=n<=619
            assert gap(extra['forecast_uN'])+error==t['adjustment']['predicted_gap']
            u=gap(extra['actual_uN'])
            v.update(n=n,correction=u,improved=abs(u)<abs(y) and abs(u)<=1,
                     extra_nJ=extra['positive_work_nJ'])
        cases.append(v)
    mae={n:fmean(r[n]for r in cases)for n in ('baseline','updated','wrong')}
    improved=[r['improved']for r in cases if 'improved'in r]
    ok=mae['updated']<min(mae['baseline'],mae['wrong'])
    return dict(mae_uN=mae,better=sum(r['updated']<r['baseline']for r in cases),
                forecast='PASS_WITH_SCOPE'if ok else 'FAIL',
                correction=('PASS_WITH_SCOPE' if all(improved) else 'FAIL')if improved else 'NOT_RUN',
                extra_work_nJ=sum(r.get('extra_nJ',0)for r in cases),cases=cases)

def attention(tmp,all_rows):
    outcomes={}
    def forbidden():raise AssertionError('unexpected later acquisition')
    for name,(r,next_values) in all_rows.items():
        f=r['forecast_uN'];obs=r['measured_uN']
        v=inspect_pair(f,obs,'OK')
        if not v['cue']:
            assert review(tmp/name,f,obs,forbidden,'observe')['new_samples']==0
            continue
        branches={}
        for branch in BRANCHES:
            cb=(lambda:(next_values,'OK'))if branch=='observe'else forbidden
            res=review(tmp/(name+branch),f,obs,cb,branch)
            assert res['first']==v and res['command']=='NO_ACTION'
            assert res['new_samples']==int(branch=='observe')
            branches[branch]=res['outcome']
        for bad in ('LOST','CONFLICT'):
            late=review(tmp/(name+bad),f,obs,lambda:(None,bad),'observe')
            assert late['outcome']=='protect' and late['second']['block_reuse']
            assert review(tmp/(name+bad+'1'),f,obs,forbidden,'observe',status=bad)['first']['protect']
        outcomes[name]=branches
    # Positive control for one transient readout. The first flag is retained.
    transient=review(tmp/'transient',[10,10],[10.8,10],lambda:([10,10],'OK'),'observe')
    assert transient['outcome']=='not_repeated' and transient['first']['block_reuse']
    return outcomes

def compute():
    if not __debug__:raise ValueError('assertions required')
    prev=json.loads((here.parent/'20261229-attention/materials.json').read_bytes())
    a=json.loads((here/'readings.json').read_bytes())
    raw=prev['cases']
    reference=[c[t] for c in raw for t in ['fixed','depth','revised'] if c[t]]+prev['return_probes']
    assert len(reference)==13
    width=max(abs(gap(r['actual_uN'])-gap(r['measured_uN']))for r in reference)
    old={k:v['fixed']for k,v in zip('0ABC',raw)}
    rows=a['cases']
    assert set(rows)==set('DEFGHIJKLMNOPQ')
    main={k:rows[k]['first']for k in 'DEFGHIJK'}
    held={k:rows[k]['first']for k in 'LMNOPQ'}
    for r in list(main.values())+list(held.values()):
        assert r['forecast_uN']==old['0']['forecast_uN'] and r['per_mille']==609
    both={k:(r,a['previous_late'][k]) for k,r in old.items()}
    both.update({k:(r['first'],r['second'])for k,r in rows.items()})
    for x in (None,[1],[0,1],[True,2],[1.,math.inf],[math.nan,2.]):
        y=inspect_pair([2.,2.],x,'OK')
        assert y['protect'] and y['block_reuse'] and y['over'] is None
        assert protection(y,width)['kind']=='fault'
    assert not inspect_pair([1.,1.],[2.,1.],'OK')['protect']
    assert inspect_pair([1.,1.],[2.00001,1.],'OK')['protect']
    for key,(r,_) in both.items():
        # The fault path withholds every cue.
        # The private full-history tests exercise the same paths on D–K.
        for bad in ('LOST','CONFLICT'):
            v=inspect_pair(r['forecast_uN'],r['measured_uN'],bad)
            assert v['protect'] and v['block_reuse'] and v['cue'] is None
    with tempfile.TemporaryDirectory()as t:
        branch=attention(Path(t),both)
    assert 'B'in branch
    # Post hoc gap-only counterexample. This is a hypothetical interval test,
    # not a claim that either trial produced identical raw gauge data.
    i,p=rows['I']['first'],rows['P']['first']
    midpoint=(gap(i['measured_uN'])+gap(p['measured_uN']))/2
    possible=[abs(gap(x['actual_uN'])-midpoint) for x in (i,p)]
    assert max(possible)<width and abs(gap(i['actual_uN']))>1>=abs(gap(p['actual_uN']))
    ambiguity=dict(hypothetical_gap=midpoint,required_error_I_P=possible)
    return dict(width=width,posthoc=ambiguity,previous=contrasts(old,width),primary=contrasts(main,width),
                additional=contrasts(held,width),reobserve=branch,transfer=paired(rows),
                transient_control='not_repeated',automatic_actions=0,activated=False)

if __name__=='__main__':
    res=compute()
    data=(json.dumps(res,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    if sys.argv[1:]==['--emit']:sys.stdout.buffer.write(data)
    else:
        assert data==(here/'results.json').read_bytes()
        print('Reproduced 03. Primary force classification:',res['primary']['clean']['methods']['current']['result'])
