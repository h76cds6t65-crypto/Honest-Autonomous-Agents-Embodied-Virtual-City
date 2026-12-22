# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Blender 5.2.3. Append visible assets in an isolated standing studio."""
import bpy as b, sys, hashlib, json
from pathlib import Path
import numpy as np
src,out=map(lambda x:Path(x).resolve(),sys.argv[sys.argv.index('--')+1:])
assert not out.exists()
assert b.app.version[:3]==(5,2,3) and not b.context.preferences.filepaths.use_scripts_auto_execute
assert hashlib.sha256(src.read_bytes()).hexdigest()=='67340acfa45f3867dbf92ce2deb6d0fc47b844ceb29b0450cdd49901531d1c37'
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.name='M14 • Portrait studio'
s.render.use_simplify=True;s.render.simplify_subdivision=1;s.render.simplify_subdivision_render=1
with b.data.libraries.load(str(src),link=False) as (fr,to):
 names=[n for n in fr.objects if not n.startswith(('M13','M14','Camera ','Key','Rim','Fill'))]
 to.objects=list(names)
for o in list(b.data.objects):
 if o.name in names or o.name=='M13_Rig' or o.name.startswith(('M14 | Bodice wing opening','M13 | Tailoring surface')):
  if o.name=='M13_Rig':o.data.pose_position='REST';o.hide_render=True
  if o.type=='MESH' and o.data.library:o.data=o.data.copy()
  if o.name.startswith('M1'):o.hide_render=True
  s.collection.objects.link(o)
for o in s.objects:
 if o.type=='MESH':
  for m in o.modifiers:
   if m.type in {'NODES','COLLISION','BOOLEAN'} or (m.type=='SUBSURF' and len(o.data.vertices)>18000 and o.name!='Body'):
    m.show_viewport=False;m.show_render=False
s.frame_set(1)
for items in (b.data.materials,b.data.images,b.data.node_groups):
 for it in list(items):
  if it.library:it.make_local()
b.data.orphans_purge(do_recursive=True);b.context.preferences.filepaths.save_version=0
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import studio,aim
studio();aim(span=.46,center=(0,0,1.705))
b.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
