# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Export rest triangles, face key deltas and sampled Scene curves for the CPU inspection player."""
import bpy as b,sys,numpy as np
D=b.data;s=b.context.scene
assert not D.libraries and not b.context.preferences.filepaths.use_scripts_auto_execute
action=s.animation_data.action
fc={f.data_path[2:-2]:f for layer in action.layers for strip in layer.strips for bag in strip.channelbags for f in bag.fcurves}
def a(seq,k,d,dtype='f'):
 q=np.empty((len(seq),d),dtype);seq.foreach_get(k,q.ravel());return q
def data(o,m):
 mat=np.array(o.matrix_world);R=mat[:3,:3];T=mat[:3,3]
 v=a(m.vertices,'co',3)@R.T+T
 m.calc_loop_triangles()
 f=a(m.loop_triangles,'vertices',3,'i')
 mid=a(m.loop_triangles,'material_index',1,'i').ravel()
 ch=[]
 if m.shape_keys:
  for k in list(m.shape_keys.key_blocks)[1:]:
   dr=next(d.driver for d in m.shape_keys.animation_data.drivers if d.data_path==k.path_from_id('value'))
   target=dr.variables[0].targets[0].data_path[2:-2]
   delta=(a(k.data,'co',3)-a(m.vertices,'co',3))@R.T
   if target=='M14 Look':
    if dr.expression=='1-w':v+=delta
   else:
    assert dr.expression=='w'
    ch.append((delta,np.array([fc[target].evaluate(j) for j in range(1,133)])))
 ok=(v[:,2]>1.44)&(v[:,2]<1.957)&(abs(v[:,0])<.275)
 sel=ok[f].any(axis=1)
 f=f[sel];mid=mid[sel]
 if not len(f):return
 for i in np.unique(mid):
  mat=m.materials[i] if o.type=='CURVE' else o.material_slots[i].material
  ff=f[mid==i];ind,r=np.unique(ff.ravel(),return_inverse=True)
  cols=np.tile([.75,.7,.82],(len(ind),1))
  name=mat.name if mat else ''
  if mat:
   cols[:]=mat.diffuse_color[:3]
   nd=next((n for n in mat.node_tree.nodes if n.type=='VERTEX_COLOR'),None) if mat.node_tree else None
   if nd and nd.layer_name in m.color_attributes:
    cols=a(m.color_attributes[nd.layer_name].data,'color',4)[ind,:3].copy()
  if o.name.startswith('Eye_Highlight.'):cols[:]=1.8
  if o.name.startswith('Ear.'):cols[:]=[.81,.53,.47]
  if o.name.startswith('Hair_Back'):cols*=.68
  if 'Lace' in name:cols[:]=[.76,.74,.845]
  if o.name.startswith('Hair_') or 'Fringe' in o.name:cols*=.9
  cat=2 if o.name.startswith('Eye') and not o.name.startswith('Eyebrow') else (1 if o.name.startswith('Hair') or o.type=='CURVE' else 0)
  np.array([len(ind),len(ff),len(ch),cat],dtype='<i4').tofile(stream)
  np.ascontiguousarray(np.c_[v[ind],cols],dtype='<f').tofile(stream)
  np.ascontiguousarray(r,dtype='<i4').tofile(stream)
  for delta,w in ch:
   np.ascontiguousarray(delta[ind],dtype='<f').tofile(stream);w.astype('<f').tofile(stream)
with open(sys.argv[-1],'xb') as stream:
 for o in sorted(s.objects,key=lambda o:o.name):
  if o.hide_render or o.type not in ('MESH','CURVE') or o.name.startswith('Cornea.'):continue
  if o.type=='MESH':data(o,o.data)
  else:
   q=o.evaluated_get(b.context.evaluated_depsgraph_get());tmp=q.to_mesh();data(o,tmp);q.to_mesh_clear()
print('READY',flush=True)
