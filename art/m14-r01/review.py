# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Open a fresh studio file per group. This never saves edits to that file."""
import bpy as b,sys,math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import render,preview,portrait
s=b.context.scene;D=b.data
dest,group=sys.argv[sys.argv.index('--')+1:]
Path(dest).mkdir(parents=True,exist_ok=True)
def out(n):return dest+'/'+n+'.png'
def mode(tag='',a=1):
 for k in s.keys():
  if k.startswith('M14 '):s[k]=float(a if k=='M14 '+tag else 0.)
 s.update_tag();s.frame_set(1)
mode()
if group=='faces':
 portrait()
 for tag,angles in [('A',[0,45,90,-45,-90]),('B',[0,45,90,-45,-90])]:
  mode('Look',int(tag=='B'))
  for a in angles:
   if not Path(out(tag+'_'+str(a))).exists():preview(out(tag+'_'+str(a)),tag,a)
  for a in (23,-23):preview(out(tag+'_e'+str(a)),tag,0,a)
 mode()
 render(out('Selene'),18,4,.468,(0,.008,1.714),(540,666),9)
 render(out('Eye'),8,0,.103,(.032,-.043,1.696),(432,288),7)
 render(out('Horn'),31,10,.305,(.04,.034,1.813),(398,380),5)
elif group=='body':
 # frame the silhouette on the undeformed rig, including wings and tail
 vs=[o.matrix_world @ Vector(v) for o in s.objects if o.type in ['MESH','CURVE'] and not o.hide_render for v in o.bound_box]
 for a in (0,180,-90,90,-45,45):
  axis=Vector((math.cos(math.radians(a)),math.sin(math.radians(a)),0))
  vals=[axis.dot(p) for p in vs]
  cx=(min(vals)+max(vals))/2
  t=axis*cx;t.z=.95
  width=min(2.2,max(1.45,(max(vals)-min(vals))*1.01))
  print('BOUNDS',a,min(vals),max(vals),flush=True)
  render(out('Body_'+str(a)),a,0,2.12,t,(round(440*width/2.2),440),4)
 def pt(n):
  o=D.objects[n];return o.matrix_world @ (sum((Vector(v) for v in o.bound_box),Vector())/8)
 def bone():
  r=D.objects['M13_Rig']
  for h in r.data.bones:
   if 'hand' in h.name.lower() and h.head_local.x>0:return r.matrix_world@h.head_local
  return Vector((.421,-.02,.915))
 hand=bone();print('Hand target',list(hand),flush=True)
 render(out('Shoes'),40,10,.46,(0,0,.152),(360,348),4)
 render(out('Hand'),64,6,.36,hand,(360,380),5)
 render(out('Wings'),150,9,1.32,(0,.21,1.33),(432,328),4)
 render(out('Tail'),-126,0,1.36,pt('Tail'),(350,400),4)
 render(out('Bodice'),-16,5,.604,(0,-.014,1.31),(360,408),5)
 render(out('Lace'),25,3,.354,pt('Sleeve_Puff.L'),(344,360),5)
 render(out('Jewel'),10,3,.165,pt('Gem'),(376,312),5)
elif group=='poses':
 portrait()
 for obj in s.objects:
  if obj.type=='MESH' and obj.name.startswith(('Wing_', 'Hair_Back','Hair_Side.', 'Sleeve_', 'Bodice','Blouse','Placket','Buttons')):obj.hide_render=True
 for value in (.925,1.,.50):
  mode('Blink',value)
  render(out('Blink_'+str(round(1000*value))),12,0,.142,(0,-.043,1.696),(344,173),4)
 for k in ('Blink','Smile','Left','Up','Inquire','Thought','Surprise','Speech'):
  mode(k,.925 if k=='Blink' else 1.)
  render(out('Pose_'+k),0,0,.248,(0,-.036,1.677),(272,300),4)
 mode()
 for name,key,bg,kelvin in [('Daylight',1.6,.42,(1.,.97,.91)),('Interior',.83,.19,(1.,.715,.476)),('Cool',.38,.105,(.38,.52,1.))]:
  lamp=D.lights['M14 | Silk key'];lamp.energy=9.36*key;lamp.color=kelvin
  s.world.node_tree.nodes.get('Background').inputs[1].default_value=bg
  render(out(name),18,4,.292,(0,-.006,1.693),(308,334),5)
elif group=='surface':
 portrait()
 for o in s.objects:
  if o.type in ('CURVE','MESH') and o.name not in ['Body','Ear.L','Ear.R','Eye.L','Eye.R','Teeth']:o.hide_render=True
 m=D.materials.new('Neutral study');m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.73,.70,.676,1);bs.inputs['Roughness'].default_value=.62
 b.context.view_layer.material_override=m
 render(out('Clay'),28,4,.325,(0,-.006,1.685),(384,410),4)
 for o in s.objects:
  for mod in o.modifiers:
   if mod.type=='SUBSURF':mod.show_render=False
 n=m.node_tree.nodes.new('ShaderNodeWireframe');n.use_pixel_size=True;n.inputs[0].default_value=.55
 ramp=m.node_tree.nodes.new('ShaderNodeValToRGB')
 ramp.color_ramp.elements[0].color=(.7,.7,.82,1);ramp.color_ramp.elements[1].color=(.022,.009,.034,1)
 m.node_tree.links.new(n.outputs[0],ramp.inputs[0]);m.node_tree.links.new(ramp.outputs[0],bs.inputs['Base Color'])
 s.cycles.use_denoising=False
 render(out('Wire'),28,4,.325,(0,-.006,1.685),(560,598),5)
else:raise ValueError(group)
