"""Compare A04's two replay meshes against the same H08/F03 meshes after release.
Arguments: v14 root, replay directory, output JSON. Run under the same bpy as replay.py.
"""
from pathlib import Path
import csv
import sys

root,run,out=map(lambda s:Path(s).resolve(),sys.argv[1:])
sys.path.insert(0,str(root/'a04'))
from audit import Check, load, digest, geo, save, bpy, np, json
from checkpoint import sha, MODELS, check_pairs

source=root/'a04'/'results'
control=json.loads((source/'screen.json').read_text())
old=json.loads((source/'pairs.json').read_text())
check_pairs(source/'pairs.csv',old,control)
doc=json.loads((source/'extended.json').read_text())
model=root/MODELS[1]
assert sha(model)==old['input_sha256']==control['input_sha256']
assert sha(root/MODELS[2])==old['fixture_sha256']==doc['input_sha256']
with (source/'pairs.csv').open() as fp:
    lookup={(r['neighbor'],int(r['A04_triangle']),int(r['neighbor_triangle'])):r['change']
            for r in csv.DictReader(fp) if r['frame']=='147'}
assert len(lookup)==20
ck=Check(run)
sc,org=load(model,['H08','F03'])
sc.frame_start,sc.frame_end=97,147
sc.frame_set(97)
dg=bpy.context.evaluated_depsgraph_get()
neighbors={}
for code,ob in org.items():
    ar=geo(ob,dg)
    assert digest(*ar)==control['frozen_world_mesh_sha256'][code]
    neighbors[code]=ck.mesh(ar)
frames={}
history={key:[] for key in sorted(lookup)}
with np.load(run/'extended/local_97.npz') as z:
    rest=z['distributed'].astype('d')
    f=z['faces']
    assert np.array_equal(rest,z['contact_only'])
for fr in (147,171,195):
    r=doc['frames'][fr-97]
    assert r['frame']==fr
    record={}
    with np.load(run/f'extended/local_{fr}.npz') as z:
        assert np.array_equal(f,z['faces'])
        meshes={}
        for k in ('contact_only','distributed'):
            v=z[k]
            distance=np.linalg.norm(v.astype('d')-rest,axis=1)*1000
            assert abs(distance.max()-r[k]['peak_mm'])<1e-8
            m=meshes[k]=ck.mesh((v,f))
            folds,_=ck.folds(m)
            assert folds==r[k]['folds']
            record[k]=dict(peak_mm=float(distance.max()),peak_vertex=int(distance.argmax()),
                           within=folds['within'],between=folds['between'])
    for code,other in neighbors.items():
        a,b=[{(code,int(r['a']),int(r['b'])) for r in ck.e.check(m,other,True)}
             for m in (meshes['contact_only'],meshes['distributed'])]
        marked={key for key in history if key[0]==code}
        if fr==147:
            assert marked==a^b
        for key in marked:
            value=('both' if key in a else 'added') if key in b else ('removed' if key in a else 'neither')
            if fr==147:
                assert value==lookup[key]
            history[key].append(value)
        record[code]=dict(contact_only=len(a),distributed=len(b),common=len(a&b),
                          added=len(b-a),removed=len(a-b),still_different=len(marked&(a^b)),
                          different_outside_147=sorted((i,j,'added' if (c,i,j) in b else 'removed')
                                                       for c,i,j in ((a^b)-marked)))
    frames[fr]=record
    print(fr,record,flush=True)
save(out,dict(model_sha256=old['input_sha256'],fixture_sha256=old['fixture_sha256'],
              source_pairs_sha256=old['changes_sha256'],source_sequence_sha256=sha(source/'extended.json'),
              fixed_neighbors_at=97,frames=frames,trace_order=[147,171,195],
              trace=[dict(neighbor=c,A04_triangle=i,neighbor_triangle=j,states=s)
                     for (c,i,j),s in history.items()]))
