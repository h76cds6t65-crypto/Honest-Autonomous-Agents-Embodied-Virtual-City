"""Complete the isolated three-face patch in the released right kidney without moving any vertex."""
import bmesh
import numpy as np


def close_patch(obj):
    tag = 'M14 | right kidney closed patch'
    if obj.get(tag):
        return
    source = obj.data
    if source.library or source.users > 1:
        obj.data = source.copy()
    mesh = obj.data
    before = np.empty(len(mesh.loops), 'i')
    mesh.loops.foreach_get('vertex_index', before)
    coordinate = np.empty(3*len(mesh.vertices), 'f')
    mesh.vertices.foreach_get('co', coordinate)
    original_face_count = len(mesh.polygons)
    edit = bmesh.new()
    try:
        edit.from_mesh(mesh)
        edit.faces.ensure_lookup_table()
        edit.verts.ensure_lookup_table()
        patch = [edit.faces[i] for i in (53326, 53327, 53328)]
        expected = [(24876, 24899, 24884), (24884, 24901, 24876), (24876, 24901, 24899)]
        assert [tuple(v.index for v in face.verts) for face in patch] == expected
        assert {face.material_index for face in patch} == {1}
        corners = tuple(edit.verts[i] for i in (24899, 24901, 24884))
        for a, b in zip(corners, corners[1:] + corners[:1]):
            edge = edit.edges.get((a, b))
            assert edge.is_boundary and len(edge.link_faces) == 1
            loop = edge.link_loops[0]
            assert loop.vert == b and loop.link_loop_next.vert == a
        face = edit.faces.new(corners)
        face.material_index, face.smooth = 1, patch[0].smooth
        for uv in edit.loops.layers.uv.values():
            lookup = {loop.vert: loop[uv].uv.copy() for side in patch for loop in side.loops}
            for loop in face.loops:
                loop[uv].uv = lookup[loop.vert]
        edit.to_mesh(mesh)
    finally:
        edit.free()
    mesh.update()
    after = np.empty(len(mesh.loops), 'i')
    mesh.loops.foreach_get('vertex_index', after)
    current = np.empty(3*len(mesh.vertices), 'f')
    mesh.vertices.foreach_get('co', current)
    assert np.array_equal(before, after[:-3]) and np.array_equal(after[-3:], [24899,24901,24884])
    assert len(mesh.polygons) == original_face_count + 1 and np.array_equal(current, coordinate)
    obj[tag] = 'One face across existing edges, kidney material. Three original faces retained.'
