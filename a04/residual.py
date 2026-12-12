"""Measure Euclidean displacement of matching A04 vertices in the saved slice frames."""
from pathlib import Path
import json, sys
import numpy as np
from checkpoint import HOLD

def report(cache,results):
    data=json.loads((results/'local.json').read_text())
    seq=data['frames']
    assert [x['frame'] for x in seq]==list(range(97,148))
    start=np.load(cache/'local_97.npz')
    rest=start['distributed'].astype('d')
    assert np.array_equal(rest,start['contact_only'])
    rows={}
    for fr in HOLD:
        row={}
        with np.load(cache/f'local_{fr}.npz') as z:
            assert np.array_equal(z['faces'],start['faces'])
            for stage in ('contact_only','distributed'):
                delta=(z[stage].astype('d')-rest)*1000
                d=np.linalg.norm(delta,axis=1)
                i=int(np.argmax(d))
                assert abs(d[i]-seq[fr-97][stage]['peak_mm'])<1e-9
                row[stage]={'max_mm':float(d[i]),'rms_mm':float(np.sqrt(np.mean(d*d))),
                    'median_mm':float(np.median(d)),'p95_mm':float(np.quantile(d,.95)),
                    'p99_mm':float(np.quantile(d,.99)),'above_0_1_mm':int(sum(d>.1)),
                    'above_0_5_mm':int(sum(d>.5)),'peak_vertex_zero_based':i,
                    'original_world_mm':(rest[i]*1000).tolist(),'delta_xyz_mm':delta[i].tolist()}
        rows[fr]=row
    out=dict(input_sha256=data['input_sha256'],vertices=len(rest),
             note='Equal weight per vertex. Thresholds describe the distribution only.',
             frames=rows)
    (results/'residual.json').write_text(json.dumps(out,indent=1)+'\n')
    print('Residual at 147',rows[147])

if __name__=='__main__':
    report(*map(Path,sys.argv[1:]))
