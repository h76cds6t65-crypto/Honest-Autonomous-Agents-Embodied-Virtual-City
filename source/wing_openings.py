"""Keep the trimmed garment faces at the wing openings and remove the cutter's artificial walls."""
import sys
import bpy


def finish_openings(bodice):
    existing=bodice.modifiers.get('M14 | Open fabric edges')
    if existing:
        return
    cutters=[m for m in bodice.modifiers if m.type=='BOOLEAN' and m.name.startswith('M14 | Wing opening')]
    assert len(cutters)==2
    tag=bpy.data.materials.new('M14 | Wing opening cutter faces')
    for modifier in cutters:
        modifier.object.data.materials.clear()
        modifier.object.data.materials.append(tag)
        modifier.material_mode='TRANSFER'
    graph=bpy.data.node_groups.new('M14 | Remove wing opening cutter faces','GeometryNodeTree')
    graph.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    graph.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    begin=graph.nodes.new('NodeGroupInput')
    select=graph.nodes.new('GeometryNodeMaterialSelection')
    select.inputs['Material'].default_value=tag
    delete=graph.nodes.new('GeometryNodeDeleteGeometry')
    delete.domain='FACE'
    end=graph.nodes.new('NodeGroupOutput')
    begin.location=(-460,70);select.location=(-460,-80);delete.location=(-190,70);end.location=(40,70)
    graph.links.new(begin.outputs['Geometry'],delete.inputs['Geometry'])
    graph.links.new(select.outputs['Selection'],delete.inputs['Selection'])
    graph.links.new(delete.outputs['Geometry'],end.inputs['Geometry'])
    bodice.modifiers.new('M14 | Open fabric edges','NODES').node_group=graph


if __name__=='__main__':
    finish_openings(bpy.context.scene.objects['Bodice'])
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True,relative_remap=False)
