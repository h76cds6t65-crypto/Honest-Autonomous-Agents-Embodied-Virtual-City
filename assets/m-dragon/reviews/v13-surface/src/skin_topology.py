import json, sys
from pathlib import Path
import numpy as np
from meshcheck import Engine, Mesh, islands
cache, qa, lib = map(Path, sys.argv[1:4])
e = Engine(lib)
stats = {}
for frame in (1, 25, 49, 73):
    z = np.load(cache / 'surface' / str(frame) / 'Body.npz')
    m = Mesh(e, z['v'], z['f'])
    c, s = islands(m)
    big = np.bincount(c).argmax()
    v, iv = np.unique(m.v, axis=0, return_inverse=True)
    wf = iv.ravel()[m.f]
    t = m.v[m.f].astype('d')
    n = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    s.update(
        vertices=len(m.v),
        faces=len(m.f),
        welded_vertices=len(v),
        zero_area_triangles=int(np.sum(n == 0)),
        duplicate_geom_faces=len(m.f) - len(np.unique(np.sort(wf, 1), axis=0)),
        main_skin_faces=int(np.sum(c == big)),
        satellite_material_slots=sorted((int(k) for k in np.unique(z['mi'][c != big]))),
        satellite_faces_per_island=sorted((int(x) for i, x in enumerate(np.bincount(c)) if i != big))
    )
    h = np.load(qa / f'{frame}_body.npy')
    main_hit = (c[h['a']] == big) & (c[h['b']] == big)
    s['main_self'] = int(main_hit.sum())
    s['nail_related'] = int((~main_hit).sum())
    stats[frame] = s
(qa / 'white_body_topology.json').write_text(json.dumps(stats, indent=2) + '\n')
