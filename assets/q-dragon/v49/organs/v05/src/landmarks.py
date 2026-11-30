"""Collect original rib surfaces, individual muscles and the skinned pore triangle in Q-local millimetres."""
from pathlib import Path
import sys,json,bpy,numpy as np
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V.parent/'v04/src'))
from fittings import asset,MOUNTS,evaluated,faces,world,inverse,write
from rig_poses import skin_data
from geometry_checks import bvh
out=Path(sys.argv[-1]);r={}
bpy.ops.wm.open_mainfile(filepath=str(asset('H06')),load_ui=False)
for o in bpy.context.scene.objects:
    s=o.name.lower().split()
    if len(s)<3 or s[0] not in ('left','right') or not s[2].startswith('rib_'):continue
    i='first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth'.split().index(s[1])+1
    k=s[0][0].upper()+str(i).zfill(2);r[k]=inverse(world(evaluated(o),MOUNTS['H06']['rest']),MOUNTS['H08']['rest'])*1000;r['f'+k]=faces(o.data)
assert len(r)==48;np.savez(out/'ribs.npz',**r)
bpy.ops.wm.open_mainfile(filepath=str(next((V.parent/'v04/systems').glob('GPT*.blend'))),load_ui=False)
sc=bpy.context.scene;m=next(o for o in sc.objects if o.get('organ_id')=='G09');rec={}
for pose,data in skin_data(sc):
    if pose=='as_saved':continue
    mt=np.array(m.matrix_world);v=data['vbody'];f=data['fbody']
    if pose=='rest':
        pt,n,ix,d=bvh(v,f).find_nearest(mt[:3,3]);idx=f[ix];a,b,c=v[idx];uv=np.linalg.lstsq(np.c_[b-a,c-a],np.array(pt)-a,rcond=None)[0];w=np.r_[1-uv.sum(),uv]
    a,b,c=v[idx];n=np.cross(b-a,c-a);n/=np.linalg.norm(n)
    rec[pose]=dict(local_mm=(1000*inverse(w@v[idx],mt)).tolist(),outward=(n@mt[:3,:3]).tolist(),indices=idx.tolist(),weights=w.tolist())
write(out/'skin.json',rec)
