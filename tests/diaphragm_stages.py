"""Export A04 before and after its contact modifier and its unchanged inner wall at four poses."""
from pathlib import Path
import sys
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import geo

model, out = map(Path, sys.argv[sys.argv.index('--')+1:])
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(model.resolve())) as (src, dst):
    name = next(n for n in src.objects if n.startswith('M13 A04 '))
    wallname = 'M13 | Inner skin'
    dst.objects = [name,wallname]
scene = bpy.context.scene
for obj in list(bpy.data.objects):
    scene.collection.objects.link(obj)
scene.render.use_simplify = True
scene.render.simplify_subdivision = 2
organ = bpy.data.objects[name]
contact = next(mod for mod in organ.modifiers if mod.type=='NODES' and 'contact' in mod.name.lower())
assert abs(organ['M14 diaphragm guard, local mm'] - 1.75) < 1e-7
for frame in (1,25,49,73):
    scene.frame_set(frame)
    for enabled, label in [(True,'contact'),(False,'before_contact')]:
        contact.show_viewport = enabled
        bpy.context.view_layer.update()
        v, f, mi = geo(organ)
        np.savez(out/f'{label}_{frame}.npz', v=v, f=f, mi=mi)
    contact.show_viewport = True
    bpy.context.view_layer.update()
    v, f, _ = geo(bpy.data.objects[wallname])
    np.savez(out/f'wall_{frame}.npz', v=v, f=f)
    print(frame, flush=True)
