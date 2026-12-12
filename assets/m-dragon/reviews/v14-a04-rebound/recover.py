"""Restore only the 8 comparison snapshots after an interruption. Uses an uninstrumented replay."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
from compare import SAMPLES
from series import load
def recover(lab,review):
    src=lab/'normal'
    saved=review/'results'
    original=load(saved/'normal.json')
    audit=load(saved/'normal_audit.json')['frames']
    assert load(src/'replay.json')==original
    for frame in SAMPLES:
        with np.load(src/'cache'/f'local_{frame}.npz') as z:
            row=audit[frame-97]
            assert row['frame']==frame
            for key in ('contact_only','distributed'):
                arr=z[key]
                assert hashlib.sha256(arr.tobytes()).hexdigest()==row[key]['vertex_sha256']
                np.savez(src/f'{key}_{frame}.npz',world=arr)
            if frame==97:
                np.savez(src/'topology.npz',rest=z['contact_only'],faces=z['faces'])
            np.savez(src/f'wall_{frame}.npz',v=z['wall'],f=z['wall_faces'])
    print('All 99 original rows match. Sixteen world vertex hashes verified.')
if __name__=='__main__':
    recover(Path(sys.argv[1]),Path(__file__).resolve().parent)
