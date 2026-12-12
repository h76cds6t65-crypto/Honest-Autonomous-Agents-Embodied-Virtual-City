"""Compare original and candidate at the same four poses. Run once per file, in order."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import Check, load, digest, geo, save, WALL, bpy, np, hashlib, json

def run(model, libs, cache, target, phase):
    assert phase in ('baseline','candidate')
    out = cache/'pose_baseline.json'
    initial = {} if phase=='baseline' else json.loads(out.read_text())
    sc, org = load(model,None)
    assert len(org)==104
    ck = Check(libs)
    rows = {}
    for frame in (1,25,49,73):
        sc.frame_set(frame)
        dg = bpy.context.evaluated_depsgraph_get()
        w=geo(bpy.data.objects[WALL],dg)
        ck.wall(w)
        a=geo(org['A04'],dg)
        v,f,mi=a
        m=ck.mesh(a)
        fold, hit=ck.folds(m)
        area=np.cross(v[f[:,1]].astype('d')-v[f[:,0]], v[f[:,2]].astype('d')-v[f[:,0]])
        row=dict(A04=digest(*a),wall=digest(*w),topology_material=digest(f,mi),vertices=len(v),
                 triangles=len(f),zero_area=int(np.sum(~np.any(area,axis=1))),
                 **ck.boundary(m),**fold,neighbors={},other={})
        np.savez(cache/f'{phase}_{frame}.npz',v=v,f=f,mi=mi,hit=hit)
        for code in sorted(set(org)-{'A04'}):
            ar=geo(org[code],dg)
            other=ck.mesh(ar)
            row['other'][code]=digest(*ar)
            row['neighbors'][code]=ck.e.check(m,other)
        rows[str(frame)]=row
        save(cache/f'{phase}_{frame}.json',row)
        print(phase,frame,row['cross'],row['within'],len(row['other']),flush=True)
    pack=dict(input_sha256=hashlib.sha256(model.read_bytes()).hexdigest(),poses=rows)
    if phase=='baseline':
        save(out,pack)
        return
    results={}
    for k,row in rows.items():
        old=initial['poses'][k]
        stats={}
        oth=old['other']
        assert len(row['other'])==len(oth)==103
        stats['other_mesh_differences']=[c for c in oth if row['other'][c]!=oth[c]]
        stats['other_meshes_checked']=len(oth)
        stats['other_sha256']=oth
        stats['wall_unchanged']=old['wall']==row['wall']
        stats['same_faces_and_materials']=old['topology_material']==row['topology_material']
        stats['new_crossing_groups']=[c for c,n in row['neighbors'].items() if n and not old['neighbors'][c]]
        stats['cleared_groups']=[c for c,n in old['neighbors'].items() if n and not row['neighbors'][c]]
        for label,obj in [('baseline',old),('candidate',row)]:
            stats[label]={key:val for key,val in obj.items() if key!='other'}
        results[k]=stats
    save(target,dict(baseline=initial['input_sha256'],candidate=pack['input_sha256'],
        mesh_hash='SHA-256 of float32 world vertices, int32 triangle indices, int32 face material IDs, little endian',
        poses=results))

if __name__=='__main__':
    model, libs, cache, target, phase=sys.argv[sys.argv.index('--')+1:]
    run(Path(model),Path(libs),Path(cache),Path(target),phase)
