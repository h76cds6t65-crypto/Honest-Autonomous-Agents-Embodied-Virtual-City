# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Blender 5.2.3, factory startup, --disable-autoexec. No writes to input files."""
import json, resource, sys, time
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector
from mathutils.kdtree import KDTree

def require(test,message):
    if not test: raise ValueError(message)

def xyz(raw):
    return np.asarray(raw).reshape(-1,3)[:,[0,2,1]]*[1,-1,1]

def canon(face):
    a,b,c=map(int,face)
    return min((a,b,c),(b,c,a),(c,a,b))

def vertices(o):
    return np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices])

def evaluate(folder,kind,r):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    start=time.perf_counter()
    file=str(folder/('foot.'+kind))
    if kind=='glb': bpy.ops.import_scene.gltf(filepath=file,import_pack_images=False)
    else: bpy.ops.wm.obj_import(filepath=file,forward_axis='NEGATIVE_Z',up_axis='Y')
    elapsed=(time.perf_counter()-start)*1000
    obs=[o for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.vertices)==len(r['parts'])]
    require(len(obs)==1,'mesh missing or ambiguous')
    obj=obs[0]
    v=vertices(obj)
    expected=xyz(r['vertices'])
    tree=KDTree(len(expected))
    for i,p in enumerate(expected):tree.insert(p,i)
    tree.balance()
    perm=np.array([tree.find(p)[1] for p in v])
    require(len(set(perm))==len(v),'index bijection')
    err=np.linalg.norm(v-expected[perm],axis=1).max()
    require(err<1e-6,'units/axes')
    f=np.asarray([q.vertices[:] for q in obj.data.polygons])
    require(f.shape==(2064,3),'triangles')
    require(Counter(map(canon,perm[f]))==Counter(map(canon,np.reshape(r['triangles'],(-1,3)))),'winding')
    edges=Counter(tuple(sorted((int(a),int(b)))) for t in f for a,b in zip(t,np.roll(t,-1)))
    area=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2
    require(set(edges.values())=={2} and area.min()>1e-10,'edge or area')
    rigs=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    out=dict(vertices=len(v),triangles=len(f),max_error_m=float(err),minimum_triangle_m2=float(area.min()),
             dimensions_m=np.ptp(v,axis=0).tolist(),ground_m=float(v[:,2].min()),armatures=len(rigs),
             oriented_topology_equal=True,edge_incidence_two=True)
    require(len(rigs)==int(kind=='glb'),'armatures')
    if not rigs:return out,elapsed
    rig=rigs[0]
    names=r['names']
    require(set(rig.data.bones.keys())==set(names) and obj.find_armature()==rig,'rig link')
    pivots=xyz(r['joints'])
    heads=[]
    for k,name in enumerate(names):
        bone=rig.data.bones[name]
        require((names.index(bone.parent.name) if bone.parent else -1)==r['parents'][k],'parent')
        heads.append(tuple(rig.matrix_world@bone.head_local))
    joint_err=np.linalg.norm(np.asarray(heads)-pivots,axis=1).max()
    weights=np.zeros((len(v),len(names)))
    for i,(j,w) in enumerate(zip(r['indices'],r['weights'])):weights[i//4,j]+=w
    imported=np.zeros_like(weights)
    for i,p in enumerate(obj.data.vertices):
        for group in p.groups:
            imported[i,names.index(obj.vertex_groups[group.group].name)]=group.weight
    we=np.abs(imported-weights[perm]).max()
    norm=np.abs(imported.sum(axis=1)-1).max()
    require(max(we,norm,joint_err)<1e-6,'joint or weights')
    errors=[]
    for k in range(2,7):
        bone=rig.pose.bones[names[k]]
        loc=Vector(heads[k])
        delta=Matrix.Translation(loc)@Matrix.Rotation(.23,4,'X')@Matrix.Translation(-loc)
        bone.matrix=rig.matrix_world.inverted()@delta@rig.matrix_world@bone.bone.matrix_local
        bpy.context.view_layer.update()
        moved=vertices(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        target=v+imported[:,k,None]*(np.array([tuple(delta@Vector(p)) for p in v])-v)
        errors.append(float(np.linalg.norm(moved-target,axis=1).max()))
        require(np.linalg.norm(moved-v,axis=1).max()>.005,'missing toe motion')
        bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
    require(max(errors)<1e-6,'posed mesh mismatch')
    out.update(joints=len(names),joint_max_error_m=float(joint_err),weights_max_error=float(we),
               weight_sum_error=float(norm),flexion=errors)
    return out,elapsed

folder=Path(sys.argv[sys.argv.index('--')+1])
r=json.loads((folder/'ref.json').read_bytes())
report,cost={},{}
for kind in ('glb','obj'):report[kind],cost[kind+'_ms']=evaluate(folder,kind,r)
cost.update(process_peak_RSS_KiB_linux=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,version=bpy.app.version_string)
for filename,result in [('blender',report),('blender-cost',cost)]:
    (folder/(filename+'.json')).write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n')
