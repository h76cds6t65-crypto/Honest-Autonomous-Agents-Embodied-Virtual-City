"""Check 51 consecutive frames of the native posterior left-kidney pressure fixture."""
import ctypes as ct
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
model,lib,component_lib,output=sys.argv[sys.argv.index('--')+1:]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import geo
from meshcheck import Engine,Mesh

e=Engine(lib)
reps=ct.CDLL(str(Path(component_lib).resolve())).reps
reps.argtypes=[ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p]
reps.restype=ct.c_int
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
with bpy.data.libraries.load(str(Path(model).resolve())) as (src,dst):
    name=next(x for x in src.objects if x.startswith('M13 C01 '))
    dst.objects=[name,'M13 | Inner skin','M13 | Left kidney pressure probe']
for o in list(bpy.data.objects):
    if o.name not in sc.objects:sc.collection.objects.link(o)
sc.render.use_simplify=True
sc.render.simplify_subdivision=2
sc.frame_start,sc.frame_end=97,147


def parity(bt,point,direction):
    origin=Vector(point)
    d=Vector(direction).normalized()
    for k in range(80):
        hit=bt.ray_cast(origin,d)[0]
        if hit is None:return k%2
        origin=hit+.00000045*d
    raise RuntimeError('Ray failed to leave the envelope')


def inside(bt,point):
    a=parity(bt,point,(.91373,.31749,.25491))
    b=parity(bt,point,(.7321,-.4618,.5173))
    return a if a==b else parity(bt,point,(-.351,.764,-.542))


rows=[]
for fr in range(97,148):
    sc.frame_set(fr)
    deps=bpy.context.evaluated_depsgraph_get()
    v,f,_=geo(bpy.data.objects[name],deps)
    w,g,_=geo(bpy.data.objects['M13 | Inner skin'],deps)
    bt=BVHTree.FromPolygons(w.tolist(),g.tolist(),all_triangles=True)
    current,wall=Mesh(e,v,f),Mesh(e,w,g)
    if fr==97:
        rest=Mesh(e,v,f)
        idx=np.empty(len(v),'i')
        count=reps(len(v),len(f),f.ctypes.data,idx.ctypes.data)
        assert count>0
        idx=idx[:count]
        neutral=bt
    peak=np.linalg.norm(v-rest.v,axis=1).max()*1000
    row=dict(frame=fr,peak_mm=float(peak),shortening_mm=float((np.ptp(rest.v[:,1])-np.ptp(v[:,1]))*1000),
             crossing_pairs=e.check(current,wall),islands=count,outside_islands=int(sum(not inside(bt,v[i]) for i in idx)))
    if fr in (108,113,119):row['uncompressed_control_pairs']=e.check(rest,wall)
    if fr==108:
        pad=geo(bpy.data.objects['M13 | Left kidney pressure probe'],deps)[0]
        p=(pad.min(0)+pad.max(0))*.5
        hit=neutral.ray_cast((p[0],.8,p[2]),(0,-1,0))[0]
        row['fixture_spans_neutral_skin']=bool(pad[:,1].max()>hit.y>pad[:,1].min())
    rows.append(row)
    print(fr,round(row['peak_mm'],4),flush=True)
Path(output).write_text(json.dumps(rows,indent=1)+'\n')
