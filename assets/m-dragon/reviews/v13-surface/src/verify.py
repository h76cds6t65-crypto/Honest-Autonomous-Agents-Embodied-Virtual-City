"""Compare selected surface crossings to the independent Blender BVH used by v13."""
from pathlib import Path
import json, sys
import numpy as np
from mathutils import Vector
release, cache, out, lib = map(Path, sys.argv[sys.argv.index('--') + 1:])
sys.path[:0] = [str(release.resolve() / 'tests'), str(Path(__file__).resolve().parent)]
from meshcheck import Engine, Mesh, read
from geometry_checks import proper_hits, bvh, edge_pierces, self_test
self_test()
eng = Engine(lib)
checks = {}

def model(n, fr):
    mode = 'organs' if len(n) == 3 and n[1:].isdigit() else 'surface'
    return read(eng, cache / mode / str(fr) / (n + '.npz'))
for fr, a, b in [
    (1, 'A01', 'A02'),
    (1, 'A04', 'E09'),
    (25, 'Body', 'H09'),
    (6, 'Inner', 'Outer'),
    (49, 'Inner', 'Outer')
]:
    m, n = (model(a, fr), model(b, fr))
    x, y = (m.v.astype('d'), n.v.astype('d'))
    r = proper_hits(x, m.f, bvh(x, m.f), y, n.f, bvh(y, n.f))
    independent = set(map(tuple, r.tolist()))
    h = eng.check(m, n, True)
    orig = set(zip(h['a'].tolist(), h['b'].tolist()))
    plus = sorted(orig - independent)
    missing = sorted(independent - orig)
    narrow = []
    for i, j in plus:
        first = x[m.f[i]][None]
        second = y[n.f[j]][None]
        narrow.append(bool((edge_pierces(first, second) | edge_pierces(second, first))[0]))
    outrow = dict(
        blender_bvh=len(independent),
        double_precision_aabb=len(orig),
        only_double_aabb=plus,
        only_blender=missing,
        v13_predicate_on_extra=narrow
    )
    if (a, b) == ('Inner', 'Outer'):
        pos = np.column_stack([h[k] for k in 'xyz'])
        best = [(float('inf'), '') for _ in pos]
        for p in sorted((cache / 'surface' / str(fr)).glob('*.npz')):
            if p.stem in ('Inner', 'Outer'):
                continue
            z = np.load(p)
            tr = bvh(z['v'], z['f'])
            for i, pt in enumerate(pos):
                _, _, _, d = tr.find_nearest(Vector(pt))
                if d < best[i][0]:
                    best[i] = (d, p.stem)
            del tr
        outrow['wall_witnesses'] = [dict(xyz_m=pp.tolist(), nearest_native=k, distance_mm=d * 1000) for pp, (d, k) in zip(pos, best)]
    checks[f'{fr} {a}/{b}'] = outrow
    assert not missing and all(narrow)
    print('independent', fr, a, b, len(r), len(h), flush=True)
# The isolated mouth patch contains only Body triangles.
m = model('Body', 1)
t = m.v[m.f]
lo = np.array([-0.03, -0.07, 1.61])
hi = np.array([0.03, 0.004, 1.65])
f = m.f[np.all((t.min(1) <= hi) & (t.max(1) >= lo), 1)]
ii, local = np.unique(f, return_inverse=True)
local = local.reshape(-1, 3)
m = Mesh(eng, m.v[ii], local)
x = m.v.astype('d')
tree = bvh(x, m.f)
_, rm = np.unique(x, axis=0, return_inverse=True)
r = proper_hits(x, m.f, tree, x, m.f, tree, rm.ravel()[m.f])
n = eng.check(m, m)
assert len(r) == n
checks['1 Body / Body mouth patch'] = dict(
    blender_bvh=len(r),
    double_precision_aabb=n,
    bounds_m=[lo.tolist(), hi.tolist()]
)
(out / 'independent_checks.json').write_text(json.dumps(checks, indent=1) + '\n')
