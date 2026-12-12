"""Test whether sharing contact displacement over existing mesh edges preserves wall clearance.
Use the pre-contact, post-contact and wall exports from diaphragm_stages.py. The trial meshes
are evaluated in world space at four poses and never write to the animated character.
"""
from pathlib import Path
import json
import sys
import numpy as np
from scipy.sparse import csr_matrix
from meshcheck import Engine, Mesh, controls, islands

stages, library, output = map(Path, sys.argv[1:4])
engine = Engine(library)
controls(engine)


def geometry(path):
    with np.load(path) as data:
        return data['v'], data['f']


def averaging_matrix(faces, n):
    edges = np.vstack([faces[:,[0,1]], faces[:,[1,2]], faces[:,[2,0]]])
    edges = np.unique(np.sort(edges,axis=1),axis=0)
    a,b = edges[edges[:,0]!=edges[:,1]].T
    i,j = np.r_[a,b], np.r_[b,a]
    nbs = np.bincount(i,minlength=n)
    assert (nbs>0).all()
    return csr_matrix((1.0/nbs[i], (i,j)),shape=(n,n))


def counts(v,f,wall):
    m=Mesh(engine,v,f)
    pairs=engine.check(m,m,True)
    ids,topology=islands(m)
    own=int(np.count_nonzero(ids[pairs['a']]==ids[pairs['b']]))
    return dict(crossing_inner_wall=engine.check(m,wall),within_island_pairs=own,
                between_island_pairs=len(pairs)-own,islands=topology['islands'],
                boundary_edges=topology['boundary'])


result={}
for frame in (1,25,49,73):
    raw,f=geometry(stages/f'before_contact_{frame}.npz')
    corrected,fc=geometry(stages/f'contact_{frame}.npz')
    assert np.array_equal(f,fc)
    wall=Mesh(engine,*geometry(stages/f'wall_{frame}.npz'))
    neighbor=averaging_matrix(f,len(raw))
    original=raw.astype('d')
    delta=corrected.astype('d')-original
    row={0:counts(corrected,f,wall)}
    for step in range(1,13):
        delta=.5*(delta + neighbor@delta)
        if step in (1,4,12):
            vertices=np.ascontiguousarray(original+delta,'f')
            row[step]=counts(vertices,f,wall)
    result[frame]=row
    print(frame,[(n,v['crossing_inner_wall'],v['within_island_pairs']) for n,v in row.items()],flush=True)
output.write_text(json.dumps(dict(half_weight=.5,iterations=[0,1,4,12],frames=result),indent=1)+'\n')
