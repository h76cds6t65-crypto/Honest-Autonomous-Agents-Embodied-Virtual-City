# SPDX-License-Identifier: LicenseRef-MITNC-1.0
import bpy as b, math
from mathutils import Vector
from pathlib import Path
D=b.data;s=b.context.scene
def studio():
 s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=16
 s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
 s.cycles.transmission_bounces=4;s.cycles.transparent_max_bounces=8
 s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=True
 s.cycles.adaptive_threshold=.065;s.cycles.sample_clamp_indirect=3.5
 s.cycles.seed=43;s.render.film_transparent=False;s.render.use_persistent_data=True
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
 s.view_settings.exposure=-.52
 s.render.resolution_percentage=100;s.render.resolution_x=512;s.render.resolution_y=600
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
 w=D.worlds.new('M14 | Studio horizon');s.world=w;w.use_nodes=True
 n=w.node_tree.nodes;l=w.node_tree.links.new
 bg=n.get('Background');bg.inputs[0].default_value=(.70,.72,1,1);bg.inputs[1].default_value=.27
 mix=n.new('ShaderNodeMixShader');c=n.new('ShaderNodeBackground')
 c.inputs[0].default_value=(.083,.065,.135,1);c.inputs[1].default_value=.7
 ray=n.new('ShaderNodeLightPath')
 l(ray.outputs['Is Camera Ray'],mix.inputs[0]);l(bg.outputs[0],mix.inputs[1]);l(c.outputs[0],mix.inputs[2]);l(mix.outputs[0],n['World Output'].inputs[0])
 def lamp(name,pos,t,energy,size,col):
  l=D.lights.new('M14 | '+name,'AREA');l.energy=energy*.72;l.shape='DISK';l.size=size;l.color=col
  o=D.objects.new(l.name,l);s.collection.objects.link(o);o.location=pos
  o.rotation_euler=(Vector(t)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
 focus=(0,-.04,1.67)
 lamp('Silk key',(-.52,-.73,2.18),focus,13,.65,(1,.84,.77))
 lamp('Violet bounce',(.6,-.48,1.83),focus,6*.65,.64,(.64,.76,1))
 lamp('Halo',(.33,.42,2.12),focus,22*.8,.40,(.72,.82,1))
 lamp('Eye light',(-.1,-.49,1.78),focus,1.1*.24,.10,(1,.94,.93))
 lamp('Hem fill',(-.6,-1.7,.67),(0,0,.7),30,1.55,(.88,.87,1))
 cam=D.cameras.new('M14 | Orthographic');o=D.objects.new('M14 | Portrait',cam);s.collection.objects.link(o)
 cam.type='ORTHO';cam.clip_start=.01;cam.clip_end=50;s.camera=o
def aim(az=0,alt=0,span=.388,center=(0,-.032,1.688)):
 a=math.radians(az);e=math.radians(alt)
 r=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
 o=s.camera;o.location=Vector(center)+r*3;o.rotation_euler=(-r).to_track_quat('-Z','Y').to_euler();o.data.ortho_scale=span
def render(path,az=0,alt=0,span=.388,center=(0,-.032,1.688),dims=(420,480),samples=6):
 aim(az,alt,span,center);s.render.resolution_x,s.render.resolution_y=dims;s.cycles.samples=samples
 s.render.filepath=str(Path(path).resolve());print('RENDER',path,flush=True)
 b.ops.render.render(write_still=True)
def portrait():
 for o in s.objects:
  if o.type=='MESH' and o.name.startswith(('Shoe','Ankle','Skirt','Tail','Apron','Stocking','Corset','Sleeve_Bishop','Sleeve_Band','Sleeve_Cuff','Sleeve_Bow','Sleeve_Flower')):o.hide_render=True
 s.cycles.max_bounces=3;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=2
def preview(dest,tag,ang=0,alt=0,dims=(320,352),samples=4,span=.307):
 portrait()
 if 'M14 Look' in s:
  s['M14 Look']=float(tag=='B');s.frame_set(1)
 render(dest,ang,alt,span,(0,-.006,1.683),dims,samples)
