from pathlib import Path
import sys,bmesh
sys.path.insert(0,str(Path.cwd()/'work/M/src'))
from qa_common import *
sc=bpy.context.scene;lean(sc);ids=sorted((o for o in sc.objects if o.get('component_id')),key=lambda o:o['component_id']);assert len(ids)==104
def hull(v):
 b=bmesh.new();vs=[b.verts.new(p) for p in v];b.verts.index_update();h=bmesh.ops.convex_hull(b,input=vs,use_existing_faces=False);f=[]
 for face in (e for e in h['geom'] if isinstance(e,bmesh.types.BMFace)):
  ii=[x.index for x in face.verts];f.extend([[ii[0],ii[j],ii[j+1]] for j in range(1,len(ii)-1)])
 b.free();return np.array(f,'i')
for frame in [int(v) for v in arg()] or [1,25,49,73]:
 sc.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get();w,g,_=geo(bpy.data.objects['M13 | Inner skin'],dg);tree=bvh(w,g);rows={};mats={}
 for o in ids:
  k=o['component_id'];pol=o['policy'];v,f,mi=geo(o,dg);assert np.isfinite(v).all() and len(f)>0
  tri=v[f].astype('d');area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
  if pol=='inner_wall':q=contain(v,f,w,g,tree)
  elif pol=='ocular_envelope':
   nv,_,_=geo(bpy.data.objects['Eye.'+('L' if k=='G02' else 'R')],dg);nf=hull(nv);q=contain(v,f,nv,nf,bvh(nv,nf))
  elif pol=='native_surface':
   nv,nf,_=geo(bpy.data.objects[{'G08':'Body','J03':'Wing_Membrane.L','J04':'Wing_Membrane.R'}[k]],dg);q={'same_triangles':bool(np.array_equal(f,nf)),'max_mm':float(np.linalg.norm(nv-v,axis=1).max()*1000)}
  else:
   nv,nf,_=geo(bpy.data.objects['Body'],dg);bt=bvh(nv,nf);dd=[]
   for x in v:
    hit,no,ii,dist=bt.find_nearest(x);dd.append((x-np.array(hit))@np.array(no))
   q=dict(nearest_skin_mm=float(np.min(np.abs(dd))*1000),max_outward_mm=float(max(0,max(dd))*1000))
  rows[k]=dict(name=o.name.split('|')[-1].strip(),policy=pol,vertices=len(v),triangles=len(f),zero_area_triangles=int(np.count_nonzero(area==0)),**q)
  if frame==1:
   np.savez(W/'rest'/(k+'.npz'),v=v,f=f,mi=mi);oe=o.evaluated_get(dg);m=oe.to_mesh()
   mats[k]=[[ma.name,list(ma.diffuse_color)] if ma else ['Tissue',[.6,.3,.4,1]] for ma in m.materials];oe.to_mesh_clear()
  if len(rows)%25==0:print('POSE',frame,len(rows),flush=True)
 (W/'qa'/f'organs_{frame:03d}.json').write_text(json.dumps(rows,ensure_ascii=False))
 if frame==1:(W/'rest/mats.json').write_text(json.dumps(mats,ensure_ascii=False))
 print('exceptions',frame,[(k,r) for k,r in rows.items() if r.get('outside_islands') or r.get('crossing_pairs') or r.get('zero_area_triangles')],flush=True)
