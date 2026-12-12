"""Which transverse face pairs actually changed? Fixed H08/F03 from the six-frame screen."""
from pathlib import Path
import csv, io, sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import Check, load, digest, geo, save, bpy, np, json
from checkpoint import sha

def run(model,libs,cache,results):
    screen=json.loads((results/'screen.json').read_text())
    assert screen['input_sha256']==sha(model)
    ck=Check(libs)
    sc,org=load(model,['H08','F03'])
    sc.frame_start,sc.frame_end=97,147
    sc.frame_set(97)
    dg=bpy.context.evaluated_depsgraph_get()
    out=io.StringIO()
    writer=csv.writer(out,lineterminator='\n')
    writer.writerow(('frame','neighbor','change','A04_triangle','neighbor_triangle','x_mm','y_mm','z_mm'))
    data={}
    for code,obj in org.items():
        arr=geo(obj,dg)
        assert digest(*arr)==screen['frozen_world_mesh_sha256'][code]
        neighbor=ck.mesh(arr)
        first=None
        for fr in (114,147):
            sets={}
            with np.load(cache/f'local_{fr}.npz') as z:
                if first is None:
                    first=z['faces']
                assert np.array_equal(z['faces'],first)
                for k in ('contact_only','distributed'):
                    a=ck.mesh((z[k],first))
                    h=ck.e.check(a,neighbor,True)
                    pairs={(int(r['a']),int(r['b'])):tuple(float(r[t])*1000 for t in 'xyz') for r in h}
                    assert len(pairs)==len(h)==screen['frames'][str(fr)][k][code]
                    sets[k]=pairs
            old,new=sets['contact_only'],sets['distributed']
            common=old.keys() & new.keys()
            row={'contact_only':len(old),'distributed':len(new),'common':len(common)}
            for tag,points in [('added',new),('removed',old)]:
                diff=sorted(points.keys()-common)
                row[tag]=len(diff)
                row[tag+'_A04_triangles']=len({i for i,j in diff})
                row[tag+'_neighbor_triangles']=len({j for i,j in diff})
                for i,j in diff:
                    writer.writerow([fr,code,tag,i,j,*[f'{x:.6f}' for x in points[i,j]]])
            data.setdefault(str(fr),{})[code]=row
            print(fr,code,row,flush=True)
    path=results/'pairs.csv'
    tmp=path.with_suffix('.tmp')
    tmp.write_bytes(out.getvalue().encode('ascii'))
    tmp.replace(path)
    save(results/'pairs.json',dict(input_sha256=screen['input_sha256'],fixture_sha256=screen['fixture_sha256'],
        changes_sha256=sha(path),frames=data,
        note='Added in distributed or removed from contact_only at the same frame. Zero-based evaluated triangle indices. One strict intersection point per pair in world millimetres.'))

if __name__=='__main__':
    run(*map(Path,sys.argv[sys.argv.index('--')+1:]))
