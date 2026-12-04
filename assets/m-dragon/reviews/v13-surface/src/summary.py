"""Publish compact frame measurements and a human-readable organ-pair matrix."""
import csv
import json
import sys
from pathlib import Path

def load(path):
    return json.loads(path.read_text())

def main(release, qa):
    release, qa = (Path(release), Path(qa))
    poses = [load(qa / f'pose_{fr:03d}.json') for fr in (1, 25, 49, 73)]
    frames = [load(qa / 'motion' / f'{fr:03d}.json') for fr in range(1, 98)]
    assert [r['frame'] for r in frames] == list(range(1, 98))
    for pose in poses:
        motion = frames[pose['frame'] - 1]
        assert pose['pairs_tested'] == 5356
        for n, k in [('Body', 'body_self'), ('Inner', 'inner_self'), ('Outer', 'outer_self')]:
            assert pose['self_pairs'][n] == motion[k]
        assert pose['bare_and_wall_pairs']['Inner/Outer'] == motion['wall_pairs']
    headers = ['frame', 'body_self', 'inner_self', 'outer_self', 'wall_pairs']
    with (qa / 'motion.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=headers, extrasaction='ignore', lineterminator='\n')
        w.writeheader()
        w.writerows(frames)
    inventory = load(release / 'measurements/organs_001.json')
    interfaces = set(load(release / 'measurements/interfaces.json')['neutral_nearest_vertex_pair_measurements'])
    names = {k: v['name'] for k, v in inventory.items()}
    count = 0
    with (qa / 'contacts.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['代號 A', '部件 A', '代號 B', '部件 B', '站姿 1', '坐姿 25', '前彎 49', '收翼 73', '既有接口紀錄'])
        for pair in sorted(poses[0]['component_pairs']):
            a, b = pair.split('/')
            hits = [p['component_pairs'][pair] for p in poses]
            if any(hits):
                w.writerow([
                    a,
                    names[a],
                    b,
                    names[b],
                    *hits,
                    '已列定位接口' if pair in interfaces or b + '/' + a in interfaces else ''
                ])
                count += 1
    case_names = [
        '1_A04_E09',
        '1_A04_C01',
        '1_A04_C02',
        '1_A05_D09',
        '25_Body_H09',
        '49_Inner_Outer',
        '73_Body_Wing_Membrane.L',
        '73_Body_Wing_Membrane.R'
    ]
    import numpy as np
    selected = {}
    for case in case_names:
        h = np.load(qa / (case + '.npy'))
        xyz = np.column_stack([h[k] for k in 'xyz'])
        selected[case] = dict(
            count=len(h),
            minimum_m=xyz.min(0).tolist(),
            maximum_m=xyz.max(0).tolist(),
            mean_m=xyz.mean(0).tolist()
        )
    summary = {
        'sampled_frames': len(frames),
        'body_min_max': [min((r['body_self'] for r in frames)), max((r['body_self'] for r in frames))],
        'inner_self_frames': [r['frame'] for r in frames if r['inner_self']],
        'outer_self_frames': [r['frame'] for r in frames if r['outer_self']],
        'wall_crossings': {r['frame']: r['wall_pairs'] for r in frames if r['wall_pairs']},
        'pair_tests': sum((p['pairs_tested'] for p in poses)),
        'unique_pairs_crossing_in_any_pose': count,
        'selected_witnesses': selected
    }
    (qa / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('frames', len(frames), 'pairs', summary['pair_tests'], 'contacts', count)
if __name__ == '__main__':
    main(*sys.argv[1:3])
