# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Recompute gates using published window counts. Counts per label = [windows, old calls, candidate calls]."""
from pathlib import Path
import json
def judge(rows):
    keys=[t+'_'+d for t in ['early','late']for d in ['pos','neg']]
    assert set(rows)=={'still'}|{q+'_'+k for q in keys for k in ['brief','held','low']}
    def combine(names,seed):
        return {k:[sum(rows[q]['counts'][seed][k][i] for q in names) for i in range(3)] for k in ('slide','coupled','mixed')}
    out={}
    for s in ('4319','8693'):
        for row in rows.values():
            a=row['counts'][s]
            assert sum(n for n,_,_ in a.values())==40
            assert all(0<=x<=n and 0<=y<=n for n,x,y in a.values())
        issue=[];coverage=[]
        for key in keys:
            group=combine([key+'_brief',key+'_held'],s)
            if min(group['slide'][0],group['coupled'][0])==0:coverage.append(key+'/classes')
            p=rows[key+'_brief']
            assert p['recovered']==(p['peak_um']>0 and p['remaining_um']<=.5*p['peak_um'])
            if not p['recovered']:coverage.append(key+'/return')
        usual=combine([k for k in rows if not k.endswith('_low')],s)
        low=combine([k for k in rows if k.endswith('_low')],s)
        still=combine(['still'],s)
        if any(r[2] for r in still.values()):issue.append('still')
        if usual['slide'][2]<=usual['slide'][1]:issue.append('no_gain')
        if usual['coupled'][2]>usual['coupled'][1]:issue.append('false_calls')
        if low['slide'][2]<low['slide'][1] or low['coupled'][2]>low['coupled'][1]:issue.append('low_regression')
        out[s]=dict(ordinary_and_still=usual,low=low,still=still,missing=coverage,violations=issue,
                    coverage='BLOCKED'if coverage else 'PASS_WITH_SCOPE',
                    recognition='FAIL'if issue else 'BLOCKED'if coverage else 'PASS_WITH_SCOPE')
    return out
if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    print(json.dumps(judge(json.loads(Path(__file__).with_name('results.json').read_bytes())),indent=1))
    errors=json.loads(Path(__file__).with_name('errors.json').read_bytes())
    for seed in (4319,8693):
        rows=[r for r in errors if r['seed']==seed]
        assert [(r['case'],r['end'],r['site'])for r in rows]==[
            ('late_neg_brief',311,'index'),('late_neg_held',419,'index'),('late_neg_held',419,'middle')]
        for r in rows:
            assert r['end']-r['marker_sample']==7 and not r['skin_call'] and r['speed_mm_s']<=.002 and r['fraction']<=.01
            assert r['marker_um']< -2 and r['velocity_mm_s']<-.035
            if r['end']==419:assert r['offline_v25_at_sample']<0<r['offline_v25_at_end']
