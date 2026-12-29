# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Prepare a separate, pinned local solver candidate. Never overwrite the baseline."""
import hashlib,sys
from pathlib import Path
def prepare(source,destination):
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!='5d9a5e8f74b3e66cb172a29e27937147e543b902e3ffe162862a2a7e1c7959e5':
        raise ValueError('unexpected shear baseline')
    old='            if err<=1.e-14:break'
    new='''            # If the free solution is admissible, solve again from the inactive
            # contact set instead of retaining the previous relaxed traction.
            if not pn.any() and p.any() and np.all(H@free[self.q]-self.local_gap+d<=0):
                p,f=pn,fn
                continue
            if err<=1.e-14:break'''
    s=raw.decode()
    if s.count(old)!=1:raise ValueError('anchor')
    destination.mkdir()
    (destination/'shear.py').write_text(s.replace(old,new))
if __name__=='__main__':prepare(*map(Path,sys.argv[1:]))
