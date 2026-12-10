"""Collect native per-frame measurements, preserving unmeasured values as blank cells."""
import argparse
import csv
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('frame_directory', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--containment', action='store_true', help='also require all 97 frames of the 98 internal parts')
args = parser.parse_args()
args.output.mkdir(exist_ok=True, parents=True)


def read(name):
    return json.loads((args.frame_directory / name).read_text())


def write_csv(name, fields, rows):
    with (args.output / name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


motion, sheets = [], {}
for frame in range(1, 98):
    wall = read(f'walls_{frame:03}.json')
    clothes = read(f'clothes_{frame:03}.json')
    assert wall['frame'] == clothes['frame'] == frame
    pairs = clothes['pairs'].copy()
    openings = read(f'openings/{frame:03}.json')
    for target, count in openings.items():
        name = 'Body/Bodice' if target == 'Body' else 'Bodice/' + target
        pairs[name] = count
    motion.append({**wall, **pairs, **{'socket/spar.' + s: v for s, v in clothes['root'].items()}})
    if 'sheet' in clothes:
        sheets[frame] = clothes['sheet']
columns = list(dict.fromkeys(key for row in motion for key in row))
write_csv('motion.csv', ['frame'] + [key for key in columns if key != 'frame'], motion)
(args.output / 'wing_sheets.json').write_text(json.dumps(sheets, indent=1) + '\n')

if args.containment:
    rows = []
    ids = None
    for frame in range(1, 98):
        part_map = read(f'internal97/{frame:03}.json')
        if ids is None:
            ids = set(part_map)
        assert len(part_map) == 98 and set(part_map) == ids
        for code, (crosses, islands, outside) in sorted(part_map.items()):
            assert min(crosses, outside) >= 0 and 0 <= outside <= islands and islands > 0
            rows.append(dict(frame=frame, component_id=code, crossing_triangle_pairs=crosses,
                             connected_components=islands, outside_components=outside))
    write_csv('containment_motion.csv', list(rows[0]), rows)
