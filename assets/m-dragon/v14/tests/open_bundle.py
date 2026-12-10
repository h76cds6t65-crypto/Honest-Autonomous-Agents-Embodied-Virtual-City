"""Open the extracted character and each system from their actual relative libraries."""
import hashlib
import json
import sys
from pathlib import Path

import bpy

base = Path(sys.argv[sys.argv.index('--') + 1]).resolve()


def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    return bpy.context.scene


def dependencies(root):
    files = []
    for library in bpy.data.libraries:
        path = Path(bpy.path.abspath(library.filepath)).resolve()
        assert library.filepath.startswith('//') and path.is_relative_to(root) and path.is_file(), path
        files.append(path.relative_to(root).as_posix())
    return sorted(files)


character = open_scene(base / 'Dragon_M_v14.blend')
objects = {obj['component_id']: obj for obj in character.objects if obj.get('component_id')}
assert len(objects) == len([obj for obj in character.objects if obj.get('component_id')]) == 104
assert len(character.objects['M13_Rig'].data.bones) == 30
assert objects['A04']['M14 diaphragm guard, local mm'] == 1.75
assert character.objects['Bodice'].modifiers.get('M14 | Open fabric edges')
libraries = dependencies(base)
assert set(libraries) == {'base/' + name + '.blend' for name in
                          ('Dragon_M_v13', 'Fit_A04', 'Fit_E09', 'Fit_H09', 'Fit_Thorax')}
textures = {img.name: hashlib.sha256(img.packed_file.data).hexdigest()
            for img in bpy.data.images if img.type == 'IMAGE' and img.packed_file}
assert {'lace_rose.png', 'scale_net.png'} <= textures.keys()
codes = set(objects)
groups = {}
for system in sorted((base / 'systems').glob('*.blend')):
    scene = open_scene(system)
    ids = sorted(obj['component_id'] for obj in scene.objects)
    assert ids == sorted(c for c in codes if c.startswith(system.stem))
    assert dependencies(base) == ['parts/' + c + '.blend' for c in ids]
    groups[system.stem] = len(ids)
assert len(groups) == 10 and sum(groups.values()) == len(codes)
print(json.dumps(dict(parts=len(codes), bones=30, libraries=libraries, textures=textures, systems=groups)))
