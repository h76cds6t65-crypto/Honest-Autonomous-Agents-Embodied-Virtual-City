"""Screen local A04 geometry against all other parts frozen at the registered starting pose.
This does not simulate reciprocal force or other organs responding to the test pad.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import np, load, Check, digest, geo, save, bpy, hashlib, json

model,libs,cache,results=map(Path,sys.argv[sys.argv.index('--')+1:])
ck=Check(libs)
sc,org=load(model,None)
sc.frame_start,sc.frame_end=97,147
sc.frame_set(97)
dg=bpy.context.evaluated_depsgraph_get()
rest=geo(org['A04'],dg)
local=json.loads((results/'local.json').read_text())
assert digest(*rest)==local['initial_geometry_sha256']
assert len(local['frames'])==51
frames=(97,108,114,119,120,147)
samples={}
for fr in frames:
    with np.load(cache/f'local_{fr}.npz') as z:
        assert np.array_equal(rest[1],z['faces'])
        for key in ('contact_only','distributed'):
            samples[fr,key]=ck.mesh((z[key],z['faces']))
assert np.array_equal(rest[0],samples[97,'distributed'].v)
frozen={}
rows={str(fr):{'contact_only':{},'distributed':{}} for fr in frames}
for code in sorted(set(org)-{'A04'}):
    data=geo(org[code],dg)
    frozen[code]=digest(*data)
    fixed=ck.mesh(data)
    for (fr,key),a in samples.items():
        rows[str(fr)][key][code]=ck.e.check(a,fixed)
assert len(frozen)==103
base=rows['97']['distributed']
assert base==rows['97']['contact_only']
for fr,row in rows.items():
    for key in ('contact_only','distributed'):
        hits=row[key]
        row[key+'_new']=[code for code in hits if hits[code] and not base[code]]
        row[key+'_cleared']=[code for code in hits if not hits[code] and base[code]]
    print(fr,row['distributed_new'],row['distributed_cleared'],flush=True)
save(results/'screen.json',dict(input_sha256=hashlib.sha256(model.read_bytes()).hexdigest(),
     fixture_sha256=local['input_sha256'],target='other 103 components held fixed at frame 97',
     frozen_world_mesh_sha256=frozen,frames=rows))
