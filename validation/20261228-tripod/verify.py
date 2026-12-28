# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Public scope, control and reduced vertical regression. No private geometry required."""
from pathlib import Path
from copy import deepcopy
import json
from vertical import run

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def check(z):
    require(z['evidence']=='VERIFIED_OFFLINE' and z['phase']==1 and not z['phase_complete'] and not z['adopted'], 'phase')
    require(z['geometry']==z['vertical']=='PASS_WITH_SCOPE' and z['clothes']=='FAIL','scope')
    require(all(z[key]=='NOT_RUN' for key in ('continuous','free_body','biological_sensation','resident')), 'unsupported claim')
    require(z['gap_tol_mm']==.01 and z['tracking_mm']==.004 and z['fps']==30, 'thresholds')
    require(z['assumed']==dict(mass_g=180.,mu=.6,cap_N=15.,g=9.81,design_mu=.5),'assumptions')
    require(z['approach_pairs']==[30,0] and z['root_self']==[116,90,48,6,0,0], 'controls')
    require(z['curves']==13 and z['changed_half']==48, 'curve edit')
    for k in ('A','B'):
        m=z[k]
        require(m['samples']==261 and m['replay']==261*7, 'replay')
        require(m['three_in_band']==m['equilibrium_possible']==139, 'tripod')
        require(len(m['gap_mm'])==3 and all(0<lo<=hi<=.01 for lo,hi in m['gap_mm'].values()), 'band')
        require(m['skin_cup']==m['skin_desk']==m['between_digits']==m['local_skin_self']==0 and m['trim_cup_desk']==[0,0], 'penetration')
        require(m['nail_skin'][0]>0 and m['other_min_mm']>.01 and m['wall_min_mm']>.01 and min(m['release_mm'])>.01,'defects and release')
        require(11.999<m['hold_mm'][0]<=m['peak_height_mm']<12.001 and m['end_height_mm']==m['floor_min_mm']==0., 'clearance')
        require(m['integer_error_mm']<.004 and m['max_ratio']<=.6, 'integer and friction')
    require(z['A']['half_error_mm']>.004>z['B']['half_error_mm']>=0.,'interpolation')
    require(all(q['whole_triangles']==0 and min(q['clipped_mm2'])>0 for q in z['near_area_single_facet'].values()), 'patch scope')
    t=z['forces']
    require(0<t['ratio']<=.5+1e-8 and max(t['peak_N'])<=15 and abs(t['residual_J'])<1.e-9,'force')
    e=t['errors_mm']
    require(.004>e[0]>e[1]>e[2]>=0 and not t['static_possible_outer']['0.3'], 'step refinement')
    require(t['rejected']=={'two_fingers':'no equilibrium','weak':'normal cap','low_friction':'friction or unilateral failure','extra_mass':'lost registration over 4 um'},'loss controls')
    for hz in (240,480,960):
        for g in (180,181,182):
            for feedback in (False,True):
                case=z['responses'][f'{g}g_{hz}_'+('pd' if feedback else 'open')]
                res,top,err,last=run(g,feedback,hz)
                ok=g==180 or (g==181 and feedback)
                require(case['result']==res==('vertical only' if ok else 'registration'), 'contact outcome')
                if ok:
                    require(abs(case['max_error_mm']-err)<1e-7 and err<=.004 and abs(top-case['peak_mm'])<1e-7, 'vertical replay')
                    require(last==case['end_mm']==0 and case['peak_normal_N']<=15 and abs(case['energy_error_J'])<1e-9,'return')
    require(z['responses']['low_mu']['result']=='friction','low friction')
    f=z['frame51']
    require(f['meshes']==82 and f['slab_triangles']==0 and f['comparisons']==44 and f['totals']==dict(body=194,self=48177,between=6052),'garment')
    a,b=f['layers']['before'],f['layers']['xpbd']
    require(a['inter']>b['inter']>0 and a['intra']<b['intra'] and b['max_edge_change']>.5,'layer regression')
    s=f['split']
    require(s['geometry_equal'] and s['self_before']==s['self_after']>0 and f['overfull_before']>s['overfull']==0,'topology')

if __name__=='__main__':
    z=json.loads(Path(__file__).with_name('results.json').read_text())
    check(z)
    controls=[('adopted',True),('phase_complete',True),('clothes','PASS'),('free_body','PASS'),
              ('B.replay',1826),('B.half_error_mm',.01),('A.half_error_mm',0),('B.skin_cup',1),
              ('B.three_in_band',138),('B.end_height_mm',.1),('responses.182g_240_pd.result','vertical only'),
              ('frame51.layers.xpbd.inter',0),('forces.ratio',.7)]
    for path,bad in controls:
        value=deepcopy(z)
        obj=value
        for key in path.split('.')[:-1]:
            obj=obj[key]
        obj[path.split('.')[-1]]=bad
        try:
            check(value)
        except ValueError:
            continue
        raise RuntimeError('unsupported mutation accepted '+path)
    print('PASS_WITH_SCOPE | 18 reduced vertical replays |',len(controls),'mutations rejected | clothing FAIL')
