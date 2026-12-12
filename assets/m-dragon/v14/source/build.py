"""Run in Blender 5.2.3 with the released M v13 open. Save a separate editable M v14."""
import math
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Quaternion
sys.path.insert(0, str(Path(__file__).resolve().parent))
from wing_openings import finish_openings
from diaphragm_clearance import set_clearance
from kidney_seam import close_patch
from form import step, puff, hip_lining, throat, pharynx, diaphragm, liver, trachea, vessel, vascular_parameters

output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
sc = bpy.context.scene
sc.render.use_simplify = True
sc.render.simplify_subdivision = 2
bpy.context.preferences.filepaths.save_version = 0
objs = bpy.data.objects
rig = objs['M13_Rig']
body = objs['Body']
scale = body.matrix_world.to_scale().x
org = {o['component_id']: o for o in sc.objects if o.get('component_id')}
assert len(org) == 104 and len(rig.data.bones) == 30 and abs(scale - .97853) < .0002


def coords(o):
    v = np.empty((len(o.data.vertices), 3), 'f')
    o.data.vertices.foreach_get('co', v.ravel())
    return v


def fit(o, field):
    assert abs(o.matrix_world.to_scale().x - scale) < .0001 and o.matrix_world.translation.length < .0001
    v = np.ascontiguousarray(field(coords(o) * scale) / scale, 'f')
    o.data.vertices.foreach_set('co', v.ravel())
    o.data.update()


def smooth(o, name, weights, iterations):
    group = o.vertex_groups.new(name=name)
    levels = np.rint(weights * 100).astype(int)
    for i in range(1, 101):
        ix = np.flatnonzero(levels == i)
        if len(ix):
            group.add(ix.tolist(), i / 100, 'REPLACE')
    m = o.modifiers.new(name, 'SMOOTH')
    m.vertex_group, m.factor, m.iterations = name, .74, iterations
    o.modifiers.move(len(o.modifiers) - 1, 1)


x, y, z = (coords(body) * scale).T
knee = step((.11 - abs(z - .55)) / .054) * step((.174 - abs(x)) / .038) * step((y + .034) / .072)
hip = step((.088 - abs(z - .977)) / .046) * step((.18 - abs(x)) / .055) * step((-.011 - y) / .054)
smooth(body, 'M14 | Knee and hip fold', np.maximum(knee, hip), 45)
smooth(body, 'M14 | Inner lip', step((.024 - abs(z - 1.634)) / .01) * step((.038 - abs(x)) / .014) * step((y + .068) / .019), 22)
nail = np.zeros(len(x), bool)
for poly in body.data.polygons:
    if poly.material_index == 1:
        nail[list(poly.vertices)] = True
toe = (~nail) * step((.052 - z) / .014) * step((z - .014) / .008) * step((.004 - y) / .018) * step((y + .055) / .014)
smooth(body, 'M14 | Interdigital folds', toe, 22)
for side in 'LR':
    fit(objs['Sleeve_Puff.' + side], puff)
for code, fn in dict(H09=hip_lining, A04=diaphragm, A05=trachea, E09=liver, D09=throat, D08=pharynx).items():
    fit(org[code], fn)
# Fit both diaphragm tissue layers about their shared transverse centre.
mesh = org['A04'].data
rest = coords(org['A04']).astype(np.float64)
center_xy = (rest[:, :2].max(axis=0) + rest[:, :2].min(axis=0)) * .5
rest[:, :2] = center_xy + .95 * (rest[:, :2] - center_xy)
mesh.vertices.foreach_set('co', np.ascontiguousarray(rest, 'f').ravel())
mesh.update()

for code in [*vascular_parameters, "B10"]:
    fit(org[code], lambda v, code=code: vessel(v, code))


def dye(names, rgb, label):
    mat = objs[names[0]].material_slots[0].material.copy()
    mat.name = 'M14 | ' + label
    s = np.asarray(rgb) / 255.
    c = (*np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4), 1)
    mat.diffuse_color = c
    for node in mat.node_tree.nodes:
        if node.type == 'BSDF_PRINCIPLED':
            node.inputs['Base Color'].default_value = c
    for name in names:
        slot = objs[name].material_slots[0]
        slot.link, slot.material = 'OBJECT', mat


dye(['Wing_Membrane.L', 'Wing_Membrane.R'], (160, 137, 184), 'Smoky lilac wing')
dye(['Apron_Ruffle'], (224, 217, 232), 'Ivory lilac lace')
dye(['Skirt_Ruffles_Black'], (59, 51, 64), 'Graphite violet hem')
action = rig.animation_data.action
bag = next(b for layer in action.layers for strip in layer.strips for b in strip.channelbags if b.slot_handle == rig.animation_data.action_slot_handle)
for side in 'LR':
    for prefix, fraction in [('wing', .4), ('wingtip', .8)]:
        path = rig.pose.bones[prefix + '.' + side].path_from_id('rotation_quaternion')
        curves = sorted([f for f in bag.fcurves if f.data_path == path], key=lambda f: f.array_index)
        old = Quaternion([c.evaluate(73) for c in curves])
        new = Quaternion().slerp(old, fraction)
        for f, value in zip(curves, new):
            k = next(k for k in f.keyframe_points if abs(k.co.x - 73) < .01)
            delta = value - k.co.y
            k.co.y = value
            k.handle_left.y += delta
            k.handle_right.y += delta
            f.update()

collision = bpy.data.collections['M13 | Skin collision']


def contact(o, label):
    o.modifiers.new(label, 'COLLISION')
    o.collision.use_culling = False
    o.collision.thickness_outer = .001
    o.collision.thickness_inner = .001


def ellipsoid(name, center, radii, sign, root=False):
    sides, rows = 32, 14
    def point(u, v, w):
        a, b, c = radii
        pos = [(center[0] + u * a + (v * .007 if root else 0)) * sign, center[1] + v * b,
               center[2] + w * c + (v * .006 if root else 0)]
        return (np.array(pos) / scale).tolist()
    verts = [point(0, 0, 1)]
    faces = []
    for j in range(1, rows):
        t = math.pi * j / rows
        for k in range(sides):
            a = 2 * math.pi * k / sides
            verts.append(point(math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t)))
    verts.append(point(0, 0, -1))
    for k in range(sides):
        nk = (k + 1) % sides
        faces.extend([(0, 1 + k, 1 + nk), (len(verts) - 1, 1 + (rows - 2) * sides + nk, 1 + (rows - 2) * sides + k)])
        for j in range(rows - 2):
            a = 1 + j * sides
            faces.append((a + k, a + sides + k, a + sides + nk, a + nk))
    if sign < 0:
        faces = [tuple(reversed(f)) for f in faces]
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    m.update()
    o = bpy.data.objects.new(name, m)
    collision.objects.link(o)
    o.parent = rig
    o.matrix_world = body.matrix_world.copy()
    o.vertex_groups.new(name='chest').add(list(range(len(verts))), 1, 'REPLACE')
    o.modifiers.new('Chest attachment', 'ARMATURE').object = rig
    o.hide_render = True
    o.hide_set(True)
    o.display_type = 'WIRE'
    return o


for side, sign in [('L', 1), ('R', -1)]:
    membrane, spar = (objs[p + side] for p in ('Wing_Membrane.', 'Wing_Bones.'))
    mid = membrane.copy()
    mid.name = 'M14 | Wing collision sheet.' + side
    collision.objects.link(mid)
    mid.hide_render = True
    mid.hide_set(True)
    mid.display_type = 'WIRE'
    mid.modifiers.remove(mid.modifiers['Solidify'])
    contact(mid, 'M14 | Two-sided wing contact')
    mid['collider_role'] = 'Membrane sheet, 1 mm contact margin per side'
    contact(spar, 'M14 | Wing spar contact')
    socket = ellipsoid('M14 | Wing socket.' + side, (.040, .129, 1.452), (.012, .028, .012), sign, True)
    nodes = bpy.data.node_groups['M13 | Anatomical field'].nodes
    node = next(n for n in nodes if n.type == 'OBJECT_INFO' and n.inputs['Object'].default_value == spar)
    node.inputs['Object'].default_value = socket
    cut = ellipsoid('M14 | Bodice wing opening.' + side, (.039, .121, 1.452), (.014, .038, .017), sign)
    mod = objs['Bodice'].modifiers.new('M14 | Wing opening ' + side, 'BOOLEAN')
    mod.operation, mod.solver, mod.object = 'DIFFERENCE', 'EXACT', cut
sc['M14 revision'] = 'Bare-body folds, tailored sleeves and bodice, wing sockets and sheets, thoracoabdominal fit'
sc['M14 poses'] = '1 stand / 25 sit / 49 bow / 73 fold / 97 stand / 97–147 kidney probe'
finish_openings(objs['Bodice'])
set_clearance(org['A04'],1.75)
close_patch(org['C02'])
print('SAVING', flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True, relative_remap=False)
