"""Stream 98 inner-wall components through the actual motion. Write a small result per frame."""
import sys,json,ctypes
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import geo
from kidney_seam_check import Seam
from meshcheck import Engine,Mesh,controls
args=sys.argv[sys.argv.index('--')+1:]
native,lib,cc,out=map(Path,args[:4]);first,last=map(int,args[4:6])
out.mkdir(parents=True,exist_ok=True)
eng=Engine(lib);controls(eng)
reps=ctypes.CDLL(str(cc.resolve())).reps
reps.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p]
reps.restype=ctypes.c_int
def parity(tree,point,direction):
    origin=Vector(point);d=Vector(direction).normalized()
    for i in range(256):
        hit=tree.ray_cast(origin,d)[0]
        if hit is None:return i%2
        origin=hit+.00000045*d
    raise RuntimeError('ray did not leave')
def is_inside(tree,p):
    a=parity(tree,p,(.91373,.31749,.25491))
    b=parity(tree,p,(.7321,-.4618,.5173))
    return a if a==b else parity(tree,p,(-.351,.764,-.542))
wallname='M13 | Inner skin'
wall_exceptions={'G02','G03','G08','G09','J03','J04'}
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(native.resolve())) as(src,dst):
    names=[n for n in src.objects if n.startswith('M13 ') and ' | ' in n and len(n.split(' | ')[0])==7 and n[5:7].isdigit() and n[4:7] not in wall_exceptions]
    assert len(names)==98,len(names)
    if args[6:]:
        selected = set(args[6:])
        names = [name for name in names if name[4:7] in selected]
        assert {name[4:7] for name in names} == selected
    dst.objects=[*names,wallname]
sc=bpy.context.scene
for o in bpy.data.objects:sc.collection.objects.link(o)
sc.render.use_simplify=True;sc.render.simplify_subdivision=2
seam = None
check_seam = set(args[6:]) == {'C02'}
if check_seam:
    (out/'seam').mkdir(exist_ok=True)
for frame in range(first,last+1):
    sc.frame_set(frame)
    dg=bpy.context.evaluated_depsgraph_get();w,g,_=geo(bpy.data.objects[wallname],dg)
    wall=Mesh(eng,w,g);tree=BVHTree.FromPolygons(w.tolist(),g.tolist(),all_triangles=True)
    result={}
    for name in sorted(names):
        o=bpy.data.objects[name];assert o['policy']=='inner_wall'
        v,f,_=geo(o,dg)
        if check_seam:
            if seam is None:
                seam = Seam(f)
            measured = seam.measure(v, f)
            (out/'seam'/f'{frame:03d}.json').write_text(json.dumps(measured)+'\n')
        cross=eng.check(Mesh(eng,v,f),wall)
        indices=np.empty(len(v),'i')
        count=reps(len(v),len(f),f.ctypes.data,indices.ctypes.data)
        assert count>0
        outside=sum(not is_inside(tree,v[j]) for j in indices[:count])
        result[o['component_id']]=[cross,count,outside]
    (out/f'{frame:03d}.json').write_text(json.dumps(result)+'\n')
    print(frame,[(k,v) for k,v in result.items() if v[0] or v[2]],flush=True)
