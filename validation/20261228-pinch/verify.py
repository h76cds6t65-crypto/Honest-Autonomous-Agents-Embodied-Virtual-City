# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Check the public summary and reject scope drift. Does not run Blender."""
import json
from copy import deepcopy
from pathlib import Path

def require(condition, name):
    if not condition:
        raise ValueError(name)

def check(z):
    t=z['tolerance_mm']
    m=z['motion']
    a=z['correction']
    s=z['static_screen']
    f=z['frame33']
    require(z['geometry']=='PASS_WITH_SCOPE' and not z['adopted'] and not z['phase_one_complete'], 'scope')
    require(all(z[k]=='NOT_RUN' for k in ('lift','continuous_collision','dynamics','force_feedback')), 'unsupported')
    require(t==.01 and z['fps']==30 and not z['socket']['welded'] and z['socket']['min_cover_mm']>0, 'fixture')
    require((m['hold'],m['slide'],m['second_hold'])==([30,36],[36,42],[42,46]),'timeline')
    require(m['integer_frames']==77 and m['replay_meshes']==77*6 and m['retracted'], 'replay')
    require(m['fractional_samples']==(47-29)*3+6*12 and m['two_sided']==17+16*3+6*12, 'sampling')
    for part in ('index_mm','thumb_mm'):
        low,high=m[part]
        require(0<low<=high<=t, part)
    for field in ('radial_deg','gap_direction_deg'):
        low,high=m[field]
        require(150<low<=high<=180, field)
    require(10<m['span_mm'][0]<=m['span_mm'][1]<12 and min(m['cup_witness_displacement_mm'])>2,'sides')
    require(m['body_cup_pairs']==m['body_slab_triangles']==m['inter_distal']==0, 'crossings')
    require(min(m['min_hand_wall_mm'],m['min_other_hand_handle_mm'])>t, 'other surfaces')
    require(a['paired_quarters']==54 and a['slide_quarters']==a['misses_before']==m['additional_slide_quarters']==18, 'matched samples')
    require(a['crossing_pair_sum_before']==118 and a['crossing_pair_sum_after']==a['misses_after']==0, 'correction')
    require(a['excessive_close_pairs']==80 and min(a['under_close_gaps_mm'])>t, 'controls')
    require(f['avatar_meshes']==82 and f['slab_triangles']==0 and f['sleeve_tests']==44,'scene')
    require(f['sleeve_pairs']==dict(body=195,self=48284,between=6034) and f['clothing']=='FAIL','sleeve')
    require(f['hand_nail_skin_pairs']==1768 and f['hand_same_component']==0 and min(m['local_self_range'])>0, 'nails')
    require(s['equilibrium']=='FAIL' and 36<s['moment_per_weight_mm'][0]<=s['moment_per_weight_mm'][1]<37,'moment')
    require(s['min_horizontal_shift_mm']>=s['moment_per_weight_mm'][0], 'arm length')

if __name__=='__main__':
    src=json.loads(Path(__file__).with_name('results.json').read_text())
    check(src)
    cases=[('motion','index_mm',[0.,.005]),('motion','thumb_mm',[.001,.011]),
           ('motion','radial_deg',[60,65]),('motion','two_sided',17),
           ('motion','replay_meshes',461),('correction','crossing_pair_sum_before',0),
           ('correction','misses_after',1),('frame33','clothing','PASS'),
           ('static_screen','equilibrium','PASS'),('','lift','PASS')]
    for group,k,v in cases:
        z=deepcopy(src)
        (z[group] if group else z)[k]=v
        try:
            check(z)
        except ValueError:
            continue
        raise AssertionError(k)
    print('PASS | public summary + 10 negative controls | two-point lift equilibrium FAIL | clothing FAIL')
