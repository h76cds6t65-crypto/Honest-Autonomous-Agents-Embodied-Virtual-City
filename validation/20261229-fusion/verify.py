# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Validate published summaries only. Scoring script on the private side rechecks every tick."""
import json
from pathlib import Path
from statistics import mean
from copy import deepcopy
NORMAL=('early','late','pull','reverse')
EXTRA=('low','zero','still')
CONTROL=('cut','force','timed','fusion')
FAULT=('delay','conflict','loss','joint','tendon','drop')
def votes(rows):
    return {k:[sum(t['windows'].get(k,[0,0,0])[i] for t in rows)for i in range(3)]for k in ('slide','coupled','mixed')}
def verify(data,stress):
    if not __debug__:raise RuntimeError('assertions required')
    s=data['scores']
    assert set(s)=={a+'_'+b for a in NORMAL+EXTRA for b in CONTROL}|{'pull_'+b for b in FAULT}
    assert len(data['matched_05'])==10 and len(data['fields'])==4
    for v in list(s.values())+list(stress.values()):
        assert v['excess_J']<=2.1e-14 and v['residual_N']<1.e-12 and v['max_solver']<=1e-14 and v['max_cone']<=1e-13
        assert v['work_J']+1.e-14>=v['loss_J']+v['end_J'] and v['full_mm']>=v['original_mm']>=0
        assert v['index']['released'] and v['middle']['released']
        assert all(x>=0 for x in v['sensor_max_abs_error'])
        if 'windows' in v:
            assert sum(x[0]for x in v['windows'].values())==40
            assert all(0<=x[1]<=x[0] and 0<=x[2]<=x[0] for x in v['windows'].values())
    for case in NORMAL+EXTRA:
        for mode in CONTROL:
            r=s[case+'_'+mode]
            assert r['trip'] is None and r['latch'] is None
            if mode in ('cut','force'):assert r['trigger'] is None
            if mode=='timed':assert r['trigger']==257
    relative={}
    for case in NORMAL+('low','zero'):
        a,b=[s[case+'_'+k]for k in ('timed','fusion')]
        relative[case]={k:b[k]/a[k]-1 for k in ('impulse_uNs','peak_uN','compression_nJ','full_mm')}
    mean_slip={m:mean(s[c+'_'+m]['full_mm'] for c in NORMAL)for m in CONTROL}
    normal=all(all(abs(relative[c][k])<=bound for k,bound in
        [('impulse_uNs',.05),('peak_uN',.05),('compression_nJ',.1)]) and relative[c]['full_mm']<=0 for c in NORMAL)
    normal=normal and mean_slip['fusion']<mean_slip['timed'] and s['still_fusion']['trigger'] is None
    wc=votes([s[c+'_force']for c in NORMAL+('still',)])
    judge=wc['slide'][2]>wc['slide'][1] and wc['coupled'][2]<=wc['coupled'][1]
    faults={}
    for f,expected in zip(FAULT,['stale_or_missing','conflict','stale_or_missing','joint','tendon','skin']):
        t=s['pull_'+f]
        assert t['trip']>=191 and t['latch']==expected
        faults[f]=max(t['peak_after_minus_lock_uN']+t['largest_stroke_increase_mm'])<=0
    assert len(stress)==4
    return dict(compatible=normal,recognition=judge,guards=faults,ordinary_windows=wc,secondary_windows=votes(list(stress.values())),
        mean_slip_mm=mean_slip,relative=relative,
        ordinary_gate='PASS_WITH_SCOPE' if normal and judge and all(faults.values()) else 'FAIL')
if __name__=='__main__':
    p=Path(__file__).parent
    d,x=[json.loads((p/f).read_text())for f in ('results.json','stress.json')]
    q=verify(d,x)
    assert q['ordinary_gate']=='FAIL' and q['compatible'] and all(q['guards'].values()) and not q['recognition']
    assert q['relative']['low']['full_mm']>0
    assert len({d['scores']['zero_'+m]['peak_travel_mm']for m in CONTROL})==1
    for k in ('peak_uN','impulse_uNs','compression_nJ','full_mm'):
        z=deepcopy(d);z['scores']['late_fusion'][k]*=2
        assert not verify(z,x)['compatible']
    print(json.dumps(q,indent=1,sort_keys=True))
