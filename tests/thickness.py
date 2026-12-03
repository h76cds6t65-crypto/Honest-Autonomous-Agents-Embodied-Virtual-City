from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()/'work/M/src'))
from core import *
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
with bpy.data.libraries.load(str(OUT/'Dragon_M_v13.blend')) as (fr,to):to.objects=['Body','M13 | Inner skin','M13 | Outer envelope']
for o in list(bpy.data.objects):sc.collection.objects.link(o)
sc.frame_set(1);dg=bpy.context.evaluated_depsgraph_get();bo=bpy.data.objects['Body'];v,f,_=geo(bo,dg);w,g,_=geo(bpy.data.objects['M13 | Inner skin'],dg);outer,of,_=geo(bpy.data.objects['M13 | Outer envelope'],dg)
wt=bvh(w,g);ot=bvh(outer,of);eo=bo.evaluated_get(dg);m=eo.to_mesh();no=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('normal',no);no=no.reshape(-1,3);eo.to_mesh_clear();x,y,z=(v/S).T;rng=np.random.default_rng(4923);regions={}
def stats(d):return {'count':len(d),'p05':float(np.percentile(d,5)),'median':float(np.median(d)),'p95':float(np.percentile(d,95))}
for name,mask in {'waist':(z>1.17)&(z<1.28)&(abs(x)<.16),'axilla':(abs(x)>.125)&(abs(x)<.21)&(z>1.35)&(z<1.48),'finger_region':(abs(x)>.406)&(z<1.16)}.items():
 ix=np.flatnonzero(mask);ix=rng.choice(ix,min(600,len(ix)),replace=False);ds=[]
 for i in ix:
  h,_,_,l=wt.ray_cast(Vector(v[i])+Vector(no[i])*.00015,-Vector(no[i]),.01215)
  if h is not None and l>=.00015:ds.append((l-.00015)*1000)
 regions[name]=dict(sampled=len(ix),**stats(ds))
ix=rng.choice(len(w),min(4000,len(w)),replace=False);ds=[ot.find_nearest(w[i])[3]*1000 for i in ix]
rep=dict(height_m=float(np.ptp(v[:,2])),inner_vertices=len(w),inner_triangles=len(g),nominal_gap_mm=2.,voxel_mm=2.2,normal_rays=regions,wall_to_envelope_mm=stats(ds));(W/'qa/thickness.json').write_text(json.dumps(rep,indent=1))
from qa_common import ray,reps
b=np.load(W/'rest/B06.npz');pts,tri=b['v'],b['f'];ii=np.empty(len(pts),'i');nr=reps(len(pts),len(tri),tri.ctypes.data,ii.ctypes.data)
rays=[(.91373,.31749,.25491),(.7321,-.4618,.5173),(-.351,.764,-.542),(-.93,-.21,-.48),(.221,-.965,.129),(.31,.954,.02),(.042,.098,.994)];rr=[]
for j in ii[:nr]:
 if ray(pts[j],wt,rays[0]):continue
 near,n,_,dist=wt.find_nearest(pts[j]);rr.append(dict(vertex=int(j),wall_mm=dist*1000,signed_nearest_mm=(Vector(pts[j])-near).dot(n)*1000,inside_votes=[ray(pts[j],wt,d) for d in rays]))
(W/'qa/B06_recheck.json').write_text(json.dumps({'components':nr,'first_ray_flags':rr,'directions':rays},indent=1))
