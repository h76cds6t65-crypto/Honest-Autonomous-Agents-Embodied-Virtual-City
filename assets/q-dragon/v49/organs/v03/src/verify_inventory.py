"""In register order, reopen the effective independent model and replay the two native engineering benchmarks."""
from pathlib import Path
import sys,json
import bpy,numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT.parent/'v02/src'),str(ROOT.parent/'v01/src')]
from repair_connections import asset
from common import SPEC,PORTS,digest,load,write,faces,meshpoints
from benches import run_test
from retest_saved import compare
def run(phase):
    geometry=load(ROOT.parent/'v01/src/component_geometry.json');base=load(ROOT.parent/'v01/qa/unit_trials.json')
    result={}
    for k,row in SPEC.items():
        file=asset(k);bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False);sc=bpy.context.scene
        assert sc['component_id']==k and not bpy.data.libraries
        parts=[ob for ob in sc.objects if ob.type=='MESH'];assert parts
        marks={ob['shared_connection'] for ob in sc.objects if ob.type=='EMPTY' and 'shared_connection' in ob}
        assert marks=={p['edge'] for p in PORTS[k]},k
        nf=nv=0
        for ob in parts:
            v=meshpoints(ob.data);f=faces(ob.data)
            assert np.isfinite(v).all() and len(f) and f.min()>=0 and f.max()<len(v),(k,ob.name)
            twice_area=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)
            assert np.all(twice_area>0),(k,ob.name)
            nf+=len(f);nv+=len(v)
        for i,case in enumerate(['single','retest']):
            actual=run_test(k,geometry[k],PORTS[k],i)['metrics'];compare(actual,base[k][case]['metrics'],k+'.'+case)
        result[k]=dict(name=row['name'],model=file.relative_to(ROOT.parent).as_posix(),sha256=digest(file),vertices=nv,
                        triangles=nf,meshes=len(parts),port_markers=len(marks),benchmarks_replayed=2)
        print('CHECKED',phase,k,flush=True)
    assert len(result)==96
    write(ROOT/'qa'/('inventory_'+phase+'.json'),result)
if __name__=='__main__':run(sys.argv[-1])
