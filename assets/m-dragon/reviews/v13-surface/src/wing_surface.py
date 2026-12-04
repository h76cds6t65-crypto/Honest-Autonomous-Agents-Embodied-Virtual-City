"""Area-weighted distance from the centroids of native wing membrane triangles to collision skin."""
import json, sys
from pathlib import Path
import numpy as np
from mathutils import Vector
release, cache, qa = map(Path, sys.argv[sys.argv.index('--') + 1:])
sys.path.insert(0, str(release.resolve() / 'tests'))
from geometry_checks import bvh

def quantile(x, area, q):
    order = np.argsort(x)
    w = np.cumsum(area[order])
    return float(x[order[min(len(order) - 1, np.searchsorted(w, q * w[-1]))]])
result = {}
for frame in [1, 25, 49, 73]:
    p = cache / 'surface' / str(frame)
    z = np.load(p / 'Inner.npz')
    tree = bvh(z['v'], z['f'])
    rows = {}
    for side in ['L', 'R']:
        s = np.load(p / f'Wing_Membrane.{side}.npz')
        triangles = s['v'][s['f']].astype('d')
        area = np.linalg.norm(np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1) * 0.5
        centers = triangles.mean(axis=1)
        distances = np.array([tree.find_nearest(Vector(c))[3] * 1000 for c in centers])
        np.save(qa / f'wing_{frame}_{side}_dist.npy', distances)
        imax = int(distances.argmax())
        rows[side] = dict(
            triangles=len(area),
            area_m2=float(area.sum()),
            median_mm=quantile(distances, area, 0.5),
            p95_mm=quantile(distances, area, 0.95),
            max_mm=float(distances[imax]),
            farthest_face=imax,
            farthest_center_m=centers[imax].tolist(),
            area_fraction_over_4mm=float(area[distances > 4].sum() / area.sum())
        )
    result[frame] = rows
(qa / 'wing_surface.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result[1]), flush=True)
