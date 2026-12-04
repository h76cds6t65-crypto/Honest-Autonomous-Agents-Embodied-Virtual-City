"""Pose-only garment tests on the actual v13 armature. The loaded model is never saved."""
from pathlib import Path
import json, sys, math
import bpy
from mathutils import Quaternion
release, qa, lib = map(Path, sys.argv[sys.argv.index('--') + 1:])
sys.path[:0] = [str(release.resolve() / 'tests'), str(Path(__file__).resolve().parent)]
from core import geo
from meshcheck import Engine, Mesh
e = Engine(lib)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
moving = [f'{obj}.{side}' for obj in ('Wing_Membrane', 'Wing_Bones') for side in ['L', 'R']]
fixed = ['Body', 'Hair_Back', 'Hair_Back_Core', 'Skirt', 'Bodice', 'Sleeve_Puff.L', 'Sleeve_Puff.R']
with bpy.data.libraries.load(str((release / 'Dragon_M_v13.blend').resolve()), link=False) as (src, dst):
    dst.objects = moving + fixed
for obj in list(bpy.data.objects):
    if obj.name not in sc.objects:
        sc.collection.objects.link(obj)
sc.render.use_simplify = True
sc.render.simplify_subdivision = 2
sc.frame_set(73)
deps = bpy.context.evaluated_depsgraph_get()
r = bpy.data.objects['M13_Rig']
bases = {k: r.pose.bones[k].rotation_quaternion.copy() for k in ['wing.L', 'wing.R', 'wingtip.L', 'wingtip.R']}

def geometry(n):
    return Mesh(e, *geo(bpy.data.objects[n], deps)[:2])
static = {k: geometry(k) for k in fixed}
rows = {}
trials = [(1.0, d) for d in (0, 2, 4, 6, 8, 10, 12, 15, 18)] + [(factor, d) for factor in (0.9, 0.8, 0.7, 0.6, 0.5, 0.4) for d in (0, -6, 6)]
for amount, turn in trials:
    for side, sign in [('L', 1), ('R', -1)]:
        root = 'wing.' + side
        tip = 'wingtip.' + side
        b = r.pose.bones[root]
        rest = b.bone.matrix_local.to_quaternion()
        yaw = Quaternion((0, 0, 1), math.radians(turn * sign))
        b.rotation_quaternion = rest.inverted() @ yaw @ rest @ Quaternion().slerp(bases[root], amount)
        r.pose.bones[tip].rotation_quaternion = Quaternion().slerp(bases[tip], amount)
    bpy.context.view_layer.update()
    wings = {k: geometry(k) for k in moving}
    pairs = {a + '/' + b: e.check(m, n) for a, m in static.items() for b, n in wings.items()}
    ident = f'{round(100 * amount)}pct_{turn}deg'
    rows[ident] = pairs
    print(ident, pairs['Body/Wing_Membrane.L'], pairs['Body/Wing_Membrane.R'], flush=True)
assert rows['100pct_0deg']['Body/Wing_Membrane.L'] == 137
assert rows['60pct_0deg']['Body/Wing_Membrane.L'] == 0
(qa / 'wing_study.json').write_text(json.dumps(dict(frame=73, trials=rows), indent=1) + '\n')
