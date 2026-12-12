"""Measure the current v14 character's visible extents. No room, physics or agent is loaded.
Run with Python 3.13 and bpy 5.2.3: clearance.py PATH/Dragon_M_v14.blend OUTPUT.json
"""
from pathlib import Path
import sys, json, hashlib
import bpy
import numpy as np
model,out=map(lambda p:Path(p).resolve(),sys.argv[1:])
assert bpy.app.version[:3]==(5,2,3)
assert hashlib.sha256(model.read_bytes()).hexdigest()=='67340acfa45f3867dbf92ce2deb6d0fc47b844ceb29b0450cdd49901531d1c37'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
with bpy.data.libraries.load(str(model),link=False) as (src,dst):
    names=[n for n in src.objects if not n.startswith(('M13','M14'))]
    dst.objects=list(names)
for o in list(bpy.data.objects):
    if o.name not in sc.objects:
        sc.collection.objects.link(o)
sc.render.use_simplify=True
sc.render.simplify_subdivision=2
visible=[o for o in bpy.data.objects if o.name in names and o.type=='MESH' and not o.hide_render]
wings={k+'.'+s for k in ('Wing_Bones','Wing_Membrane') for s in 'LR'}
horns={'Horn.L','Horn.R'}
groups={'body':{'Body'},'wings':wings,'horns':horns,'tail':{'Tail'},
        'shoe_L':{'Shoe.L'},'shoe_R':{'Shoe.R'},'tail_frill':{'Tail_Frill'}}
allnames=set(o.name for o in visible)
assert len(allnames)==82 and all(v<=allnames for v in groups.values())
groups['without_wings_tail']=allnames-wings-{'Tail'}
groups['assembly']=allnames
def bounds(mesh,dg):
    ev=mesh.evaluated_get(dg)
    coords=np.empty(3*len(ev.data.vertices),'f')
    ev.data.vertices.foreach_get('co',coords)
    m=np.array(ev.matrix_world)
    world=(coords.reshape(-1,3)@m[:3,:3].T+m[:3,3])*1000
    assert len(world) and np.isfinite(world).all()
    return world.min(axis=0),world.max(axis=0)
def extent(a):
    lo,hi=map(np.stack,zip(*a))
    x,y=lo.min(0),hi.max(0)
    return {'min_mm':x.tolist(),'max_mm':y.tolist(),'size_xyz_mm':(y-x).tolist()}
data={'model':model.name,'sha256':hashlib.sha256(model.read_bytes()).hexdigest(),
      'scope':'World-axis bounding boxes of render-enabled visible meshes using v14 dress export rules. No room or contact solved.',
      'groups':{k:sorted(g) for k,g in groups.items()},'poses':{}}
for frame in [1,25,49,73,97]:
    sc.frame_set(frame)
    dg=bpy.context.evaluated_depsgraph_get()
    boxes={o.name:bounds(o,dg) for o in visible}
    r={k:extent([boxes[n] for n in g]) for k,g in groups.items()}
    shoe_low=min(r[k]['min_mm'][2] for k in ('shoe_L','shoe_R'))
    r['tail_after_rigid_shoe_alignment_mm']=r['tail']['min_mm'][2]-shoe_low
    r['extreme_meshes']={key:[(min if key=='min' else max)(sorted(boxes),key=lambda n:boxes[n][i][axis])
                             for axis in range(3)] for i,key in enumerate(('min','max'))}
    data['poses'][str(frame)]=r
    print(frame,r['assembly'],r['extreme_meshes'],flush=True)
    tmp=out.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')
    tmp.replace(out)
