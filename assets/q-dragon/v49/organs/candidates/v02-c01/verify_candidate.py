"""Audit a reopened native right-lung candidate against v01. Arguments: audit workspace, candidate, result JSON."""
from pathlib import Path
import hashlib
import json
import sys

import bpy
import numpy as np

here = Path(__file__).resolve().parent
for folder in (here / 'checks', here.parent / 'checks'):
    if folder.is_dir():
        sys.path.insert(0, str(folder))
from geometry_checks import proper_hits, bvh, topology
from scan_components import wpoints, indices
from scan_pairs import Surface, select, checked_lung_sources, transformed


def main():
    args = [Path(x).resolve() for x in sys.argv[sys.argv.index('--') + 1:]]
    audit, candidate, result_path = args[:3]
    evidence, cache = audit / 'evidence', audit / 'cache'
    release = args[3] if len(args) > 3 else audit / 'input/Q_Dragon_v49_Organs_v01'
    read = lambda filepath: json.loads(filepath.read_text())
    poses = read(cache / 'pose_matrices.json')
    base_screens = read(evidence / 'cross_component.json')
    focused = read(evidence / 'focused_contacts.json')['poses']
    original_files = {}
    for item in sorted(evidence.glob('[A-Z][0-9][0-9].json')):
        row = read(item)
        original_files[row['id']] = row
    all_origins = read(release / 'src/origins.json')
    interfaces = read(release / 'src/interfaces.json')['A03']
    bpm = read(release / 'qa/unit_trials.json')['A03']
    sources = original_files['A03']['objects']
    selected = [o for o in sources if select('A03', o)]
    checked_lung_sources('A03', sources)
    bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
    scene = bpy.context.scene
    scene.frame_set(1)
    objects = {o.name:o for o in scene.objects if o.type=='MESH'}
    assert scene['component_id']=='A03' and len(bpy.data.libraries)==0
    assert set(objects)=={o['name'] for o in sources}
    checked_lung_sources('A03',[{'name':o.name,'source':o['source']} for o in objects.values()])
    pins = {o.name:o for o in scene.objects if o.type=='EMPTY'}
    assert set(pins)=={'PORT_'+p['id'] for p in interfaces}
    port_errors = []
    for p in interfaces:
        pin=pins['PORT_'+p['id']]
        assert (pin['peer'],pin['shared_connection'],pin['domain'])==(p['peer'],p['edge'],p['domain'])
        error=np.linalg.norm(np.array(pin.matrix_world.translation)+np.array(all_origins['A03'])-p['point_m'])*1000
        port_errors.append(float(error))
    poses3=('rest','sit','knee_bend_120')
    load_evidence = lambda k: np.load(cache / (k+'.npz'))
    def surface_from(k,desc,lookup,pose):
        verts=[];faces=[];off=0
        for row in desc:
            v,f=lookup[row['index']]
            verts.append(transformed(v,np.array(poses[pose][k])));faces.append(f+off);off+=len(v)
        return Surface(np.vstack(verts),np.vstack(faces))
    caches={}
    def frozen(k,pose,frame):
        key=(k,pose,frame)
        if key in caches:return caches[key]
        eligible=[o for o in original_files[k]['objects'] if select(k,o)]
        with load_evidence(k) as data:
            lookup={}
            for o in eligible:
                i=o['index'];s=str(i)
                pole='p'+s if frame==13 and 'p'+s in data else 'v'+s
                lookup[i]=(data[pole].astype(float),data['f'+s])
        ret=surface_from(k,eligible,lookup,pose)
        if k in ('A01','A10'):caches[key]=ret
        return ret
    def crosscount(a,b):
        h=a.compare(b)
        return 0 if h is None else len(h)
    startdata={}
    with load_evidence('A03') as data:
        for o in sources:
            i=o['index'];s=str(i);f0=data['f'+s]
            assert np.array_equal(indices(objects[o['name']].data),f0)
            assert objects[o['name']]['source']==o['source'] and objects[o['name']]['role']==o['role']
            assert objects[o['name']].active_material.name==o['material']
            v0=data['v'+s].astype(float)
            wf=np.unique(v0,axis=0,return_inverse=True)[1].ravel()[f0]
            startdata[i]=(v0,f0,wf)
    mount=np.array(poses['rest']['A03'])[:3,:3]
    peak=0.;nchanged=0;rest_mismatches=[];self_changed={};key_list=[]
    candidates={'rest':[],'sit':[],'knee_bend_120':[]};neighbor_reports={};ext={}
    refbase={};running_self={};refselected=[o['index'] for o in selected]
    for frame in range(1,26):
        scene.frame_set(frame);new={}
        for o in sources:
            i=o['index'];ob=objects[o['name']];v0,f,wf=startdata[i]
            v=wpoints(ob);assert np.isfinite(v).all();new[i]=(v,f)
            if frame in (1,13,25):
                assert np.isfinite(v).all()
            if frame==1:
                assert [key.name for key in ob.data.shape_keys.key_blocks]==o['shape_keys']
                te,_=topology(v,f)
                for field in ('orphan_vertices','zero_area','duplicate_geometric_faces','welded'):
                    if te[field]!=o[field]:rest_mismatches.append([o['name'],field,te[field],o[field]])
                nchanged += int((np.linalg.norm((v-v0)@mount.T,axis=1)>1e-8).sum())
                base_tree=bvh(v0,f);old=proper_hits(v0,f,base_tree,v0,f,base_tree,same=wf)
                refbase[i]=set(map(tuple,old.tolist()))
            t=bvh(v,f);hits=proper_hits(v,f,t,v,f,t,same=wf)
            found=set(map(tuple,hits.tolist()))
            running_self.setdefault(o['name'],[]).append([len(found),len(found-refbase[i]),len(refbase[i]-found)])
        with np.load(cache/f'motion_A03_{frame:02}.npz') as original:
            d=[];original_lookup={}
            for i in refselected:
                original_lookup[i]=(original['v'+str(i)].astype(float),startdata[i][1])
                delta=(new[i][0]-original_lookup[i][0])@mount.T
                d.append(float(np.linalg.norm(delta,axis=1).max()*1000))
            peak=max(peak,*d)
        for pose in poses3:
            s=surface_from('A03',selected,new,pose)
            heart=frozen('A01',pose,1);pleura=frozen('A10',pose,1)
            baseline=surface_from('A03',selected,original_lookup,pose)
            old_heart=crosscount(baseline,heart)
            old_pleura=crosscount(baseline,pleura)
            if pose in focused:
                assert old_heart==focused[pose]['A01-A03'][frame-1]['count']
                assert old_pleura==focused[pose]['A03-A10'][frame-1]['count']
            candidates[pose].append(dict(frame=frame,heart=crosscount(s,heart),outer_pleura=crosscount(s,pleura),
                                         original_heart=old_heart,original_outer_pleura=old_pleura))
            case={('rest',1):'rest_01',('sit',1):'sit_01',('knee_bend_120',1):'knee120_01',('rest',13):'rest_13'}.get((pose,frame))
            if not case:continue
            old=base_screens[case]['strict_crossing_pairs'];before={};after={}
            for k in original_files:
                if k=='A03':continue
                pair='-'.join(sorted(('A03',k)))
                if pair in old:before[k]=old[pair]['n']
                n=crosscount(s,frozen(k,pose,frame))
                if n:after[k]=n
            neighbor_reports[case]={'before':before,'after':after,'new_neighbors':sorted(set(after)-set(before)),'cleared_neighbors':sorted(set(before)-set(after))}
            with np.load(cache/('skin_'+pose+'.npz')) as data:
                ext[case]={key:crosscount(s,Surface(data['v'+key].astype(float),data['f'+key])) for key in ('body','head')}
    for name,seq in running_self.items():
        if any(a[1] or a[2] for a in seq):self_changed[name]=seq
    assert all(len(v)==25 for v in candidates.values())
    assert all(r['heart']==0 for trace in candidates.values() for r in trace)
    assert all(not v['new_neighbors'] for v in neighbor_reports.values())
    assert all(all(n == 0 for n in d.values()) for d in ext.values())
    assert not rest_mismatches and max(port_errors) < .001
    assert all(row[1] == 0 for trace in self_changed.values() for row in trace)
    # Replay the published finite-compartment bench; it is deliberately separate from the fit mesh.
    sys.path.insert(0,str(release/'src'))
    from benches import run_test
    from retest_saved import compare
    geom=read(release/'src/component_geometry.json')['A03']
    for v,key in [(0,'single'),(1,'retest')]:
        compare(run_test('A03',geom,interfaces,v)['metrics'],bpm[key]['metrics'],'A03.'+key)
    summary=dict(source_sha256=original_files['A03']['sha256'],candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),
       named_meshes=len(objects),admitted_right_lung_segments=len(selected),ports=len(pins),max_port_error_mm=max(port_errors),
       changed_mesh_vertices_frame1=nchanged,peak_sampled_segment_vertex_displacement_mm=peak,topology_metric_changes=rest_mismatches,
       self_crossings_vs_baseline_changes=self_changed,framewise_crossings=candidates,global_neighbor_screen=neighbor_reports,
       exterior_crossings=ext,source_compartment_benches_replayed=['single','retest'],review_status='candidate-only')
    result_path.write_text(json.dumps(summary,ensure_ascii=False,indent=1)+'\n')
    print('FIT',[(p,sum(r['heart']>0 for r in values),sum(r['outer_pleura']>0 for r in values)) for p,values in candidates.items()])
    print('GLOBAL',[(k,v['new_neighbors'],v['cleared_neighbors']) for k,v in neighbor_reports.items()])
    print('SELF',[(k,max(x[1] for x in seq),max(x[2] for x in seq)) for k,seq in self_changed.items()])
    print('TOPOLOGY',rest_mismatches,'MAX_MM',peak,'POINTS',nchanged,'PORT_ERR_MM',max(port_errors),'SKIN',ext)


if __name__=='__main__':
    main()
