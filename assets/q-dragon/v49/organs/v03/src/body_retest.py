"""Compare evaluated exterior mesh indices and vertex positions with the original v49 body."""
from pathlib import Path
import sys,bpy,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'v02/src'))
from rig_poses import skin_data,OUTER
from common import write,digest
def run():
    baseline=next((ROOT.parent/'v01/systems').glob('GPT*.blend'));current=next((ROOT/'systems').glob('GPT*.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(current),load_ui=False);now=dict(skin_data(bpy.context.scene))
    bpy.ops.wm.open_mainfile(filepath=str(baseline),load_ui=False);out={}
    for pose,r in skin_data(bpy.context.scene):
        out[pose]={}
        for key in OUTER:
            assert np.array_equal(r['f'+key],now[pose]['f'+key]);d=1000*np.linalg.norm(r['v'+key]-now[pose]['v'+key],axis=1)
            assert d.max()<.001,(pose,key,d.max())
            out[pose][key]=dict(vertices=len(d),max_mm=float(d.max()))
    write(ROOT/'qa/body_readback.json',dict(v49_baseline=baseline.name,baseline_sha256=digest(baseline),compared=current.name,poses=out))
if __name__=='__main__':run()
