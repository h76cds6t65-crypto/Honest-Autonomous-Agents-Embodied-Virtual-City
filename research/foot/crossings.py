# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Discrete transverse triangle pairs with the existing M14 checker."""
import ctypes as C
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np

def run(folder,source):
    if hashlib.sha256(source.read_bytes()).hexdigest()!='ebdf485da1edd3d0f4f42fce3ff7830d7606aa5d3c425d6466a98b5aa08cf980':
        raise ValueError('wrong checker')
    with tempfile.TemporaryDirectory() as d:
        so=Path(d)/'intersect.so'
        subprocess.run(['c++','-O3','-std=c++17','-fPIC','-shared',str(source),'-o',str(so)],check=True)
        lib=C.CDLL(str(so))
    ptr=C.c_void_p
    for f,args,result in [(lib.mesh_new,[ptr,ptr,C.c_int],ptr),(lib.mesh_free,[ptr],None),
                          (lib.scan_new,[ptr,ptr,C.c_int],ptr),(lib.scan_count,[ptr],C.c_int64),
                          (lib.scan_free,[ptr],None)]:
        f.argtypes=args
        f.restype=result
    def mesh(pos,tri):
        p=np.ascontiguousarray(pos,dtype=np.float32).reshape(-1,3)
        t=np.ascontiguousarray(tri,dtype=np.int32).reshape(-1,3)
        if not (np.isfinite(p).all() and t.min()>=0 and t.max()<len(p)):raise ValueError('mesh')
        return lib.mesh_new(p.ctypes.data,t.ctypes.data,len(t)),p,t
    def count(a,b):
        s=lib.scan_new(a[0],b[0],0)
        try:return lib.scan_count(s)
        finally:lib.scan_free(s)
    ref=json.loads((folder/'ref.json').read_bytes())
    frames=json.loads((folder/'report.json').read_bytes())
    foot=mesh(ref['vertices'],ref['triangles'])
    report={'foot_self':count(foot,foot)}
    for name in ('free','supported'):
        rows=[]
        for row in frames[name]['frames']:
            swatch=mesh(row,frames[name]['tri'])
            rows.append([count(foot,swatch),count(swatch,swatch)])
            lib.mesh_free(swatch[0])
        report[name]=dict(pairs=rows,total=np.sum(rows,axis=0).tolist(),
                          positive_samples=np.count_nonzero(rows,axis=0).tolist())
    lib.mesh_free(foot[0])
    return report
if __name__=='__main__':
    folder,source=map(Path,sys.argv[1:])
    data=run(folder,source)
    (folder/'crossings.json').write_text(json.dumps(data,sort_keys=True)+'\n')
    print([data[k]['total'] for k in ('free','supported')])
