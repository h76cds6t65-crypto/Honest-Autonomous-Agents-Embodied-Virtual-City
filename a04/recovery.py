"""Trace the vertices above 0.1 mm at frame 147 through the two later snapshots."""
import json
import sys
from pathlib import Path
import numpy as np

def compute(cache,results):
    source=json.loads((results/'extended.json').read_text())
    frames=source['frames']
    assert [r['frame'] for r in frames]==list(range(97,196))
    with np.load(cache/'local_97.npz') as z:
        rest=z['distributed'].astype('d')
        faces=z['faces']
        assert np.array_equal(z['contact_only'],rest)
    report={}
    for fr in (147,171,195):
        with np.load(cache/f'local_{fr}.npz') as z:
            assert np.array_equal(z['faces'],faces)
            v=z['distributed'].astype('d')
            d=np.linalg.norm(v-rest,axis=1)*1000
            if fr==147:
                ids=np.flatnonzero(d>.1)
            err=np.linalg.norm(v-z['contact_only'],axis=1)*1000
            assert abs(d.max()-frames[fr-97]['distributed']['peak_mm'])<1e-9
            report[str(fr)]=dict(max_mm=float(d.max()),peak_vertex=int(np.argmax(d)),
                above_0_1_mm=int(np.count_nonzero(d>.1)),tracked_mm=d[ids].tolist(),
                tracked_max_mm=float(d[ids].max(initial=0)),max_gap_to_control_mm=float(err.max()))
    out=dict(input_sha256=source['input_sha256'],vertices=len(rest),
             selection='Zero-based vertices over 0.1 mm at 147, matched by index in tracked_mm',
             ids=ids.tolist(),frames=report)
    target=results/'recovery.json'
    tmp=target.with_suffix('.tmp')
    tmp.write_text(json.dumps(out,indent=1,allow_nan=False)+'\n')
    tmp.replace(target)
    print([(fr,r['above_0_1_mm'],r['max_mm'],r['tracked_max_mm'],r['max_gap_to_control_mm']) for fr,r in report.items()])

if __name__=='__main__':
    compute(*map(Path,sys.argv[1:]))
