"""Set diaphragm-specific contact clearance in the live rig. Other organs share their existing solver."""
import sys
import bpy


def set_clearance(obj, clearance_mm):
    modifier = next(m for m in obj.modifiers if m.type == 'NODES' and 'contact' in m.name.lower())
    wrapper = modifier.node_group
    if wrapper.name != 'M14 | Diaphragm contact':
        wrapper = wrapper.copy()
        wrapper.name = 'M14 | Diaphragm contact'
        modifier.node_group = wrapper
        nested = next(n for n in wrapper.nodes if n.type == 'GROUP')
        nested.node_tree = nested.node_tree.copy()
        nested.node_tree.name = 'M14 | Diaphragm recovery'
    graph = next(n.node_tree for n in wrapper.nodes if n.type == 'GROUP')
    guard = graph.nodes['Math.024']
    assert guard.operation == 'ADD' and guard.inputs[0].links[0].from_node.name == 'Math.022'
    guard.inputs[1].default_value = clearance_mm / 1000
    guard.label = 'Minimum diaphragm clearance (local metres)'
    obj['M14 diaphragm guard, local mm'] = clearance_mm


if __name__ == '__main__':
    target = next(o for o in bpy.context.scene.objects if o.get('component_id') == 'A04')
    set_clearance(target, float(sys.argv[sys.argv.index('--') + 1]))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath, compress=True, relative_remap=False)
