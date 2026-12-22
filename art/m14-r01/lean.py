# SPDX-License-Identifier: LicenseRef-MITNC-1.0
import bpy as b,sys
from pathlib import Path
D=b.data;s=b.context.scene;out=Path(sys.argv[-1]).resolve();assert not out.exists()
for o in list(D.objects):
 if o.name.startswith(('M13 |','M14 | Bodice')):D.objects.remove(o,do_unlink=True);continue
 for m in list(o.modifiers):
  if m.type in ('NODES','BOOLEAN','COLLISION'):o.modifiers.remove(m)
  elif m.type=='SUBSURF' and o.name.startswith('Hair_') and o.name not in ['Hair_Cap','Hair_Braid','Hair_Ahoge']:
   m.show_viewport=False;m.show_render=False
 if o.type=='MESH' and o.data.library:o.data=o.data.copy()
for t in (D.materials,D.images,D.meshes,D.actions):
 for i in list(t):
  if i.library:i.make_local()
D.orphans_purge(do_recursive=True)
for i in D.libraries:assert not i.users_id
b.context.preferences.filepaths.save_version=0;s.name='M14 • Moonlight'
for o in s.objects:
 if o.type=='MESH':print(o.name,[m.name for m in o.material_slots],tuple(round(x,3) for x in o.dimensions))
b.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
