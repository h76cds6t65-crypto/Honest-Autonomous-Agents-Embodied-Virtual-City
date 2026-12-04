"""Blender --background --python extract.py -- RELEASE CACHE CATEGORY FRAME [FRAME ...]."""
import json
import sys
import re
from pathlib import Path
import bpy
import numpy as np
release, cache, category, *frames = sys.argv[sys.argv.index('--') + 1:]
release, cache = (Path(release).resolve(), Path(cache))
sys.path.insert(0, str(release / 'tests'))
from core import geo

def chosen(name):
    if category == 'organs':
        return bool(re.search('\\b[A-HJR]\\d{2}\\b', name))
    if category == 'surface':
        return name in bare or name in walls
    return not name.startswith('M13')
bare = {
    'Body',
    'Tail',
    *[f'{p}.{s}' for p in ('Eye', 'Ear', 'Horn', 'Wing_Bones', 'Wing_Membrane') for s in ('L', 'R')]
}
walls = {'M13 | Inner skin': 'Inner', 'M13 | Outer envelope': 'Outer'}
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
with bpy.data.libraries.load(str(release / 'Dragon_M_v13.blend'), link=False) as (src, dst):
    dst.objects = [name for name in src.objects if chosen(name)]
for obj in list(bpy.data.objects):
    if obj.name not in sc.objects:
        sc.collection.objects.link(obj)
sc.render.use_simplify = True
sc.render.simplify_subdivision = 2
for frame in list(map(int, frames)) or [1]:
    sc.frame_set(frame)
    deps = bpy.context.evaluated_depsgraph_get()
    dest = cache / category / str(frame)
    dest.mkdir(parents=True, exist_ok=True)
    meta = {}
    for obj in sorted(sc.objects, key=lambda o: o.name):
        if obj.type != 'MESH':
            continue
        code = obj.get('component_id')
        if category == 'organs' and (not code):
            continue
        if category == 'surface' and obj.name not in bare | walls.keys():
            continue
        if category == 'dress' and (obj.name.startswith('M13') or code or obj.hide_render):
            continue
        key = code if category == 'organs' else walls.get(obj.name, obj.name)
        v, f, mi = geo(obj, deps)
        np.savez(dest / (key + '.npz'), v=v, f=f, mi=mi)
        oe = obj.evaluated_get(deps)
        meta[key] = {'name': obj.name, 'colors': [list(slot.material.diffuse_color)[:3] if slot.material else [0.7, 0.7, 0.7] for slot in oe.material_slots]}
    assert category != 'organs' or len(meta) == 104
    if frame == 1:
        (dest.parent / 'objects.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(category, frame, len(meta), flush=True)
