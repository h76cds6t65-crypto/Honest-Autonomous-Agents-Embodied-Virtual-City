# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Reopen with auto-execution off. The intersection pass uses fixed Basis triangle indices."""
import bpy as b,sys,numpy as np,json,hashlib
from pathlib import Path
testdir,so,output=map(Path,sys.argv[sys.argv.index('--')+1:])
sys.path.insert(0,str(testdir.resolve()))
from meshcheck import Engine,Mesh,controls
engine=Engine(so);controls(engine)
D=b.data;s=b.context.scene;O=D.objects
assert not b.context.preferences.filepaths.use_scripts_auto_execute and b.app.version[:3]==(5,2,3)
assert not D.libraries and len(O['M13_Rig'].data.bones)==30 and O['M13_Rig'].data.pose_position=='REST'
assert all(x in s.objects for x in ('Body','Tail','Horn.L','Horn.R','Wing_Membrane.R','Wing_Membrane.L','Bodice','Skirt','Hair_Braid','Shoe.L','Shoe.R'))
def vdata(keys):
 v=np.empty((len(keys),3),'f');keys.foreach_get('co',v.ravel());return v
def world(o,v):
 m=np.array(o.matrix_world)
 return (v@m[:3,:3].T+m[:3,3]).astype('f')
def tris(o):
 o.data.calc_loop_triangles()
 f=np.empty((len(o.data.loop_triangles),3),'i');o.data.loop_triangles.foreach_get('vertices',f.ravel());return f
o=O['Body'];v0=vdata(o.data.vertices);w0=world(o,v0);f=tris(o);kb=o.data.shape_keys.key_blocks
assert np.array_equal(v0,vdata(kb[0].data))
lo=w0[:,2]<=1.589;hi=~lo
report=dict(blender=b.app.version_string,mesh_objects=sum(x.type=='MESH' for x in s.objects),sha256=hashlib.sha256(Path(D.filepath).read_bytes()).hexdigest(),basis_local_sha256=hashlib.sha256(v0.tobytes()).hexdigest(),body_control_vertices=len(v0),basis_crown_to_sole_m=float(np.ptp(w0[:,2])),threshold_m=1.589,protected_vertices=int(sum(lo)),bones=len(O['M13_Rig'].data.bones),libraries=len(D.libraries),images_external=[i.name for i in D.images if i.source=='FILE' and not i.packed_file],properties={},cage={},coordinate_bounds_m={},checks='Fixed Basis triangles on the neutral control cage. Strict crossings only. Counts are not collision certification. Not the evaluated full assembly.')
for name in ['Body','Tail','Horn.L','Shoe.L','Sleeve_Cuff.L','Gem','Wing_Bones.L','Earrings','Hair_Bangs']:
 q=O[name];p=world(q,vdata(q.data.vertices));report['coordinate_bounds_m'][name]=[p.min(0).tolist(),p.max(0).tolist()]
def props(name='',z=1):
 for k in s.keys():
  if k.startswith('M14 '):s[k]=float(z if k=='M14 '+name else 0.)
 s.update_tag();s.frame_set(1);b.context.view_layer.update()
def mix(o):
 x=vdata(o.data.vertices);w=x.copy()
 if o.data.shape_keys:
  for k in list(o.data.shape_keys.key_blocks)[1:]:
   if k.value:w+=k.value*(vdata(k.data)-x)
 return world(o,w)
def scan(ww):
 body=Mesh(engine,ww,f);h=engine.check(body,body,True);h=h[h['z']>1.589]
 return {tuple(sorted((int(k['a']),int(k['b'])))) for k in h},body
refs,_=scan(w0)
report['basis_head_crossings']=len(refs)
for k in list(kb)[1:]:
 assert not np.any(vdata(k.data)[lo]!=v0[lo]),k.name
for k in ('Look','Blink','Smile','Speech','Inquire','Thought','Surprise','Up','Down','Left','Right'):
 props(k)
 vals={o.name+'/'+h.name:round(h.value,5) for o in s.objects if o.type=='MESH' and o.data.shape_keys for h in list(o.data.shape_keys.key_blocks)[1:] if h.value>.01 and not h.name.startswith('A |')}
 assert vals,k
 report['properties'][k]=vals
for variant,k in [('A',''),('B','Look'),('Blink','Blink'),('Smile','Smile'),('Speech','Speech')]:
 props(k);ww=mix(o)
 if variant=='A':va=ww.copy();assert kb[1].value==1 and kb[2].value==0
 if variant=='B':
  assert kb[1].value==0 and kb[2].value==1
  assert not np.array_equal(va,ww)
  report['max_AB_mm']=float(1000*np.linalg.norm(va-ww,axis=1).max())
 a,body=scan(ww);d=1000*np.linalg.norm(ww-w0,axis=1)
 assert np.max(d[lo])==0 and np.isfinite(ww).all()
 def contacts(n):
  m=O[n];return int(engine.check(body,Mesh(engine,mix(m),tris(m))))
 report['cage'][variant]=dict(max_mm=float(d.max()),protected_max_mm=float(d[lo].max()),moved_over_0_01_mm=int(sum(d>.01)),head_self=len(a),added=len(a-refs),removed=len(refs-a),eye_contacts={name:contacts(name) for name in ('Cornea.L','Cornea.R','Eye.L','Eye.R','Eyelashes')})
 print(variant,report['cage'][variant],flush=True)
props()
report['blink_sweep_A']=[]
# Keep all morph channels except blink fixed at neutral A. Re-evaluate the same triangulation.
A=mix(o);delta=world(o,vdata(kb['Blink | study'].data))-w0
for value in [0,.25,.5,.65,.75,.80,.85,.875,.90,.925,.95,.975,1.]:
 w=A+np.float32(value)*delta
 pairs,body=scan(w)
 report['blink_sweep_A'].append(dict(value=value,head_self=len(pairs),added=len(pairs-refs),removed=len(refs-pairs)))
print('BLINK',report['blink_sweep_A'],flush=True)
output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
