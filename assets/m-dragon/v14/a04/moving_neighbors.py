"""Replay native H08 and F03 against the same wall and probe as the A04 trial.
These objects see the shared field, not one another's reaction forces.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import Check, load, digest, geo, save, WALL, KPROBE, bpy, np, json
from build_fixture import S, FIELD
from checkpoint import HOLD, SEQ, sha

CODES=('H08','F03')

def run(model,libs,cache,results):
    screen=json.loads((results/'screen.json').read_text())
    local=json.loads((results/'local.json').read_text())
    assert screen['input_sha256']==sha(model)
    assert screen['fixture_sha256']==local['input_sha256']
    ck=Check(libs)
    sc,org=load(model,CODES,[KPROBE])
    sc.frame_start,sc.frame_end=97,147
    sc.render.fps=24
    pad=bpy.data.objects[KPROBE]
    pad.delta_location=(-.045/S-.0726800263, .036/S-.14436332881+.043*2.6, 1.250/S-1.175769806)
    assert bpy.data.objects[FIELD].modifiers[0].node_group.nodes['Object Info.010'].inputs['Object'].default_value==pad
    rest={}
    rows=[]
    for fr in SEQ:
        sc.frame_set(fr)
        dg=bpy.context.evaluated_depsgraph_get()
        p=geo(pad,dg)
        tip=float(p[0][:,1].min()*1000)
        assert abs(tip-local['frames'][fr-97]['probe_y_min_mm'])<1e-5
        row={'frame':fr,'probe_y_min_mm':tip}
        if fr in HOLD:
            w=geo(bpy.data.objects[WALL],dg)
            ck.wall(w)
            with np.load(cache/f'local_{fr}.npz') as z:
                for key,arr in [('wall',w[0]),('wall_faces',w[1]),('probe',p[0]),('probe_faces',p[1])]:
                    assert np.array_equal(z[key],arr), (fr,key)
                row['wall_and_probe_sha256']=digest(w[0],w[1],p[0],p[1])
                variants={k:ck.mesh((z[k],z['faces'])) for k in ('contact_only','distributed')}
        for code,o in org.items():
            v,f,m=geo(o,dg)
            if fr==97:
                assert digest(v,f,m)==screen['frozen_world_mesh_sha256'][code]
                rest[code]=v,f,m
            a,b,c=rest[code]
            assert np.array_equal(f,b) and np.array_equal(m,c)
            delta=(v.astype('d')-a)*1000
            entry=dict(peak_mm=float(np.linalg.norm(delta,axis=1).max()))
            if fr in HOLD:
                mesh=ck.mesh((v,f))
                entry.update(ck.boundary(mesh))
                for k,other in variants.items():
                    entry[k]=ck.e.check(other,mesh)
                    if fr==97:
                        assert entry[k]==screen['frames']['97'][k][code]
            row[code]=entry
        rows.append(row)
        save(results/'moving.json',dict(input_sha256=screen['input_sha256'],
             fixture_sha256=screen['fixture_sha256'],frames=rows))
        print(fr,*(row[c] for c in CODES),flush=True)

if __name__=='__main__':
    run(*map(Path,sys.argv[sys.argv.index('--')+1:]))
