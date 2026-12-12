"""Make a separate rigged A04 contact candidate from the pinned M14 master."""
from pathlib import Path
import hashlib
import sys
import bpy

MASTER = '67340acfa45f3867dbf92ce2deb6d0fc47b844ceb29b0450cdd49901531d1c37'
LIVE = 'Dragon_M_v14_A04.blend'
WALL = 'M13 | Inner skin'


def load_master(path):
    path = Path(path).resolve()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == MASTER
    assert bpy.app.version[:3] == (5, 2, 3)
    bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False, load_ui=True)
    sc = bpy.context.scene
    assert len({o.get('component_id') for o in sc.objects if o.get('component_id')}) == 104
    assert len(sc.objects['M13_Rig'].data.bones) == 30
    return next(o for o in sc.objects if o.get('component_id') == 'A04')


def connect(g, target, value):
    if isinstance(value, bpy.types.NodeSocket):
        g.links.new(value, target)
    else:
        target.default_value = value


def operation(g, op, a, b, x, y, vector=False):
    node = g.nodes.new('ShaderNodeVectorMath' if vector else 'ShaderNodeMath')
    node.operation = op
    node.location = x, y
    connect(g, node.inputs[0], a)
    connect(g, node.inputs['Scale' if op == 'SCALE' else 1], b)
    return node.outputs[0]


def share(obj):
    assert [m.type for m in obj.modifiers] == ['ARMATURE', 'NODES', 'WELD']
    mod = obj.modifiers[1]
    assert mod.node_group.name == 'M14 | Diaphragm contact'
    # Both node groups have an A04-specific copy. Never modify other organs' solver.
    wrapper = mod.node_group.copy()
    wrapper.name = 'M14 | A04 shared displacement'
    mod.node_group = wrapper
    nested = next(n for n in wrapper.nodes if n.type == 'GROUP')
    g = nested.node_tree.copy()
    g.name = 'M14 | A04 recovery with edge averaging'
    nested.node_tree = g
    assert abs(g.nodes['Math.024'].inputs[1].default_value - .00175) < 1e-9
    dest = g.nodes['Set Position'].inputs['Offset']
    raw = dest.links[0].from_socket
    assert raw.node.name == 'Vector Math.022'
    x, y = raw.node.location
    near = g.nodes.new('GeometryNodeInputMeshVertexNeighbors')
    near.location = x + 230, y - 360
    degree = near.outputs['Vertex Count']
    blur = g.nodes.new('GeometryNodeBlurAttribute')
    blur.location = x + 230, y - 40
    blur.data_type = 'FLOAT_VECTOR'
    connect(g, blur.inputs['Value'], raw)
    blur.inputs['Iterations'].default_value = 1
    blur.inputs['Weight'].default_value = 1.
    # Uniform Blur includes the point itself. Use (d+1)/(2d) to get
    # 0.5 * raw + 0.5 * mean(other vertices on incident edges).
    num = operation(g, 'ADD', degree, 1., x+460, y-335)
    den = operation(g, 'MULTIPLY', degree, 2., x+460, y-520)
    weight = operation(g, 'DIVIDE', num, den, x+665, y-380)
    diff = operation(g, 'SUBTRACT', blur.outputs['Value'], raw, x+480, y-35, True)
    adj = operation(g, 'SCALE', diff, weight, x+865, y-80, True)
    final = operation(g, 'ADD', raw, adj, x+1070, y-80, True)
    final.node.label = 'Share displacement once before Weld'
    connect(g, dest, final)
    g.nodes['Set Position'].location = x+1300, y+120
    g.nodes['Group Output'].location = x+1520, y+120
    obj['A04 contact trial'] = 'One half own / one half one-ring mean, before Weld'
    return g


def save(path):
    path = Path(path).resolve()
    assert path != Path(bpy.data.filepath).resolve()
    assert len(bpy.data.libraries) == 5
    for lib in bpy.data.libraries:
        assert lib.filepath.startswith('//base/') and (path.parent/lib.filepath[2:]).is_file()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=False)
    print('saved', path.name, path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == '__main__':
    source, target = sys.argv[sys.argv.index('--')+1:]
    assert Path(target).name == LIVE
    obj = load_master(source)
    share(obj)
    save(target)
