"""Reopen and exercise one independent model with the approved original two bench inputs."""
from pathlib import Path
import json,sys
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import BASE,PACKAGE,SPEC,PORTS,ORIGINS,MOUNTS,model,digest,load,write,evaluated,faces,world
from geometry_checks import topology,bvh,proper_hits

def check(key,run,cache):
    ref=load(BASE/'qa/unit_trials.json')[key];source=load(BASE/'src/component_geometry.json')[key]
    sys.path.insert(0,str(BASE/'src'))
    from benches import run_test
    from retest_saved import compare
    path=model(key);bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);sc=bpy.context.scene;sc.frame_set(1)
    assert not bpy.data.libraries and sc['component_id']==key and sc['source_v01_sha256']==ref['retest']['sha256']
    coll=bpy.data.collections[key+'_'+SPEC[key]['slug']]
    pins={ob.name:ob for ob in coll.all_objects if ob.type=='EMPTY'}
    assert set(pins)=={'PORT_'+p['id'] for p in PORTS[key]}
    err=0.
    for p in PORTS[key]:
        ob=pins['PORT_'+p['id']];assert [ob['peer'],ob['shared_connection'],ob['domain']]==[p['peer'],p['edge'],p['domain']]
        err=max(err,float(1000*np.linalg.norm(np.array(ob.matrix_world.translation)+ORIGINS[key]-p['point_m'])))
    assert err<.001
    obs=[ob for ob in coll.all_objects if ob.type=='MESH']
    table={};anims={};kinds={};problems=[]
    for ob in obs:
        v=evaluated(ob);f=faces(ob.data)
        assert len(f) and np.isfinite(v).all() and f.max()<len(v) and f.min()>=0 and ob.active_material and ob.get('role') and ob.get('source')
        t,wf=topology(v,f);tree=bvh(v,f);hits=proper_hits(v,f,tree,v,f,tree,same=wf)
        row=dict(vertices=len(v),faces=len(f),role=ob['role'],source=ob['source'],self_crossings=len(hits),duplicate=t['duplicate_geometric_faces'],
                 nonmanifold=t['welded']['nonmanifold'],winding=t['welded']['winding_conflicts'],loose=t['orphan_vertices'],zero=t['zero_area'],boundary=t['welded']['boundary'])
        table[ob.name]=row;kinds[ob.name]=ob.get('v02_feature','')
        if any(row[k] for k in ['self_crossings','duplicate','nonmanifold','winding','loose','zero']):problems.append([ob.name,row])
        if ob.data.shape_keys and ob.data.shape_keys.animation_data:anims[ob.name]=(ob,f,wf,v)
    traces={n:[] for n in anims};memo={n:{} for n in anims}
    for fr in (range(1,26) if anims else []):
        sc.frame_set(fr)
        for n,(ob,f,wf,vbase) in anims.items():
            v=evaluated(ob);finger=v.tobytes()
            if finger not in memo[n]:
                tree=bvh(v,f);count=len(proper_hits(v,f,tree,v,f,tree,same=wf));tri=v[f]-v.mean(0)
                signed=float(np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6e-6)
                area_min=float(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1).min())
                memo[n][finger]=[count,signed,float(np.linalg.norm(v-vbase,axis=1).max()*1000),area_min]
            row=memo[n][finger];assert np.isfinite(row).all() and row[-1]>0,(key,n,fr);traces[n].append(row[:3])
    for n,t in traces.items():
        if max(x[0] for x in t)>0:problems.append([n,'animated self intersection',max(x[0] for x in t)])
        assert t[-1][2]<.001,(key,n,t[-1])
    metrics={}
    for i,tag in enumerate(('single','retest')):
        metrics[tag]=run_test(key,source,PORTS[key],i)['metrics'];compare(metrics[tag],ref[tag]['metrics'],key+'.'+tag)
    report=dict(component=key,run=run,sha256=digest(path),meshes=table,ports=len(pins),max_port_error_mm=err,
                animation_columns=['strict_self_intersections','enclosed_signed_volume_mL_or_open_surface_integral','max_vertex_displacement_mm'],
                animations=traces,features={k:v for k,v in kinds.items() if v},original_compartment_fixtures=metrics,geometry_problems=problems)
    q=PACKAGE/'qa'/run;q.mkdir(exist_ok=True,parents=True)
    # Original benchmark uses some numpy scalars/tuples.
    (q/(key+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=1,default=lambda x:x.tolist(),allow_nan=False)+'\n')
    print('UNIT',key,len(obs),len(traces),'PROBLEMS',[(x[0],str(x[1])[:230]) for x in problems],flush=True)
    assert not problems,(key,'see per-object report')
if __name__=='__main__':check(*sys.argv[sys.argv.index('--')+1:])
