"""Store the editable master and its larger mesh libraries with relative paths."""
import os, sys, shutil
from pathlib import Path
from tempfile import TemporaryDirectory
import bpy
import numpy as np
from mathutils import Vector

full, base, release = map(lambda p: Path(p).resolve(), sys.argv[sys.argv.index('--') + 1:])
if Path(bpy.data.filepath).resolve() != full:
    bpy.ops.wm.open_mainfile(filepath=str(full), load_ui=True, use_scripts=False)
sc = bpy.context.scene
org = {o['component_id']:o for o in sc.objects if o.get('component_id')}
assert len(org) == 104 and len(sc.objects['M13_Rig'].data.bones) == 30
thoracic = ['A05','D09','B05','B06','B07','B08','B09','B10']
changed = {'Body', 'Sleeve_Puff.L', 'Sleeve_Puff.R', *(org[c].name for c in ['A04','E09','H09','D08','C02',*thoracic])}
(release / 'base').mkdir(exist_ok=True, parents=True)
basefile = release / 'base' / base.name
if not basefile.exists():
    shutil.copyfile(base, basefile)
with bpy.data.libraries.load(str(basefile), link=True) as (src, dst):
    available = set(src.meshes)
    groups = {}
    for o in sc.objects:
        if o.type == 'MESH' and o.name not in changed and o.data.name in available:
            groups.setdefault(o.data.name, []).append(o)
    names = sorted(groups)
    dst.meshes = list(names)
for name, mesh in zip(names, dst.meshes):
    assert mesh is not None
    for o in groups[name]:
        o.data = mesh
for code in ['H09','A04','E09']:
    o = org[code]
    name = o.data.name
    path = release / 'base' / ('Fit_' + code + '.blend')
    # Rebuilding into an existing release must refresh the corrected rest library.
    if code == 'A04':
        with TemporaryDirectory(dir=path.parent) as staging:
            staged = Path(staging) / path.name
            bpy.data.libraries.write(str(staged), {o.data}, compress=True)
            os.replace(staged, path)
    elif not path.exists():
        bpy.data.libraries.write(str(path), {o.data}, compress=True)
    with bpy.data.libraries.load(str(path), link=True) as (src, dst):
        dst.meshes = [name]
    o.data = dst.meshes[0]
path = release / 'base' / 'Fit_Thorax.blend'
for code in thoracic:
    org[code].data.name = 'M14 rest | ' + code
if not path.exists():
    bpy.data.libraries.write(str(path), {org[c].data for c in thoracic}, compress=True)
with bpy.data.libraries.load(str(path), link=True) as (src, dst):
    dst.meshes = ['M14 rest | ' + code for code in thoracic]
for code, datablock in zip(thoracic, dst.meshes):
    assert datablock is not None
    org[code].data = datablock
assert {Path(lib.filepath).name for lib in bpy.data.libraries} == {basefile.name,'Fit_A04.blend','Fit_E09.blend','Fit_H09.blend','Fit_Thorax.blend'}
for lib in bpy.data.libraries:
    lib.filepath = '//base/' + Path(lib.filepath).name
# save_as_mainfile retains the ordinary UI screens, scene selection and view-layer visibility
# when the authored (non-linked) scene is brought into the default window.
assert bpy.context.window.scene == sc
bpy.context.preferences.filepaths.save_version = 0
bpy.data.orphans_purge(do_recursive=True)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_perspective = 'ORTHO'
            view.region_3d.view_rotation = Vector((-.18, 1., -.055)).to_track_quat('-Z', 'Y')
            view.region_3d.view_location = (0., .038, .96)
            view.region_3d.view_distance = 3.0
            view.shading.color_type = 'MATERIAL'
            view.overlay.show_overlays = False
out = release / 'Dragon_M_v14.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, relative_remap=False)
print('PACKED', out.stat().st_size, [(lib.name,lib.filepath) for lib in bpy.data.libraries], flush=True)
