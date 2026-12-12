"""Sample one displacement-sharing pass on the native animated surfaces.
Arguments after --: character, check.so, output JSON, first frame, last frame, subdivisions.
"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import geo,xyz
from meshcheck import Engine,Mesh,controls

native, library, target, first, last, subdivisions=sys.argv[sys.argv.index('--')+1:]
first,last,subdivisions=map(int,(first,last,subdivisions))
assert first<=last and subdivisions>=1
engine=Engine(Path(library))
controls(engine)
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(Path(native).resolve())) as (src,dst):
    name=next(n for n in src.objects if n.startswith('M13 A04 '))
    wallname='M13 | Inner skin'
    dst.objects=[name,wallname]
sc=bpy.context.scene
for o in list(bpy.data.objects):
    sc.collection.objects.link(o)
sc.render.use_simplify=True
sc.render.simplify_subdivision=2
organ=bpy.data.objects[name]
# Contact can bring vertices close enough that the trailing native Weld merges them.
# Read both displacement fields before that operation, then run the same Weld on the trial.
def fitting_stage(label, keep, private_mesh=False):
    obj=organ.copy()
    obj.name='A04 test | '+label
    if private_mesh:
        obj.data=organ.data.copy()
    for modifier in list(obj.modifiers):
        if modifier.type not in keep:
            obj.modifiers.remove(modifier)
    sc.collection.objects.link(obj)
    return obj

assert [m.type for m in organ.modifiers]==['ARMATURE','NODES','WELD']
upstream=fitting_stage('posed before contact',{'ARMATURE'})
after_contact=fitting_stage('contact before weld',{'ARMATURE','NODES'})
trial=fitting_stage('same native weld',{'WELD'},True)
edge_from=edge_to=degree=None
result={}
for tick in range(first*subdivisions,last*subdivisions+1):
    fr,rem=divmod(tick,subdivisions)
    sc.frame_set(fr,subframe=rem/subdivisions)
    dg=bpy.context.evaluated_depsgraph_get()
    v,f,_=geo(organ,dg)
    before=xyz(upstream.evaluated_get(dg).data)
    pushed=xyz(after_contact.evaluated_get(dg).data)
    assert before.shape == pushed.shape == (len(trial.data.vertices),3)
    _,pre_weld_faces,_=geo(after_contact,dg)
    if edge_from is None:
        edges=np.vstack([pre_weld_faces[:,[0,1]],pre_weld_faces[:,[1,2]],pre_weld_faces[:,[2,0]]])
        edges=np.unique(np.sort(edges,axis=1),axis=0)
        a,b=edges[edges[:,0]!=edges[:,1]].T
        edge_from,edge_to=np.r_[a,b],np.r_[b,a]
        degree=np.bincount(edge_from,minlength=len(pushed))
        assert (degree>0).all()
    delta=pushed.astype('d')-before
    average=np.column_stack([np.bincount(edge_from,weights=delta[edge_to,k],minlength=len(pushed))/degree for k in range(3)])
    shared=np.ascontiguousarray(before+.5*(delta+average),'f')
    w,g,_=geo(bpy.data.objects[wallname],dg)
    wall=Mesh(engine,w,g)
    def welded(local_vertices):
        trial.data.vertices.foreach_set('co',np.ascontiguousarray(local_vertices,'f').ravel())
        trial.data.update()
        bpy.context.view_layer.update()
        tv,tf,_=geo(trial)
        return tv,tf
    check_v,check_f=welded(pushed)
    assert np.array_equal(check_f,f) and np.array_equal(check_v,v),('native weld control',tick)
    smooth_v,smooth_f=welded(shared)
    original_cross=engine.check(Mesh(engine,v,f),wall)
    trial_cross=engine.check(Mesh(engine,smooth_v,smooth_f),wall)
    sample=f'{tick/subdivisions:.2f}'
    result[sample]={'published_fit_wall_pairs':original_cross,'one_pass_wall_pairs':trial_cross,'native_weld_control_matches':True}
    print(sample,original_cross,trial_cross,flush=True)
Path(target).write_text(json.dumps(dict(first=first,last=last,subdivisions=subdivisions,
                                       metric='transverse triangle pairs with the inner wall',samples=result),indent=1)+'\n')
