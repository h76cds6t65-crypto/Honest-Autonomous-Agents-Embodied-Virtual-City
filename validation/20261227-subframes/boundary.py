# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Order a small local geometric feature along a fixed, oriented source edge.

This describes ranks on the evaluated geometry. It never assigns material identity.
Positions are unprojected local mesh coordinates in metres.
"""
from math import dist, fsum, isfinite


def order_feature(points, ends, edges, origin, tip, expected=6):
    if len(points) != expected or len(set(ends)) != 2 or not set(ends) <= points.keys():
        raise ValueError("unexpected number of points or endpoints")
    for p in [*points.values(), origin, tip]:
        if len(p) != 3 or not all(map(isfinite, p)):
            raise ValueError("invalid coordinates")
    if dist(origin, tip) <= 1e-7:
        raise ValueError("degenerate source edge")
    tangent = tuple(b-a for a,b in zip(origin, tip))
    norm2 = fsum(v*v for v in tangent)
    def position(p):
        return fsum((a-b)*d for a,b,d in zip(p,origin,tangent))/norm2
    s = {k:position(p) for k,p in points.items()}
    order = sorted(points, key=s.get)
    if {order[0],order[-1]} != set(ends) or not 0 <= s[order[0]] < s[order[-1]] <= 1:
        raise ValueError("source edge endpoints")
    distances = [dist(points[k],[b+s[k]*d for b,d in zip(origin,tangent)]) for k in ends]
    if max(distances) > 1e-7:
        raise ValueError("endpoint off shared edge")
    links = {frozenset(pair) for pair in edges}
    for i,j in zip(order, order[1:]):
        if s[j]-s[i] <= 1e-5 or frozenset((i,j)) not in links:
            raise ValueError("tie or missing adjacency")
    return order, [s[i] for i in order], max(distances)


def controls():
    a,b=(0.,0.,0.),(.01,0.,0.)
    seq=[5,10,3,7,2,8]
    p={k:((j+1)*.001,0.,0.) for j,k in enumerate(seq)}
    ends=(5,8)
    e=list(zip(seq,seq[1:]))
    if order_feature(p,ends,e,a,b)[0]!=seq or order_feature(p,ends,e,b,a)[0]!=seq[::-1]:
        raise RuntimeError("renumbering or orientation")
    tests=[(p,ends,e[:-1],a,b),(p,(5,7),e,a,b),(p,ends,e,a,a),
           ({**p,8:(.006,.00001,0.)},ends,e,a,b),({**p,7:p[3]},ends,e,a,b),
           ({**p,9:p[8]},ends,e,a,b),({**p,3:(float("nan"),0.,0.)},ends,e,a,b),
           ({k:v for k,v in p.items() if k!=10},ends,e,a,b)]
    for args in tests:
        try:
            order_feature(*args)
        except ValueError:
            continue
        raise RuntimeError("bad correspondence accepted")
    return len(tests)

def relate(a, b, bound):
    """Unique order-preserving match of all points on the shorter trace.
    Bracketing endpoints must persist. One interior sample can remain unmatched.
    """
    from itertools import combinations
    if not 0 < bound < 1 or min(len(a),len(b)) < 3 or abs(len(a)-len(b)) > 1:
        raise ValueError('unsupported count change or bound')
    for s in (a,b):
        if any(not 0 <= x <= 1 for x in s) or any(j-i <= 1e-5 for i,j in zip(s,s[1:])):
            raise ValueError('non-monotonic')
    if len(a)<len(b):
        return [(j,i) for i,j in relate(b,a,bound)]
    solutions=[]
    for middle in combinations(range(1,len(a)-1),len(b)-2):
        pairs=list(zip((0,*middle,len(a)-1),range(len(b))))
        if all(abs(a[i]-b[j])<=bound for i,j in pairs):
            solutions.append(pairs)
    if len(solutions)!=1:
        raise ValueError('ambiguous or unsupported transition')
    return solutions[0]


def transition_controls():
    a=[.1,.2,.3,.4,.6,.8,.9]
    b=[.1,.2,.4,.6,.8,.9]
    if relate(a,b,.01)!=[(0,0),(1,1),(3,2),(4,3),(5,4),(6,5)]:
        raise RuntimeError('interior deletion')
    if relate(b,a,.01)!=[(j,i) for i,j in relate(a,b,.01)]:
        raise RuntimeError('insertion')
    for x,y in [(a,b[1:]),(a,b[::-1]),(a,[.1,.21,.42,.6,.8,.9]),
                ([.1,.2,.205,.4,.6,.8,.9],b),(a,[.2,.3,.4,.6,.8,.9])]:
        try:
            relate(x,y,.01)
        except ValueError:
            continue
        raise RuntimeError("invalid relation accepted")
    return 5
