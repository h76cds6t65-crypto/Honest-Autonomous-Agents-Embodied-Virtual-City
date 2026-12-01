"""Write the release report after checking every recorded part and frame against independent geometry."""
import hashlib,json,sys
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];QA=ROOT/'qa'
def read(p):return json.loads(p.read_text())
def write(p,v):p.write_text(json.dumps(v,indent=1,ensure_ascii=False)+'\n')
def main(cache):
    static_keys='stand arms_up sit squat forward knee120 twist_L twist_R lateral stride_L head_wings_tail stride_R half_sit half_squat half_forward half_arms_up'.split()
    moving_keys=[f'frame_{j:02}' for j in range(1,14)]
    inventory=read(ROOT.parent/'v05/qa/inventory.json')
    original=read(cache/'poses/original.json')
    native=read(cache/'poses/native_surface.json')
    readback=read(QA/'portable_readback.json')
    files=read(cache/'poses/libraries.json')
    assert files==readback['libraries']==read(cache/'motion/libraries.json')
    assert all(files[e['model']]==e['sha256'] for e in inventory.values())
    assert len(inventory)==104 and all(x['available'] for x in readback['images'])
    extents=[];anchors=[];native_deviation=[];group_cases={}
    for group,keys in [('poses',static_keys),('motion',moving_keys)]:
        cases=[read(cache/group/(key+'.json')) for key in keys]
        for row in cases:
            assert set(row['parts'])==set(inventory)
            assert not any(row['wall_edges'].values()),(row['case'],row['wall_edges'])
            assert row['wall_in_outer']['pairs']==row['wall_in_outer']['outside_islands']==0
            for obj,r in row['parts'].items():
                assert not r.get('pairs') and not r.get('outside_islands'),(row['case'],obj,r)
                if r['policy']=='dermal_pore':
                    extents.append(r['contact_extent_mm']);anchors.append(r['center_to_skin_mm'])
                    assert r['contact_extent_mm']<.28 and r['center_to_skin_mm']<.005
                if r['policy']=='native_surface':
                    native_deviation.append(r['native_delta_mm']);assert r['native_delta_mm']<.001
            if group=='poses':assert row['rig_sha256']==original[row['case']],row['case']
        write(QA/(group+'.json'),cases);group_cases[group]=cases
    assert set(native)=={'stand','arms_up','sit','squat','forward'}
    for key,organs in native.items():
        assert len([x for x in organs if x!='regional_thickness'])==9
        for obj,r in organs.items():
            if obj!='regional_thickness':assert not r['pairs'] and not r['outside_islands'],(key,obj,r)
    write(QA/'native_surface.json',native)
    traces={k:read(cache/'pressure'/(k+'.json')) for k in ['C01','A01','E09']};stats={}
    for k,rows in traces.items():
        assert [r['frame'] for r in rows]==list(range(1,41))
        held,first,last=rows[9],rows[11],rows[-1]
        assert all(r['pairs']==0 and r['outside_islands']==0 for r in rows)
        assert rows[0]['max_mm']==0 and held['response_bypassed']['pairs']>0
        assert all(abs(rows[f-1]['max_mm']-held['max_mm'])<.01 for f in range(6,12))
        assert held['max_mm']>first['max_mm']>last['max_mm'] and last['max_mm']<.02
        assert all(after['max_mm']<=before['max_mm']+.000001 for before,after in zip(rows[11:],rows[12:]))
        stats[k]=dict(hold_max_mm=held['max_mm'],hold_span_shortening_mm=held['span_shortening_mm'],
            release_first_max_mm=first['max_mm'],last_max_mm=last['max_mm'],unconstrained_crossing_pairs=held['response_bypassed']['pairs'])
    write(QA/'pressure.json',traces)
    stand=group_cases['poses'][0];allrows=group_cases['poses']+group_cases['motion']
    summarize=lambda data,n:[min(row['gap_mm_p01_p50_p99'][n] for row in data),max(row['gap_mm_p01_p50_p99'][n] for row in data)]
    summary=dict(blender=readback['blender'],model_sha256=readback['model_sha256'],upstream_v05='59bb3971807f8b8dbb7b33dfb291ca7a356e09aa',
        contact_baseline='2a02c9bd9e9d98ee10c6e0aa222a85e78f709691',components=104,dependencies=len(files),
        policy_counts=dict(Counter(r['policy'] for r in stand['parts'].values())),static_poses=len(static_keys),motion_frames=len(moving_keys),
        component_cases=len(allrows)*104,interior_crossing_pairs=0,outside_islands=0,wall_exterior_crossing_pairs=0,
        native_character_meshes_checked=21,same_native_digests=len(original),pore_contact_max_mm=max(extents),pore_anchor_error_max_mm=max(anchors),
        native_surface_delta_max_mm=max(native_deviation),wall_depth_nominal_mm=2,sdf_voxel_mm=1.5,wall_gap_samples_per_case=3000,
        stand_p01_median_p99_mm=stand['gap_mm_p01_p50_p99'],median_range_mm=summarize(allrows,1),regional_thickness=native['stand']['regional_thickness'],
        direct_native_torso_cases=5*9,pressure_frames_per_part=40,pressure=stats,scope='External containment in the specified sampled poses and pressure fixtures. No soft tissue material calibration, mutual organ contact, volume conservation or continuous-time proof.')
    write(QA/'release.json',summary)
    print(json.dumps(summary,ensure_ascii=False,indent=1))
if __name__=='__main__':main(Path(sys.argv[1]))
