"""Check every evaluated component at a pose, keeping open seams and strict crossings separate."""
import csv
import sys
from pathlib import Path

import numpy as np
from meshcheck import Engine, Mesh, controls, islands

cache, library, out = map(Path, sys.argv[1:4])
engine = Engine(library)
controls(engine)
rows = []
for frame in map(int, sys.argv[4:]):
    files = sorted((cache / 'organs' / str(frame)).glob('*.npz'))
    assert len(files) == 104
    for file in files:
        with np.load(file) as archive:
            v, f = archive['v'], archive['f']
        assert len(v) and len(f) and np.isfinite(v).all() and f.min() >= 0 and f.max() < len(v)
        m = Mesh(engine, v, f)
        face_island, topology = islands(m)
        faces = v[f].astype('d')
        normals = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
        zero_area = int(np.count_nonzero(~np.any(normals, axis=1)))
        pairs = engine.check(m, m, True)
        within = int(np.count_nonzero(face_island[pairs['a']] == face_island[pairs['b']]))
        rows.append(dict(frame=frame, component_id=file.stem, vertices=len(v), triangles=len(f),
                         **topology, zero_area_faces=zero_area, transverse_self_pairs=len(pairs),
                         within_island_pairs=within, between_island_pairs=len(pairs)-within))
    print(frame, len(files), 'components', flush=True)
with out.open('w', newline='') as stream:
    writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
