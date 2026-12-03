"""Numeric tests in metres. Exact vertex welding is for measurement only."""
import numpy as np
from mathutils.bvhtree import BVHTree

PLANE_TOLERANCE = 1e-8
BARYCENTRIC_MARGIN = 1e-7

def normals(v, f):
    t = v[f]
    return np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])

def edges(f):
    stride = int(f.max()) + 1
    directed = np.concatenate((f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]))
    low, high = directed.min(axis=1), directed.max(axis=1)
    code = low.astype(np.int64)*stride + high
    keys, inv, counts = np.unique(code, return_inverse=True, return_counts=True)
    balance = np.bincount(inv, weights=np.where(directed[:, 0] < directed[:, 1], 1, -1))
    return dict(boundary=int((counts==1).sum()), nonmanifold=int((counts>2).sum()),
                winding_conflicts=int(((counts==2) & (balance!=0)).sum()))

def topology(v, f):
    _, remap = np.unique(v, axis=0, return_inverse=True)
    wf = remap.ravel()[f]
    canon, counts = np.unique(np.sort(wf, axis=1), axis=0, return_counts=True)
    a = np.linalg.norm(normals(v, f), axis=1) * .5
    raw = edges(f)
    welded = edges(wf) if len(np.unique(remap)) < len(v) else raw.copy()
    centered = v - v.mean(axis=0)
    volume = float(np.einsum('ij,ij->i', centered[f[:,0]], np.cross(centered[f[:,1]], centered[f[:,2]])).sum()/6e-6)
    return dict(vertices=len(v), faces=len(f), orphan_vertices=len(v)-len(np.unique(f)),
                exact_duplicate_vertices=len(v)-len(np.unique(remap)), duplicate_geometric_faces=int((counts-1).sum()),
                zero_area=int((a==0).sum()), area_min_mm2=float(a.min()*1e6), raw=raw, welded=welded,
                signed_mL=volume), wf

def bvh(v, f):
    return BVHTree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True, epsilon=0.0)

def dot(a, b):
    return np.einsum('ij,ij->i', a, b)

def edge_pierces(a, b):
    """An edge of A crosses the supporting plane and the open interior of triangle B."""
    u, v = b[:,1]-b[:,0], b[:,2]-b[:,0]
    n = np.cross(u, v)
    norm = np.linalg.norm(n, axis=1)
    n /= np.maximum(norm, 1.e-50)[:,None]
    perp = np.einsum('nij,nj->ni', a-b[:,0,None,:], n)
    crosses = np.zeros(len(a), bool)
    for i, j in ((0,1),(1,2),(2,0)):
        s, t = perp[:,i], perp[:,j]
        idx = np.flatnonzero(~crosses & (((s>PLANE_TOLERANCE)&(t<-PLANE_TOLERANCE))|((t>PLANE_TOLERANCE)&(s<-PLANE_TOLERANCE))))
        if not len(idx):continue
        frac = s[idx]/(s[idx]-t[idx])
        pt = a[idx,i] + frac[:,None]*(a[idx,j]-a[idx,i])-b[idx,0]
        uu, vv, nn = u[idx], v[idx], n[idx]
        w1 = dot(np.cross(pt,vv),nn)/norm[idx]
        w2 = dot(np.cross(uu,pt),nn)/norm[idx]
        crosses[idx] = (w1>BARYCENTRIC_MARGIN)&(w2>BARYCENTRIC_MARGIN)&(1-w1-w2>BARYCENTRIC_MARGIN)
    return crosses

def proper_hits(v, f, tree, w, g, other, same=None):
    cand = tree.overlap(other)
    if not cand:return np.empty((0,2),dtype=np.int32)
    pairs = np.array(cand,dtype=np.int32)
    if same is not None:
        pairs = pairs[pairs[:,0]<pairs[:,1]]
    hits = []
    for off in range(0,len(pairs),12000):
        c = pairs[off:off+12000]
        if same is not None:
            fst, snd = same[c[:,0]],same[c[:,1]]
            adjacent = np.any(fst[:,:,None]==snd[:,None,:],axis=(1,2))
            c = c[~adjacent]
        if not len(c):continue
        A, B = v[f[c[:,0]]], w[g[c[:,1]]]
        mask = edge_pierces(A,B) | edge_pierces(B,A)
        if np.any(mask):hits.append(c[mask])
    return np.concatenate(hits) if hits else np.empty((0,2),dtype=np.int32)

def self_test():
    a=np.array([[0,0,0],[.002,0,0],[0,.002,0.]],float)
    g=np.array([[0,1,2]],int)
    tests=[(np.array([[.0004,.0004,-.001],[.0004,.0004,.001],[.0008,.0007,.001]]),1),
           (a+np.array([0,0,.004]),0),(a,0),
           (np.array([[0,0,0],[0,0,.001],[0,.001,.001]]),0)]
    for b,count in tests:
        assert len(proper_hits(a,g,bvh(a,g),b,g,bvh(b,g)))==count
