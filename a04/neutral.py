"""Disable only the native kidney probe path. Replay from the same simulation start."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import *

def run(model, out, cache, reference):
    sc, org = load(model,['A04','C01'],[KPROBE])
    sc.frame_start,sc.frame_end=97,147
    probe=bpy.data.objects[KPROBE]
    probe.animation_data_clear()
    probe.location.y=.8187999725341797
    results=json.loads(reference.read_text())
    sha = hashlib.sha256(model.read_bytes()).hexdigest()
    assert results['input_sha256']==sha and len(results['frames'])==51
    rows=[]
    for fr in range(97,148):
        sc.frame_set(fr)
        dg=bpy.context.evaluated_depsgraph_get()
        y_min=float(geo(probe,dg)[0][:,1].min()*1000)
        assert y_min>680
        v,f,mi=geo(org['A04'],dg)
        if fr==97:
            neutral=v.copy()
        a=results['frames'][fr-97]
        assert a['frame']==fr
        r=dict(frame=fr,probe_y_min_mm=y_min,no_load_peak_mm=float(np.linalg.norm(v-neutral,axis=1).max()*1000),
               loaded_peak_mm=a['A04']['peak_mm'])
        if fr in (97,108,113,114,119,147):
            with np.load(cache/f'kidney_{fr}_A04.npz') as access:
                assert np.array_equal(f,access['f']) and np.array_equal(mi,access['mi'])
                gap=(access['v'].astype('d')-v)*1000
                r['matched_max_mm']=float(np.linalg.norm(gap,axis=1).max())
                r['matched_rms_mm']=float(np.sqrt(np.mean((gap*gap).sum(axis=1))))
        rows.append(r)
        save(out,dict(input_sha256=sha,frames=rows))
        print(r,flush=True)

if __name__=='__main__':
    run(*map(Path,sys.argv[sys.argv.index('--')+1:]))
