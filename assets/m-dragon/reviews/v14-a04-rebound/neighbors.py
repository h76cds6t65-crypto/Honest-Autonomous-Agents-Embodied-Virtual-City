"""Screen all 103 other meshes at fixed frame 97 against original and proposed A04 geometries."""
from pathlib import Path
import sys
import numpy as np
from compare import SAMPLES
from series import load,save,sha

def main(root,lab,out):
    sys.path.insert(0,str(root/'a04'))
    from audit import Check, load as read_model, geo, digest, bpy
    ck=Check(lab)
    model=root/'Dragon_M_v14_A04.blend'
    screen=load(root/'a04/results/screen.json')
    assert sha(model)==screen['input_sha256']
    proposal=load(lab/'candidate/extended.json')
    normal=load(lab/'normal/replay.json')
    for rows in (normal,proposal):
        assert [r['frame'] for r in rows['frames']]==list(range(97,196))
    assert sha(lab/'candidate/Pressure_A04.blend')==proposal['input_sha256']
    assert sha(root/'Pressure_A04.blend')==screen['fixture_sha256']==normal['input_sha256']
    sc,org=read_model(model,None)
    sc.frame_start,sc.frame_end=97,147
    sc.frame_set(97)
    dg=bpy.context.evaluated_depsgraph_get()
    rest=geo(org['A04'],dg)
    assert digest(*rest)==normal['initial_geometry_sha256']==proposal['initial_geometry_sha256']
    objects={}
    frames={}
    for fr in SAMPLES:
        with np.load(lab/f'candidate/cache/local_{fr}.npz') as z:
            assert np.array_equal(z['faces'],rest[1])
            control=z['contact_only']
            changed=z['distributed']
        with np.load(lab/f'normal/contact_only_{fr}.npz') as z:
            assert np.array_equal(z['world'],control)
        with np.load(lab/f'normal/distributed_{fr}.npz') as z:
            orig=z['world']
        if fr==97:
            assert all(np.array_equal(v,rest[0]) for v in (control,changed,orig))
        objects[fr]=[ck.mesh((v,rest[1])) for v in (control,orig,changed)]
        frames[fr]={}
    for code in sorted(set(org)-{'A04'}):
        ar=geo(org[code],dg)
        assert digest(*ar)==screen['frozen_world_mesh_sha256'][code]
        m=ck.mesh(ar)
        for fr in SAMPLES:
            a,b,c=objects[fr]
            row=[]
            for obj in (a,b,c):
                h=ck.e.check(obj,m,True)
                keys=np.unique(h['a'].astype('int64')*len(m.f)+h['b'])
                assert len(h)==len(keys)
                row.append(keys)
            if str(fr) in screen['frames']:
                saved=screen['frames'][str(fr)]
                assert saved['contact_only'][code]==len(row[0])
                assert saved['distributed'][code]==len(row[1])
            def delta(nums):
                return [len(nums),len(np.setdiff1d(nums,row[0],assume_unique=True)),len(np.setdiff1d(row[0],nums,assume_unique=True))]
            if any(len(x) for x in row):
                frames[fr][code]=dict(control=len(row[0]),original=delta(row[1]),direction=delta(row[2]))
    assert len(org)==104
    data=dict(input_sha256=screen['input_sha256'],original=screen['fixture_sha256'],
              direction=proposal['input_sha256'],fixed_at=97,other_meshes=len(org)-1,
              note='Only rows with at least one intersection shown. Each triple = total, added, removed vs contact_only at that frame. Frozen neighbors, no force feedback.',
              frames=frames)
    save(out/'neighbors.json',data)
    print('Checked',len(org)-1,'fixed parts at',SAMPLES,flush=True)
    for fr in SAMPLES:
        print(fr,len(frames[fr]),{k:v for k,v in frames[fr].items() if v['direction']!=v['original']},flush=True)
if __name__=='__main__':
    main(*map(lambda s:Path(s).resolve(),sys.argv[1:]))
