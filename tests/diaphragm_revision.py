"""Compare released A04 meshes and merge freshly measured frames with the preceding release.
Arguments: previous package, corrected package, previous cache, corrected cache, A04 frame
folder, quarter-frame folder, all-98 control folder, previous download commit.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

previous, current, old_cache, new_cache, sequence, quarters, controls = map(Path, sys.argv[1:8])
previous_commit = sys.argv[8]
out = current / 'measurements'
before = previous / 'measurements'
frames = (1, 25, 49, 73)


def read(path):
    return json.loads(path.read_text())


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n')


def checksum(arrays):
    h = hashlib.sha256()
    for array in arrays:
        h.update(array.tobytes())
    return h.hexdigest()


def arrays(path):
    with np.load(path) as z:
        return [z[k] for k in ('v', 'f', 'mi')]


def neighbors(folder, frame):
    pairs = read(folder / f'pose_{frame:03}.json')['crossing_pairs']
    return {pair:n for pair,n in pairs.items() if 'A04' in pair.split('/')}


old_stage = read(before / 'diaphragm_fit.json')['frames']
new_stage = read(out / 'diaphragm_fit.json')['frames']
portability = read(out / 'portable.json')
assert not portability['mismatches'] and portability['mesh_pose_comparisons'] == 116
poses = {}
for frame in frames:
    relative = Path('organs') / str(frame)
    old_files = sorted((old_cache / relative).glob('*.npz'))
    new_files = sorted((new_cache / relative).glob('*.npz'))
    assert len(new_files) == 104 and [p.name for p in old_files] == [p.name for p in new_files]
    same = 0
    for f, g in zip(old_files, new_files):
        a, b = arrays(f), arrays(g)
        if f.stem != 'A04':
            assert all(np.array_equal(i,j) for i,j in zip(a,b)), (frame, f.name)
            same += 1
            continue
        assert (len(a[0]), len(a[1])) == (68516, 137024)
        assert a[0].shape == b[0].shape and not np.array_equal(a[0], b[0])
        assert np.array_equal(a[1], b[1]) and np.array_equal(a[2], b[2])
        delta = np.linalg.norm(a[0].astype('d') - b[0], axis=1) * 1000
        changed = dict(vertices=len(b[0]), triangles=len(b[1]), triangles_and_material_indices_identical=True,
                       old_world_mesh_sha256=checksum(a), new_world_mesh_sha256=checksum(b),
                       vertex_displacement_mm_median=float(np.median(delta)), vertex_displacement_mm_max=float(delta.max()))
    assert same == 103
    old_neighbors, new_neighbors = neighbors(before,frame), neighbors(out,frame)
    poses[frame] = dict(A04=changed, other_meshes_identical=same, other_organ_pairs_checked=103,
                        new_positive_pairs=sorted(set(new_neighbors)-set(old_neighbors)),
                        cleared_pairs=sorted(set(old_neighbors)-set(new_neighbors)),
                        neighbors_with_intersection={'before':old_neighbors, 'after':new_neighbors},
                        within_island_self_pairs={'before':old_stage[str(frame)]['contact']['within_island_pairs'],
                                                 'after':new_stage[str(frame)]['contact']['within_island_pairs']})

baseline_csv = before / 'containment_motion.csv'
with baseline_csv.open() as f:
    table = list(csv.DictReader(f))
columns = ('crossing_triangle_pairs','connected_components','outside_components')
assert len(table)==9506 and len({(r['component_id'],r['frame']) for r in table})==9506
old_at, new_at = {}, {}
current_rows = {}
for row in table:
    frame, code = int(row['frame']), row['component_id']
    old = [int(row[k]) for k in columns]
    if code == 'A04':
        measured = read(sequence/f'{frame:03}.json')[code]
        assert measured[1] == old[1] == 8
        if old[0] or old[2]:
            old_at[frame], new_at[frame] = old, measured
        row.update(zip(columns, measured))
    current_rows.setdefault(frame,{})[code] = [int(row[k]) for k in columns]
assert set(old_at) == {45,48}
for frame in range(45,49):
    assert read(controls/f'{frame:03}.json') == current_rows[frame]
subframe_data = {}
for tick in range(44*4,49*4+1):
    frame, remainder = divmod(tick,4)
    sample = f'{frame:03}' if not remainder else f'{frame:03}_{remainder}of4'
    subframe_data[f'{tick/4:.2f}'] = read(quarters/(sample+'.json'))['A04']
assert all(v == [0,8,0] for v in subframe_data.values())
assert all(len(parts)==98 for parts in current_rows.values()) and len(current_rows)==97
cross = sum(int(row[columns[0]]) for row in table)
outside = sum(int(row[columns[2]]) for row in table)
assert cross == outside == 0
with (out/'containment_motion.csv').open('w',newline='') as f:
    writer = csv.DictWriter(f,list(table[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(table)
motion = dict(frames=97, strict_parts=98, table_rows=len(table), newly_tested_A04_frames=97,
              other_parts_with_previous_97_frame_results=97, all_98_rerun_frames=[45,46,47,48],
              old_at_flagged_frames=old_at, new_at_flagged_frames=new_at,
              crossing_triangle_pairs=cross, outside_components=outside,
              quarter_frame_check=dict(range=[44,49],interval_frames=.25,samples=21,non_integer_samples=15,
                                       fields=list(columns),results=subframe_data))
report = dict(component='A04', previous_download_commit=previous_commit,
              previous_table_sha256=hashlib.sha256(baseline_csv.read_bytes()).hexdigest(),
              rest_fit=dict(width_and_depth_factor=.95, vertical_scale=1, local_clearance_mm=1.75,
                            pivot='centre of fitted rest mesh bounding box'),
              dependencies=portability['diaphragm_dependencies'], poses=poses, motion=motion)
write(out/'diaphragm_revision.json',report)
print('A04 revision',poses[1]['A04']['new_world_mesh_sha256'],cross,outside,flush=True)
