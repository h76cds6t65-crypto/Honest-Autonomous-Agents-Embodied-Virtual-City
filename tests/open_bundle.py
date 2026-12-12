"""Open the extracted character and each system from their actual relative libraries."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import geo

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
assert len(objects['C02'].data.polygons) == 80574 and objects['C02'].get('M14 | right kidney closed patch')
assert character.objects['Bodice'].modifiers.get('M14 | Open fabric edges')
libraries = dependencies(base)
assert set(libraries) == {'base/' + name + '.blend' for name in
                          ('Dragon_M_v13', 'Fit_A04', 'Fit_E09', 'Fit_H09', 'Fit_Thorax')}
textures = {img.name: hashlib.sha256(img.packed_file.data).hexdigest()
            for img in bpy.data.images if img.type == 'IMAGE' and img.packed_file}
assert {'lace_rose.png', 'scale_net.png'} <= textures.keys()
codes = set(objects)
kidney = json.loads((base/'measurements/right_kidney.json').read_text())['1']
diaphragm = json.loads((base/'measurements/diaphragm_revision.json').read_text())['poses']['1']['A04']
expected_parts = {
    'C02': (40644, 80574, kidney['world_mesh_sha256']),
    'A04': (diaphragm['vertices'], diaphragm['triangles'], diaphragm['new_world_mesh_sha256']),
}


def check_part(scene, code):
    organ = next(o for o in scene.objects if o.get('component_id') == code)
    vertices, faces, slots = geo(organ)
    n_vertices, n_faces, expected = expected_parts[code]
    assert (len(vertices), len(faces)) == (n_vertices, n_faces)
    digest = hashlib.sha256()
    for data in (vertices, faces, slots):
        digest.update(data.tobytes())
    assert digest.hexdigest() == expected, code


for code in expected_parts:
    check_part(open_scene(base/'parts'/(code + '.blend')), code)
groups = {}
for system in sorted((base / 'systems').glob('*.blend')):
    scene = open_scene(system)
    ids = sorted(obj['component_id'] for obj in scene.objects)
    assert ids == sorted(c for c in codes if c.startswith(system.stem))
    assert dependencies(base) == ['parts/' + c + '.blend' for c in ids]
    for code in expected_parts:
        if code in ids:
            check_part(scene, code)
    groups[system.stem] = len(ids)
assert len(groups) == 10 and sum(groups.values()) == len(codes)
print(json.dumps(dict(parts=len(codes), bones=30, libraries=libraries, textures=textures, systems=groups, standing_sha256={c:v[2] for c,v in expected_parts.items()})))
