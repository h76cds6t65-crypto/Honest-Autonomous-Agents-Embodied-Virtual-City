"""Check evaluated, registered meshes. Collision counts, island enclosure and special surface roles are separate."""
from pathlib import Path
import sys, ctypes, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bmesh
sys.path.insert(0,str(Path(__file__).resolve().parent))
from meshcheck import Engine,Mesh,controls
cache,mod,cc,out,*frames=sys.argv[sys.argv.index('--')+1:]
cache,out=Path(cache),Path(out)
engine=Engine(mod)
controls(engine)
reps=ctypes.CDLL(str(Path(cc).resolve())).reps
reps.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p]
reps.restype=ctypes.c_int
def read(group,name,frame):
    with np.load(cache/group/str(frame)/(name+'.npz')) as a:
        return a['v'],a['f']
def hull_faces(v):
    mesh=bmesh.new()
    vertices=[mesh.verts.new(p) for p in v]
    mesh.verts.index_update()
    h=bmesh.ops.convex_hull(mesh,input=vertices,use_existing_faces=False)
    f=[]
    for face in h['geom']:
        if isinstance(face,bmesh.types.BMFace):
            idx=[p.index for p in face.verts]
            f.extend([[idx[0],idx[j],idx[j+1]] for j in range(1,len(idx)-1)])
    mesh.free()
    return np.ascontiguousarray(f,'i')
def bvh(v,f):
    return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
def parity(tree,pt,vec):
    origin=Vector(pt)
    d=Vector(vec).normalized()
    for n in range(256):
        hit=tree.ray_cast(origin,d)[0]
        if hit is None:return bool(n%2)
        origin=hit+.00000045*d
    raise RuntimeError('ray did not leave envelope')
def inside(tree,p):
    a=parity(tree,p,(.91373,.31749,.25491))
    b=parity(tree,p,(.7321,-.4618,.5173))
    return a if a==b else parity(tree,p,(-.351,.764,-.542))
def contain(v,f,t,s):
    indices=np.empty(len(v),'i')
    n=reps(len(v),len(f),f.ctypes.data,indices.ctypes.data)
    assert n>0
    return dict(crossing_pairs=engine.check(Mesh(engine,v,f),s),islands=n,outside_islands=sum(not inside(t,v[j]) for j in indices[:n]))
for fr in map(int,frames):
    w,g=read('surface','Inner',fr)
    wt=bvh(w,g)
    wall=Mesh(engine,w,g)
    rows={}
    for path in sorted((cache/'organs'/str(fr)).glob('*.npz')):
        k=path.stem
        v,f=read('organs',k,fr)
        assert np.isfinite(v).all() and len(f)>0
        if k in ('G08','J03','J04'):
            nv,nf=read('surface',{'G08':'Body','J03':'Wing_Membrane.L','J04':'Wing_Membrane.R'}[k],fr)
            row=dict(policy='native_surface',same_triangles=bool(np.array_equal(f,nf)),max_error_mm=float(np.linalg.norm(nv-v,axis=1).max()*1000))
        elif k in ['G02','G03']:
            eye,_=read('surface','Eye.'+('L' if k=='G02' else 'R'),fr)
            ef=hull_faces(eye)
            row=dict(policy='ocular_envelope',**contain(v,f,bvh(eye,ef),Mesh(engine,eye,ef)))
        elif k=='G09':
            nv,nf=read('surface','Body',fr)
            st=bvh(nv,nf)
            signed=[]
            for p in v:
                hit,n,_,d=st.find_nearest(p)
                signed.append((Vector(p)-hit).dot(n)*1000)
            row=dict(policy='dermal_pore',nearest_skin_mm=float(min(abs(i) for i in signed)),max_outward_mm=float(max(0,max(signed))))
        else:
            row=dict(policy='inner_wall',**contain(v,f,wt,wall))
        rows[k]=row
    assert len(rows)==104
    (out/f'containment_{fr:03d}.json').write_text(json.dumps(rows,indent=1)+'\n')
    print(fr,[(k,r) for k,r in rows.items() if r.get('crossing_pairs') or r.get('outside_islands')],flush=True)
