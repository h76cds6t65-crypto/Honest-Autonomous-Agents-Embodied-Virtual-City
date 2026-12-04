"""Frame-by-frame check of the Body and both collision envelopes."""
import json, sys
from pathlib import Path
import bpy, numpy as np
release, qa, lib, first, last = sys.argv[sys.argv.index('--') + 1:]
release = Path(release).resolve()
qa = Path(qa)
qa.mkdir(exist_ok=True, parents=True)
sys.path[:0] = [str(release / 'tests'), str(Path(__file__).resolve().parent)]
from core import geo
from meshcheck import Engine, Mesh, controls
e = Engine(lib)
controls(e)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
names = ['Body', 'M13 | Inner skin', 'M13 | Outer envelope']
with bpy.data.libraries.load(str(release / 'Dragon_M_v13.blend'), link=False) as (src, dst):
    dst.objects = list(names)
for o in list(bpy.data.objects):
    if o.name not in sc.objects:
        sc.collection.objects.link(o)
sc.render.use_simplify = True
sc.render.simplify_subdivision = 2
for frame in range(int(first), int(last) + 1):
    sc.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    body, inner, outer = (Mesh(e, *geo(bpy.data.objects[n], dg)[:2]) for n in names)
    h = e.check(inner, outer, True)
    r = dict(
        frame=frame,
        body_self=e.check(body, body),
        inner_self=e.check(inner, inner),
        outer_self=e.check(outer, outer),
        wall_pairs=len(h)
    )
    if len(h):
        r['witness_xyz_m'] = np.column_stack([h[c] for c in 'xyz']).tolist()
    (qa / f'{frame:03d}.json').write_text(json.dumps(r) + '\n')
    print(frame, r['body_self'], r['wall_pairs'], flush=True)
    del body, inner, outer
