# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Public summary checks and synthetic controls. No Blender or private data required."""
from copy import deepcopy
import json
from math import isclose, isfinite
from pathlib import Path
import motion


def require(value, message):
    if not value:
        raise ValueError(message)


def metric(x):
    n, bad = x['pairs'], x['over_1mm']
    maximum, rms = x['max_mm'], x['rms_mm']
    require(type(n) is int and type(bad) is int and 0 <= bad <= n and n > 0, 'sample size')
    require(isfinite(maximum) and 0 <= rms <= maximum, 'metric range')
    require((bad > 0) == (maximum > 1) and rms*rms*n >= bad, 'threshold')


def check(q):
    require(q['phase'] == 1 and q['evidence'] == 'VERIFIED_OFFLINE'
            and q['acceptance'] == 'FAIL' and q['local'] == 'PASS_WITH_SCOPE'
            and q['promotion'] is False and q['full_garment_sweep'] == q['load_or_touch'] == 'NOT_RUN', 'scope')
    b = q['baseline']
    require(b['initial'] == b['reopen'] == 147 and b['matching_pairs'] == 147*44, 'v0.6')
    require((b['raw_diff_frames'], b['raw_mesh_diff']) == (68,98), 'legacy signatures')
    require(q['all44_r05_archived'] == 36 and q['new_v06_records'] == 0, 'coverage')
    ticks = [712,720,722,724,726,728,730,732,734,736,744,752,760]
    samples = q['samples']
    require([s['tick'] for s in samples] == ticks and q['ticks_per_frame'] == 8, 'schedule')
    require(q['mesh_evaluations_per_tick'] == 3 and q['clearance_mm'] == .1, 'protocol')
    require((q['common_thirteen'],q['common_five'],q['precut_labels']) == (31084,31296,31968), 'labels')
    require([s['original_contact_pairs'] for s in samples] == [0,100,100,8]+[6]*9, 'raw intersections')
    for s in samples:
        require(s['pass_local'] is True and s['corrected_contact_pairs'] == s['min_gap_0_1_unresolved'] == 0, 'local')
        require(s['body_all'] == [s['original_contact_pairs'],0], 'body')
        require(0 <= s['unique_contact'] <= s['contact_vertices'] <= s['total'], 'contact subset')
        require(q['common_thirteen'] <= s['unique_pre_cut'] <= q['precut_labels'] < s['total'], 'subset')
        require(s['other_changed'] == s['self_changed'] == 0, 'pair identities')
        require(s['puff_self'][0] == s['puff_self'][1] > 0, 'self residual')
        old, new = s['bow_puff']
        require(old-s['bow_lost']+s['bow_new'] == new == 64 and s['bow_new'] == 28, 'bow changes')
        h = s['shape']
        require(h['degenerate_after'] == h['degenerate_before'] and h['reversed'] == h['violating_faces'] == 0, 'faces')
        require(0 <= h['max_edge_relative'] <= .1 and 0 <= h['max_edge_change_mm'] <= .5
                and 0 <= h['max_area_relative'] <= .15, 'shape')
    f = samples[1]
    require(f['shape']['degenerate_before'] == 4 and f['puff_self'][0] == 12658
            and f['bow_puff'][0] == 84 and f['contact_vertices'] == 8 and f['unique_contact'] == 4, 'frame 90')
    integer = q['before_after']
    require([(r['first'], r['last']) for r in integer] == [(i,i+8) for i in range(712,760,8)], 'endpoints')
    for i,r in enumerate(integer):
        for method in ('material','nearest','window'):
            old, new = r[method]['before'], r[method]['after']
            metric(old)
            metric(new)
            require(old['pairs'] == new['pairs'], 'changed denominator')
            if i > 0:
                require(new['over_1mm'] == 0, 'integer jump')
        require(r['window']['after']['pairs'] == q['common_thirteen'], 'window')
    x = integer[1]
    for method, n, count, maximum in [('material',31577,1047,2.431364685),('nearest',34753,1864,2.688806135)]:
        pre, post = x[method]['before'], x[method]['after']
        require((pre['pairs'],pre['over_1mm']) == (n,count) and isclose(pre['max_mm'],maximum,abs_tol=1e-8)
                and isclose(post['max_mm'],.954812979,abs_tol=1e-8), '90 to 91')
    c=x['old_nearest_classification']
    require(c['confirmed_high']+c['unconfirmed_high'] == 1864 and c['confirmed_high'] == 954
            and c['confirmed'] == 30053 and c['unlabelled_first_high'] <= c['unconfirmed_high'], 'classification')
    intervals=q['intervals']
    require([(r['start'],r['end']) for r in intervals] == list(zip(ticks,ticks[1:])), 'intervals')
    require([r['tracked']['over_1mm'] for r in intervals] == [93]+[0]*11, 'residual jumps')
    require([r['nearest']['over_1mm'] for r in intervals] == [180,0,1,1,0,19,20,17,17,0,0,0], 'nearest diagnostic')
    require([r['raw']['unresolved'] for r in intervals] == [0,47]+[0]*10, 'swept control')
    for i,r in enumerate(intervals):
        metric(r['tracked'])
        metric(r['nearest'])
        require(0 < r['covered_vertices'] <= r['tracked']['pairs'] <= min(s['unique_pre_cut'] for s in samples[i:i+2]), 'tracked')
        require(60817 <= r['stable_triangles'] <= 62169 < min(r['faces']), 'partial coverage')
        require(r['candidate']['unresolved'] == 0, 'sweep result')
        for name in ('raw','candidate'):
            u=r[name]
            require(0 <= u['depth'] <= 14 and 0 <= u['unresolved'] <= u['broad_pairs'] <= u['intervals'], 'sweep counters')
        if r['end']-r['start']==8:
            row=integer[(r['start']-712)//8]
            require(row['material']['after']==r['tracked'] and row['nearest']['after']==r['nearest'], 'endpoint consistency')
    require([r['tick'] for r in q['seam']] == [720,722,724,728], 'seam schedule')
    for r in q['seam']:
        s=samples[ticks.index(r['tick'])]
        require(r['repeated_side_and_direct'] is True and r['contact_direct'] == 0, 'repeat')
        require(r['contact_vertices'] == s['contact_vertices'] and r['direct_points'] <= r['zero_labels']
                and sum(r['zero_by_side']) == r['zero_labels'], 'seam partition')
        require(r['contact_zero_by_side'] == [0,1,3 if r['tick']<=722 else 0]
                and sum(r['contact_zero_by_side']) == s['contact_vertices']-s['unique_contact'], 'contact partition')


    z=q['bridge']
    require(z['verified_evaluations']==3 and z['interval_repeats']==2 and z['all_44_unchanged'] is True, 'bridge controls')
    require(z['self_pairs_changed']==z['other_pairs_changed']==z['unresolved']==0, 'bridge geometry')
    require(z['changed']==255 and z['violations']==[2,2,0] and z['slope']==.055, 'selected correction')
    h=z['quality']
    require(h['reversed']==h['violating_faces']==0 and h['degenerate_before']==h['degenerate_after']==4
            and 0<=h['max_area_relative']<=.15 and 0<=h['max_edge_relative']<=.1
            and 0<=h['max_edge_change_mm']<=.5, 'selected shape')
    trials=z['trials']
    require([r['method'] for r in trials]==['track']*8+['both']*8+['locked']*5, 'controls')
    for r in trials:
        require(r['geometry_ok']==(r['self_changes']==r['layer_changes']==r['bad']==r['gap_unresolved']==0), 'trial')
    feasible=[r for r in trials if r['geometry_ok'] and r['high_89_90']==[0,0]]
    require(len(feasible)==4 and min(r['changed'] for r in feasible)==z['changed'], 'selection')
    require(trials[-1]['self_changes']==6 and trials[8]['bad']==2, 'counterexamples')
    require([(s['start'],s['end']) for s in z['sweep']]==[(712,720),(720,722),(720,728)], 'bridge sweeps')
    for row,t,ref in zip(z['sweep'],('712','722','728'),(intervals[0],intervals[1],None)):
        require(row['candidate']['unresolved']==0 and 0<row['stable_triangles']<min(row['faces']), 'bridge scope')
        if ref:
            require(all(row[k]==ref[k] for k in ('faces','stable_triangles','covered_vertices','raw')), 'changed support')
        for k in ('tracked','nearest'):
            v=row[k]
            metric(v)
            require(v==z['motion'][t][k] and v['over_1mm']==0, 'bridge motion')
            base=ref[k] if ref else integer[1]['material' if k=='tracked' else k]['after']
            require(v['pairs']==base['pairs'], 'bridge denominator')
    require(isclose(z['motion']['712']['tracked']['max_mm'],.982156214,abs_tol=1e-8), 'early peak')
    require(isclose(z['motion']['728']['tracked']['max_mm'],.954812979,abs_tol=1e-8), 'late peak')
    require(z['motion']['722']['tracked']['max_mm'] > intervals[1]['tracked']['max_mm'], 'local tradeoff')


if __name__ == '__main__':
    q=json.loads(Path(__file__).with_name('results.json').read_text(encoding='utf-8'))
    check(q)
    cases=[(('promotion',),True),(('acceptance',),'PASS'),(('samples',1,'bow_new'),0),
           (('samples',1,'self_changed'),1),(('samples',3,'shape','max_area_relative'),.16),
           (('before_after',1,'material','after','pairs'),31084),(('samples',1,'unique_contact'),8),
           (('intervals',3,'end'),729),(('intervals',0,'tracked','over_1mm'),0),
           (('intervals',1,'candidate','unresolved'),1),(('intervals',6,'nearest','over_1mm'),0),
           (('seam',0,'contact_zero_by_side'),[0,0,4]),(('full_garment_sweep',),'PASS')]
    cases.extend([(('bridge','changed'),0),(('bridge','trials',8,'bad'),0),
                  (('bridge','sweep',1,'candidate','unresolved'),1),(('bridge','motion','712','tracked','max_mm'),.5)])
    for path,bad in cases:
        z=deepcopy(q)
        x=z
        for component in path[:-1]:
            x=x[component]
        x[path[-1]]=bad
        try:
            check(z)
        except ValueError:
            continue
        raise RuntimeError(f'mutation accepted {path}')
    print(f"PASS | aggregate checks, {len(cases)} rejected mutations, {motion.controls()} synthetic controls")
    print("Garment FAIL | cut faces and real inter-sample motion remain open | no model promotion")
