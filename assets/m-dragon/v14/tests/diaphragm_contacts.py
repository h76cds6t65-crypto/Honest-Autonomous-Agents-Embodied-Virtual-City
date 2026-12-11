"""Count same-component A04 crossings by material and compare each stage to the actual inner wall."""
from pathlib import Path
import json
import sys
import numpy as np
from meshcheck import Engine, Mesh, controls, islands

folder, library, target = map(Path, sys.argv[1:4])
engine = Engine(library)
controls(engine)
report = {}
for frame in (1,25,49,73):
    with np.load(folder/f'wall_{frame}.npz') as data:
        wall = Mesh(engine, data['v'], data['f'])
    cases = {}
    for stage in ('before_contact','contact'):
        with np.load(folder/f'{stage}_{frame}.npz') as data:
            subject = Mesh(engine, data['v'], data['f'])
            slots = data['mi']
        hit = engine.check(subject, subject, True)
        face_island, _ = islands(subject)
        local = hit[face_island[hit['a']] == face_island[hit['b']]]
        material_pairs = np.sort(np.column_stack((slots[local['a']],slots[local['b']])),axis=1)
        kinds, counts = np.unique(material_pairs,axis=0,return_counts=True)
        cases[stage] = dict(
            crossing_inner_wall=engine.check(subject, wall),
            within_island_pairs=len(local),
            between_island_pairs=len(hit)-len(local),
            within_island_by_material={f'{int(i)}/{int(j)}':int(n) for (i,j), n in zip(kinds,counts)},
        )
    report[frame]=cases
target.write_text(json.dumps(dict(materials={'0':'muscle','1':'lining'}, frames=report),indent=1)+'\n')
