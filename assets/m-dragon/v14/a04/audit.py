"""Measure evaluated native meshes. Use the original release's C/C++ checks."""
from pathlib import Path
import sys, json, hashlib, ctypes as ct
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tests'))
from core import geo
from meshcheck import Engine, Mesh, controls, islands

WALL = 'M13 | Inner skin'
KPROBE = 'M13 | Left kidney pressure probe'


def digest(*arrays):
    h = hashlib.sha256()
    for arr in arrays:
        h.update(np.ascontiguousarray(arr).tobytes())
    return h.hexdigest()


def save(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False)+'\n')
    tmp.replace(path)


def load(path, codes, extras=()):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    with bpy.data.libraries.load(str(Path(path).resolve())) as (src, dst):
        ids = {n[4:7]: n for n in src.objects if n.startswith('M13 ') and n[5:7].isdigit() and n[7:10]==' | '}
        assert len(ids) == 104
        if codes is None:
            codes = sorted(ids)
        names = [ids[k] for k in codes] + [WALL, *extras]
        assert all(name in src.objects for name in names)
        dst.objects = list(names)
    for o in list(bpy.data.objects):
        if o.name not in sc.objects:
            sc.collection.objects.link(o)
    sc.render.use_simplify = True
    sc.render.simplify_subdivision = 2
    return sc, {k:bpy.data.objects[ids[k]] for k in codes}


def parity(tree, point, direction):
    p, d = Vector(point), Vector(direction).normalized()
    for i in range(256):
        hit = tree.ray_cast(p, d)[0]
        if hit is None:
            return i % 2
        p = hit + .00000045*d
    raise RuntimeError('ray did not leave')


def inside(tree, p):
    a = parity(tree, p, (.91373,.31749,.25491))
    b = parity(tree, p, (.7321,-.4618,.5173))
    return a if a == b else parity(tree, p, (-.351,.764,-.542))


class Check:
    def __init__(self, libs):
        self.e = Engine(libs/'check.so')
        controls(self.e)
        self.reps = ct.CDLL(str((libs/'components.so').resolve())).reps
        self.reps.argtypes = [ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p]
        self.reps.restype = ct.c_int

    def mesh(self, arrays):
        v,f = arrays[:2]
        assert len(v) and len(f) and f.min()>=0 and f.max()<len(v) and np.isfinite(v).all()
        return Mesh(self.e,v,f)

    def wall(self, arrays):
        self.surface = self.mesh(arrays)
        v, f = arrays[:2]
        self.tree = BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)

    def boundary(self, m):
        ix = np.empty(len(m.v),'i')
        n = self.reps(len(m.v),len(m.f),m.f.ctypes.data,ix.ctypes.data)
        assert n>0
        return dict(cross=self.e.check(m,self.surface),blocks=n,
                    outside=sum(not inside(self.tree,m.v[i]) for i in ix[:n]))

    def folds(self, m):
        hit = self.e.check(m,m,True)
        ids, top = islands(m)
        same = hit[ids[hit['a']]==ids[hit['b']]]
        return dict(within=len(same),between=len(hit)-len(same),**top),same


def trial(model, libs, out, cache):
    sc, org = load(model, ['A04','C01'], [KPROBE])
    sc.frame_start, sc.frame_end = 97,147
    ck = Check(libs)
    rows, rest = [], {}
    model_sha = hashlib.sha256(model.read_bytes()).hexdigest()
    for fr in range(97,148):
        sc.frame_set(fr)
        dg = bpy.context.evaluated_depsgraph_get()
        wall = geo(bpy.data.objects[WALL],dg)
        ck.wall(wall)
        row = dict(frame=fr)
        meshes = {}
        for code,o in org.items():
            arrays = geo(o,dg)
            v, f, mi = arrays
            m = meshes[code] = ck.mesh(arrays)
            if fr == 97:
                rest[code] = arrays
            neutral, nf, nm = rest[code]
            assert np.array_equal(f,nf) and np.array_equal(mi,nm) and neutral.shape == v.shape
            row[code] = dict(**ck.boundary(m),
                peak_mm=float(np.max(np.linalg.norm(v-neutral,axis=1))*1000),
                shortening_y_mm=float((np.ptp(neutral[:,1])-np.ptp(v[:,1]))*1000))
            if fr in (97,108,113,114,119,147):
                row[code]['fixed_shape_cross'] = ck.e.check(ck.mesh(rest[code]),ck.surface)
                np.savez(cache/f'kidney_{fr}_{code}.npz',v=v,f=f,mi=mi)
        row['A04_C01_cross'] = ck.e.check(meshes['A04'],meshes['C01'])
        if fr in (97,108,114,119,147):
            p = geo(bpy.data.objects[KPROBE],dg)[0]
            row['probe_y_min_mm'] = float(p[:,1].min()*1000)
            np.savez(cache/f'kidney_{fr}_wall.npz',v=wall[0],f=wall[1])
        rows.append(row)
        save(out, dict(input_sha256=model_sha,frames=rows))
        print(fr, row['A04'], row['C01'], row['A04_C01_cross'], flush=True)


if __name__ == '__main__':
    model, libs, out, cache = map(Path,sys.argv[sys.argv.index('--')+1:])
    cache.mkdir(exist_ok=True,parents=True)
    trial(model,libs,out,cache)
