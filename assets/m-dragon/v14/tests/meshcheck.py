"""Strict surface checks and four-pose pair inventories. Coordinates are in metres."""
import ctypes as ct
import itertools
import json
import sys
from pathlib import Path
import numpy as np
pointer = ct.c_void_p
hit_dtype = np.dtype([('a', 'i4'), ('b', 'i4'), ('x', 'f8'), ('y', 'f8'), ('z', 'f8')], align=True)

class Engine:

    def __init__(self, lib):
        self.lib = ct.CDLL(str(Path(lib).resolve()))
        for name, args, ret in [
            ('mesh_new', [pointer, pointer, ct.c_int], pointer),
            ('mesh_free', [pointer], None),
            ('scan_new', [pointer, pointer, ct.c_int], pointer),
            ('scan_count', [pointer], ct.c_int64),
            ('scan_copy', [pointer, pointer], None),
            ('scan_free', [pointer], None)
        ]:
            f = getattr(self.lib, name)
            f.argtypes = args
            f.restype = ret

    def check(self, a, b, record=False):
        s = self.lib.scan_new(a.tree, b.tree, record)
        try:
            n = self.lib.scan_count(s)
            if not record:
                return n
            h = np.empty(n, dtype=hit_dtype)
            if n:
                self.lib.scan_copy(s, h.ctypes.data)
            return h
        finally:
            self.lib.scan_free(s)

class Mesh:

    def __init__(self, e, v, f):
        self.e = e
        self.v = np.ascontiguousarray(v, 'f')
        self.f = np.ascontiguousarray(f, 'i')
        self.tree = e.lib.mesh_new(self.v.ctypes.data, self.f.ctypes.data, len(f))

    def __del__(self):
        if getattr(self, 'tree', None):
            self.e.lib.mesh_free(self.tree)

def read(e, p):
    with np.load(p) as z:
        return Mesh(e, z['v'], z['f'])

def controls(e):
    a = Mesh(e, [[0, 0, 0], [0.002, 0, 0], [0, 0.002, 0]], [[0, 1, 2]])
    b = Mesh(e, [[0.0004, 0.0004, -0.001], [0.0004, 0.0004, 0.001], [0.0008, 0.0007, 0.001]], [[0, 1, 2]])
    c = Mesh(e, a.v + [0, 0, 0.004], [[0, 1, 2]])
    ab = Mesh(e, np.vstack([a.v, b.v]), [[0, 1, 2], [3, 4, 5]])
    assert [e.check(a, b), e.check(a, c), e.check(a, a), e.check(ab, ab)] == [1, 0, 0, 1]

def islands(m):
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    v, inv = np.unique(m.v, axis=0, return_inverse=True)
    f = inv.ravel()[m.f]
    edges = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    code = edges.min(1).astype('int64') * len(v) + edges.max(1)
    keys, edgeinv, count = np.unique(code, return_inverse=True, return_counts=True)
    wind = np.bincount(edgeinv.ravel(), weights=np.where(edges[:, 0] < edges[:, 1], 1, -1))
    graph = sparse.csr_matrix((np.ones(len(keys), '?'), (keys // len(v), keys % len(v))), shape=(len(v), len(v)))
    n, c = connected_components(graph, directed=False)
    return (c[f[:, 0]], dict(
        islands=n,
        boundary=int(sum(count == 1)),
        nonmanifold=int(sum(count > 2)),
        winding_conflicts=int(sum((count == 2) & (wind != 0)))
    ))

def run(cache, qa, lib, frame):
    cache, qa = (Path(cache), Path(qa))
    e = Engine(lib)
    controls(e)
    surf = {p.stem: read(e, p) for p in sorted((cache / 'surface' / str(frame)).glob('*.npz'))}
    organs = {p.stem: read(e, p) for p in sorted((cache / 'organs' / str(frame)).glob('*.npz'))}
    assert len(organs) == 104 and len(surf) == 14
    same = {}
    top = {}
    pairs = {}
    raw = {}
    for k, m in surf.items():
        hit = e.check(m, m, True)
        same[k] = len(hit)
        if k in ['Body', 'Outer', 'Inner']:
            cluster, stats = islands(m)
            top[k] = stats
            if k == 'Body':
                leading = np.bincount(cluster).argmax()
                stats['main_self'] = int(np.sum((cluster[hit['a']] == leading) & (cluster[hit['b']] == leading)))
                stats['nail_related'] = len(hit) - stats['main_self']
                np.save(qa / f'{frame}_body.npy', hit)
    for a, b in itertools.combinations(surf, 2):
        if {a, b} & {'Outer', 'Inner'} and (not {a, b} <= {'Body', 'Inner', 'Outer'}):
            continue
        save = (a, b) == ('Inner', 'Outer') or (frame == 73 and a == 'Body' and b.startswith('Wing_Membrane'))
        h = e.check(surf[a], surf[b], save)
        pairs[a + '/' + b] = len(h) if save else h
        if save:
            np.save(qa / f'{frame}_{a}_{b}.npy', h)
    body = surf['Body']
    assert np.array_equal(body.v, organs['G08'].v) and np.array_equal(body.f, organs['G08'].f)
    for a, b in itertools.combinations(organs, 2):
        save = frame == 1 and (a, b) in [('A04', 'E09'), ('A04', 'C01'), ('A04', 'C02'), ('A05', 'D09')]
        h = e.check(organs[a], organs[b], save)
        raw[a + '/' + b] = len(h) if save else h
        if save:
            np.save(qa / f'{frame}_{a}_{b}.npy', h)
    body_vs = {}
    for k, m in organs.items():
        if k == 'G08':
            continue
        save = (frame, k) == (25, 'H09')
        h = e.check(body, m, save)
        body_vs[k] = len(h) if save else h
        if save:
            np.save(qa / '25_Body_H09.npy', h)
    result = dict(
        frame=frame,
        self_pairs=same,
        topology=top,
        bare_and_wall_pairs=pairs,
        bare_body_vs_components=body_vs,
        component_pairs=raw,
        pairs_tested=len(raw),
        pairs_crossing=sum((x > 0 for x in raw.values()))
    )
    (qa / f'pose_{frame:03d}.json').write_text(json.dumps(result, indent=1) + '\n')
    if frame == 1:
        summary = {}
        for a, b in [('A04', 'E09'), ('A04', 'C01'), ('A04', 'C02'), ('A05', 'D09')]:
            greatest = []
            for m in [organs[a], organs[b]]:
                c, _ = islands(m)
                tri = m.v[m.f].astype(float) - m.v.mean(0)
                vol = np.bincount(c, weights=np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])))
                greatest.append(Mesh(e, m.v, m.f[c == abs(vol).argmax()]))
            summary[a + '/' + b] = e.check(*greatest)
        m = organs['R05']
        _, s = islands(m)
        summary['R05'] = {**s, 'triangles': len(m.f), 'self_pairs': e.check(m, m)}
        (qa / 'selected_components.json').write_text(json.dumps(summary, indent=1) + '\n')
    print('pose', frame, same['Body'], top['Body']['main_self'], result['pairs_crossing'], flush=True)
if __name__ == '__main__':
    run(*sys.argv[1:4], int(sys.argv[4]))
