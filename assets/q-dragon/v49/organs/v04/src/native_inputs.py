"""Export only public, versioned reference surfaces, in mounted Q millimetres."""
from pathlib import Path
import sys
import bpy,numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'v02/src'))
from common import MOUNTS,evaluated,faces,world,load

if __name__=='__main__':
    out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=True)
    files=load(root.parent/'v03/qa/inventory_repeat.json')
    for k in 'A02 A03 A05 A06 A07 A09 A10 D08 D09 D10 E01 G02 G03 G06 G07 G10 G11 R01 R02 R03 R04 R05 R06 C05 E07'.split():
        bpy.ops.wm.open_mainfile(filepath=str(root.parent/files[k]['model']),load_ui=False)
        coll=next(c for c in bpy.data.collections if c.name.startswith(k+'_'))
        data={};scene=bpy.context.scene;obs=[ob for ob in coll.all_objects if ob.type=='MESH']
        for frame in (1,13):
            scene.frame_set(frame)
            for ob in obs:
                tag=ob.name
                data[('v_' if frame==1 else 'p_')+tag]=world(evaluated(ob),MOUNTS[k]['rest'])*1000
                if frame==1:data['f_'+tag]=faces(ob.data)
        np.savez(out/(k+'.npz'),**data)
