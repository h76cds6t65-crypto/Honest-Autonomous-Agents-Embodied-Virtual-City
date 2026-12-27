# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Cross-check released totals, two time grids and synthetic controls without asset access."""
import json
from copy import deepcopy
from pathlib import Path
from math import isfinite
import boundary

def need(condition, why):
    if not condition:
        raise ValueError(why)

def metric(x):
    n=x['pairs']
    high=x['over_1mm']
    maximum=x['max_mm']
    need(type(n) is int and type(high) is int and 0<=high<=n and n>0, 'pairs')
    need(isfinite(maximum) and 0<=x['rms_mm']<=maximum and (high==0)==(maximum<=1), 'motion')

def check(d):
    s=d['status']
    need(d['phase']==1 and s==dict(evidence='VERIFIED_OFFLINE',local='PASS_WITH_SCOPE',garment='FAIL',
        applied=False,complete_sweep='NOT_RUN',force='NOT_RUN',independent_host=False),'scope')
    need(d['tick_divisor']==32 and d['minimum_mm']==.1 and d['body_faces']==546812, 'units')
    need((d['captures'],d['per_capture_counts'],d['interval_passes'])==(3,44,2),'runs')
    b=d['baseline']
    need(b['initial']==b['reopen']==b['integer_R05']+b['pending']==147 and b['integer_R05']==36
         and b['matching']==147*44 and b['added']==0,'baseline')
    need((b['old_signature_pairs'],b['remaining_signature_pairs'],b['remaining_signature_frames'])==(98,46,43),'old differences')
    base=[*range(2848,2881,4),2888,2896,2904,2912]
    times=sorted(base+[2857,2858,2859])
    need([f['t'] for f in d['samples']]==times,'sampling')
    f={row['t']:row for row in d['samples']}
    need([a['puff_body'][0] for a in f.values()]==[0,0,0,100,100,100,100,98,98,98,100,100,100,8,6,6],'raw sequence')
    for t,a in f.items():
        need(a['puff_body']==a['all_body'] and a['puff_body'][1]==0 and a['local'] is True,'body')
        need(a['self'][0]==a['self'][1]>0 and a['self_delta']==a['other_delta']==a['gap']==0,'nonregression')
        need(a['bow'][0]-a['lost']+a['added']==a['bow'][1]==64 and a['added']==28 and a['bow_control_delta']==0,'bow')
        n,l,g=a['feature']
        need(0<=l<=n==g and (n==0)==(a['puff_body'][0]==0) and n-l<=a['ranks'],'feature')
        need(a['ranks']==(7 if t<=2856 else 6) and 0<=a['edge_residual_mm']<=1e-4,'edge')
        q=a['shape']
        need(q['reversed']==q['violating_faces']==0 and q['degenerate_before']==q['degenerate_after'],'shape')
        need(0<=q['max_edge_relative']<=.10 and 0<=q['max_area_relative']<=.15 and 0<=q['max_edge_change_mm']<=.5,'distortion')
    need(f[2880]['feature']==[8,4,8] and f[2880]['self'][0]==12658,'90')
    need([sum(f[t]['feature'][i] for t in base) for i in range(3)]==[65,37,65],'base coverage')
    coarse,fine=d['base_segments'],d['subdivision']
    distinct=coarse[:2]+fine+coarse[3:]
    for rows,grid in [(coarse,base),(fine,list(range(2856,2861))),(distinct,times)]:
        need([r['t'] for r in rows]==[list(p) for p in zip(grid,grid[1:])],'intervals')
    for seg in coarse+fine:
        l,r=seg['t']
        need(seg['unmatched']==([1,0] if l==2856 else [0,0]),'change in count')
        need(0<=seg['largest_change']<=.005 and seg['feature']['pairs']==min(f[t]['ranks'] for t in [l,r]),'feature links')
        for a in [seg['feature'],seg['motion']['nearest'],seg['motion']['tracked']]:
            metric(a)
            need(a['over_1mm']==0, 'threshold')
        for t,(n,labels,paired,stable) in zip((l,r),seg['hit_counts'],strict=True):
            need(n==paired==f[t]['puff_body'][0] and 0<=stable<=paired and 0<=labels<=paired,'hit coverage')
        a=seg['alternatives']
        need(0<a['common']<=min(a['visible']) and sum(a['visible'])==2*a['common']+a['alternative'],'oriented faces')
        need(min(a['omitted'])>0 and a['final']==seg['stable_unresolved'][1]==seg['switched_feature_unresolved']==0,'sweep scope')
    need([r['before_local_edit'] for r in coarse]==[0,0,13,0,0,0,0,0,0,2,0,0],'retained failures')
    need(coarse[2]['hit_counts'][1]==[100,46,100,0] and coarse[2]['stable_unresolved'][0]==0,'missed hits')
    need(sum(i['stable_unresolved'][0] for i in coarse)==707 and sum(i['alternatives']['raw'] for i in coarse)==339,'raw sweep')
    ctrl=d['offset_control']
    need(ctrl['coarse_initial_over']==[13,97] and ctrl['proportional']==[[2.6875,4,22],[2.75,0,10]],'controls')
    need(sum(ctrl['remaining_nearest_91_92'])==73 and ctrl['previous_nearest_over_90_5']==[1,1],'residual')
    for seg in fine:
        for name,v in seg['offset_before'].items():
            metric(v)
            need(v['pairs']==seg['motion'][name]['pairs'],'denominator')
    need([fine[0]['offset_before'][k]['over_1mm'] for k in ('tracked','nearest')]==[13,96],'fine control')
    h=d['hull_fine']
    need(h['sizes']==[13,7,7,7,7] and h['final']['outside_endpoints']==[0,5,5,5,0],'endpoints insufficient')
    need(h['raw']['five']['unresolved']==25 and h['final']['five']['unresolved']==0,'hull')
    need(len(h['final']['adjacent'])==4 and all(x['unresolved']==0 for x in h['final']['adjacent']),'local envelope')
    for key in ('raw','final'):
        h0=d['hull_coarse']
        need(h0['ticks']==[2856,2860] and h0['incident']==4 and h0['controls']==7,'four triangles')
        need(h0['tests']['rings'][key]==h[key]['endpoint_only'],'hull repeat')
    return dict(samples=len(f),segments=len(distinct),raw=sum(x['puff_body'][0] for x in f.values()),
        corrected=sum(x['puff_body'][1] for x in f.values()),feature=[sum(x['feature'][k] for x in f.values()) for k in range(3)],
        peak_mm={k:max(y['motion'][k]['max_mm'] for y in distinct) for k in ('tracked','nearest')},
        excluded_faces_per_side=[fn(x for y in distinct for x in y['alternatives']['omitted']) for fn in (min,max)])

def negative(d):
    changes=[('phase',2),('status.applied',True),('status.garment','PASS'),('minimum_mm',.05),('tick_divisor',8),
             ('baseline.added',10),('samples.3.t',2856),('samples.3.gap',1),('samples.3.self_delta',2),
             ('samples.3.shape.max_edge_relative',.101),('samples.3.shape.max_edge_change_mm',.501),
             ('samples.3.bow.1',0),('samples.3.feature.2',0),('base_segments.2.before_local_edit',0),
             ('base_segments.2.hit_counts.1.3',100),('subdivision.0.unmatched.0',0),
             ('subdivision.0.alternatives.omitted.0',0),('subdivision.0.alternatives.final',1),
             ('subdivision.0.motion.tracked.max_mm',1.001),('hull_fine.final.outside_endpoints.1',0),
             ('hull_fine.final.five.unresolved',1)]
    for path,value in changes:
        obj=target=deepcopy(d)
        keys=[int(x) if x.isdigit() else x for x in path.split('.')]
        for k in keys[:-1]:target=target[k]
        target[keys[-1]]=value
        try:check(obj)
        except ValueError:continue
        raise RuntimeError('bad summary accepted: '+path)
    return len(changes)
if __name__=='__main__':
    d=json.loads(Path(__file__).with_name('results.json').read_bytes())
    print(check(d))
    print('Rejected cases',negative(d),boundary.controls(),boundary.transition_controls())
    print('PASS_WITH_SCOPE | aggregate data and synthetic cases only | garment FAIL')
