"""Read-only instrumentation of both A04 branches in the v14 pressure fixture.
Usage: python3.13 capture.py V14_DIR EXPERIMENT_DIR normal|parked
Each invocation opens the original scene and replays frames 97 to 195.
"""
import sys
from pathlib import Path
import numpy as np
import json
root,lab=map(lambda s:Path(s).resolve(),sys.argv[1:3])
mode=sys.argv[3]
sys.path.insert(0,str(root/'a04'))
from audit import bpy, geo, Check, WALL, save, digest
from build_fixture import PROBE, CONTROL, FIXTURE
from checkpoint import sha

def observe(group):
    # Attach named point attributes ahead of the last Set Position, in memory.
    # Only the geometry wire changes. All original offset, state and input wires stay.
    n=group.nodes
    dest=n['Set Position'].inputs['Geometry']
    prev=dest.links[0].from_socket
    assert prev.node.name=='Group Input'
    capture=group.nodes.new('GeometryNodeCaptureAttribute')
    capture.domain='POINT'
    group.links.new(prev,capture.inputs['Geometry'])
    prev=capture.outputs['Geometry']
    for key,name,port in [('goal','Switch.001','Output'),('history','Sample Index.001','Value'),
                          ('recovered','Vector Math.015','Vector'),('guard','Switch.003','Output'),
                          ('raw','Vector Math.022','Vector'),('shared','Vector Math.025','Vector'),
                          ('closest','Geometry Proximity','Position'),('normal','Vector Math','Vector'),
                          ('closest2','Geometry Proximity.001','Position'),('normal2','Vector Math.017','Vector'),
                          ('signed','Math.002','Value'),('signed2','Math.022','Value'),
                          ('grid','Sample Grid','Value'),('grid2','Sample Grid.001','Value')]:
        prop=group.nodes.new('GeometryNodeStoreNamedAttribute')
        field=n[name].outputs[port]
        prop.data_type={'VECTOR':'FLOAT_VECTOR','VALUE':'FLOAT'}[field.type]
        prop.domain='POINT'
        prop.inputs['Name'].default_value='dbg_'+key
        group.links.new(prev,prop.inputs['Geometry'])
        capture.capture_items.new('VECTOR' if field.type=='VECTOR' else 'FLOAT',key)
        group.links.new(field,capture.inputs[key])
        group.links.new(capture.outputs[key],prop.inputs['Value'])
        prev=prop.outputs['Geometry']
    group.links.new(prev,dest)

def attributes(o,dg):
    ev=o.evaluated_get(dg)
    m=ev.data
    out={}
    for x in m.attributes:
        if not (x.name.startswith('dbg_') or x.name=='q49_unconstrained'):
            continue
        vec=x.data_type=='FLOAT_VECTOR'
        assert x.domain=='POINT'
        v=np.empty(len(m.vertices)*(3 if vec else 1),'f')
        x.data.foreach_get('vector' if vec else 'value',v)
        key=x.name[4:] if x.name.startswith('dbg_') else 'pre'
        out[key]=v.reshape(-1,3) if vec else v
    assert len(out)==15, list(out)
    mat=np.array(ev.matrix_world)
    co=np.empty(len(m.vertices)*3,'f')
    m.vertices.foreach_get('co',co)
    out['co']=co.reshape(-1,3)
    out['matrix']=mat
    assert np.max(np.abs(out['co']-(out['pre']+out['shared'])))<2.e-7
    return out

def run():
    work=lab/mode
    work.mkdir(parents=True,exist_ok=True)
    fixture=root/FIXTURE
    orig=json.loads((root/'a04/results/extended.json').read_text())
    assert sha(fixture)==orig['input_sha256']
    assert bpy.app.version[:3]==(5,2,3)
    bpy.ops.wm.open_mainfile(filepath=str(fixture),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    trial=next(o for o in sc.objects if o.get('component_id')=='A04')
    probe,ref,wall=[sc.objects[k] for k in (PROBE,CONTROL,WALL)]
    assert (sc.frame_start,sc.frame_end)==(97,147)
    sc.frame_end=195
    for o in (trial,ref,probe,wall):
        o.hide_set(False)
    if mode=='parked':
        probe.animation_data_clear()
        probe.location.y=.8187999725341797
    else:
        assert mode=='normal'
    assert trial.modifiers[2].node_group==ref.modifiers[1].node_group
    group=next(n.node_tree for n in trial.modifiers[2].node_group.nodes if n.type=='GROUP')
    observe(group)
    ck=Check(lab)
    rows=[]
    detail=[]
    for fr in range(97,196):
        sc.frame_set(fr)
        dg=bpy.context.evaluated_depsgraph_get()
        pad=geo(probe,dg)
        w=geo(wall,dg)
        tip=float(pad[0][:,1].min()*1000)
        row=dict(frame=fr,probe_y_min_mm=tip)
        if fr==97:
            rest=geo(ref,dg)
            assert digest(*rest)==orig['initial_geometry_sha256']
            np.savez(work/'topology.npz',faces=rest[1],materials=rest[2],rest=rest[0])
            fixed=ck.mesh(rest)
        if mode=='normal':
            ck.wall(w)
            if fr==97:
                still=ck.tree
            row['fixed_shape_cross']=ck.e.check(fixed,ck.surface)
            if fr==108:
                center=.5*(pad[0].min(0)+pad[0].max(0))
                hit=still.ray_cast((center[0],.8,center[2]),(0,-1,0))[0]
                row['fixture_overlaps_original_skin']=bool(pad[0][:,1].min()<hit.y<pad[0][:,1].max())
                row['probe_center_mm']=(center*1000).tolist()
        else:
            assert tip==orig['frames'][0]['probe_y_min_mm'],tip
        diag=dict(frame=fr,wall=digest(*w),probe=digest(*pad))
        take=(fr in (97,108,114,119,120,133,147,159,162,169,171,177,195) or
              (mode=='normal' and 138<=fr<=180))
        if take and mode=='normal':
            np.savez(work/f'wall_{fr}.npz',v=w[0],f=w[1])
        for tag,o in [('contact_only',ref),('distributed',trial)]:
            v,f,mi=geo(o,dg)
            assert np.array_equal(f,rest[1]) and np.array_equal(mi,rest[2])
            delta=(v.astype('d')-rest[0])*1000
            dist=np.linalg.norm(delta,axis=1)
            rec=dict(peak_mm=float(dist.max()),delta_y_min_mm=float(delta[:,1].min()))
            if mode=='normal':
                m=ck.mesh((v,f))
                rec.update(ck.boundary(m))
                if 'folds' in orig['frames'][fr-97][tag]:
                    rec['folds']=ck.folds(m)[0]
            row[tag]=rec
            diag[tag]=dict(peak_vertex=int(dist.argmax()),vertex_sha256=digest(v))
            if take:
                data=attributes(o,dg)
                np.savez(work/f'{tag}_{fr}.npz',**data,world=v)
        rows.append(row)
        detail.append(diag)
        save(work/'replay.json',dict(input_sha256=orig['input_sha256'],
             initial_geometry_sha256=orig['initial_geometry_sha256'],frames=rows))
        save(work/'audit.json',dict(mode=mode,frames=detail))
        match=mode!='normal' or row==orig['frames'][fr-97]
        print(mode,fr,match,row['distributed']['peak_mm'],diag['distributed']['peak_vertex'],flush=True)
        if not match:
            print('mismatch',row,orig['frames'][fr-97],flush=True)
            raise ValueError('different from original')
    if mode=='normal':
        assert json.loads((work/'replay.json').read_text())==orig
    print('COMPLETE',mode,flush=True)

if __name__=='__main__':
    run()
