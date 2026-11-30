"""Full repeat, benchmark replay and actual visible geometry for the eight-view atlas."""
import sys
from pathlib import Path
import numpy as np,bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from fittings import reg,file,asset,HOST,SPEC,MOUNTS,PORTS,faces,world,flags,broken,digest,load,write
from common import meshpoints
from benches import run_test
from retest_saved import compare
from geometry_checks import self_test
def run(out):
    out.mkdir(parents=True,exist_ok=True);self_test();rows={};idx={};raw=load(ROOT.parent/'v01/src/component_geometry.json');ref=load(ROOT.parent/'v01/qa/unit_trials.json')
    for k,r in sorted(reg().items()):
        p=asset(k);bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);sc=bpy.context.scene;assert sc['component_id']==k and not bpy.data.libraries
        sc.frame_set(1);dg=bpy.context.evaluated_depsgraph_get();details={};store={};parts=[]
        for obj in sc.objects:
            if obj.type!='MESH':continue
            o=obj.evaluated_get(dg);me=o.to_mesh()
            try:
                v=world(meshpoints(me),np.array(o.matrix_world));f=faces(me);assert len(f) and np.isfinite(v).all();counts,_=flags(v,f);assert not broken(counts),(k,obj.name,counts)
                details[obj.name]=dict(triangles=len(f),**counts)
                if file(k).is_file() and not(obj.hide_render or obj.get('v04_reference') or obj.get('role') in ('inner_reference','atlas_reference','working_lumen','measurement')):
                    i=len(parts);store['v'+str(i)]=(world(v,MOUNTS[HOST.get(k,k)]['rest'])*1000).astype('f4');store['f'+str(i)]=f
                    color=list(obj.active_material.diffuse_color[:3]) if obj.active_material else [.5,.35,.27]
                    parts.append(dict(index=i,name=obj.name,role=obj.get('role',''),rgb=color))
            finally:o.to_mesh_clear()
        if k in SPEC:
            for i,phase in enumerate(('single','retest')):compare(run_test(k,raw[k],PORTS[k],i)['metrics'],ref[k][phase]['metrics'],k+phase)
        if store:np.savez(out/(k+'.npz'),**store);idx[k]=dict(name=r['name'],meshes=parts)
        rows[k]=dict(model=p.relative_to(ROOT.parent).as_posix(),sha256=digest(p),meshes=details,triangles=sum(x['triangles'] for x in details.values()),legacy_benches=2 if k in SPEC else 0)
    assert len(rows)==104 and len(idx)==32;write(ROOT/'qa/inventory.json',rows);write(out/'index.json',idx)
if __name__=='__main__':run(Path(sys.argv[-1]))
