# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Reference implementation for comparing correction offsets on stable mesh subsets.

Input positions are in metres. A label is a fixed 24-byte pair of float32 triples.
An identity test cannot infer cloth forces, material provenance after a cut or actual velocity.
"""
from collections import Counter
from math import dist, fsum, isfinite, sqrt


def unique(labels):
    counts = Counter(labels)
    if any(type(t) is not bytes or len(t) != 24 for t in counts):
        raise ValueError("two float32 triples required")
    return {t: i for i, t in enumerate(labels) if t != bytes(24) and counts[t] == 1}


def correspond(a, b, precut):
    """Zero, duplicated and newly generated labels cannot establish correspondence."""
    ia, ib = unique(a), unique(b)
    keys = sorted(ia.keys() & ib.keys() & set(precut))
    return [(ia[k], ib[k]) for k in keys]


def oriented_faces(faces, indices):
    rank = {int(v): i for i, v in enumerate(indices)}
    if len(rank) != len(indices):
        raise ValueError("non-injective map")
    count = Counter()
    for face in faces:
        if len(face) != 3:
            raise ValueError("triangle expected")
        if all(v in rank for v in face):
            tri = tuple(rank[v] for v in face)
            if len(set(tri)) < 3:
                continue
            i = tri.index(min(tri))
            count[tri[i:] + tri[:i]] += 1
    return {t for t, n in count.items() if n == 1}


def stable(fa, fb, pairs):
    a = oriented_faces(fa, [i for i, _ in pairs])
    b = oriented_faces(fb, [j for _, j in pairs])
    return a & b


def measure(start, corrected_start, end, corrected_end, pairs):
    def offset(x, y, i):
        if not 0 <= i < len(x) or len(x) != len(y) or len(x[i]) != 3 or len(y[i]) != 3:
            raise ValueError("invalid point")
        return [float(v) - float(u) for u, v in zip(x[i], y[i])]
    if not pairs or len({i for i, _ in pairs}) != len(pairs) or len({j for _, j in pairs}) != len(pairs):
        raise ValueError("nonempty bijection required on the measured subset")
    d = [1000 * dist(offset(start, corrected_start, i), offset(end, corrected_end, j))
         for i, j in pairs]
    if not all(map(isfinite, d)):
        raise ValueError("nonfinite distance")
    return dict(pairs=len(d), over_1mm=sum(x > 1.0 for x in d), max_mm=max(d),
                rms_mm=sqrt(fsum(x*x for x in d)/len(d)))


def controls():
    def require(ok):
        if not ok:
            raise ValueError("synthetic motion control")
    a,b,c,d,e = (bytes([i])*24 for i in range(1,6))
    match = correspond([a,b,c,d,d,e,bytes(24)], [c,a,b,d,e,bytes(24)], {a,b,c,d})
    require(match == [(0,1),(1,2),(2,0)])
    f = [(0,1,2)]
    require(stable(f, [(2,0,1)], match) == {(0,1,2)})
    require(not stable(f, [(1,0,2)], match))
    require(not stable(f, f+f, match))
    require(not stable(f, [(0,1,3)], match))
    x, y = [(0.,0.,0.)], [(1.,0.,0.)]
    require(measure(x, x, y, y, [(0,0)])["over_1mm"] == 0)
    require(measure(x, [(0.,0.001,0.)], y, y, [(0,0)])["over_1mm"] == 0)
    require(measure(x, [(0.,0.00101,0.)], y, y, [(0,0)])["over_1mm"] == 1)
    for bad in [[], [(0,0),(0,0)], [(-1,0)], [(1,0)]]:
        try:
            measure(x, x, y, y, bad)
        except ValueError:
            continue
        raise ValueError("invalid input accepted")
    return 12
