"""Sample the exact authored reference and inspiration shape of all registered segments."""
from pathlib import Path
import sys
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import BASE, RIGHT_LUNG, SPEC, load, faces, evaluated

def export(key,path):
    register=load(Path(__file__).with_name('lung_surface_sources.json'))[key]
    source=RIGHT_LUNG if key=='A03' else BASE/'models'/SPEC[key]['file']
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    sc=bpy.context.scene
    obs={o.get('source'):o for o in sc.objects if o.type=='MESH' and o.get('source') in register}
    assert set(register)==set(obs) and len(obs)==10
    out={}
    for j,ref in enumerate(register):
        o=obs[ref];out['f'+str(j)]=faces(o.data)
    for frame,prefix in [(1,'v'),(13,'p')]:
        sc.frame_set(frame)
        for j,ref in enumerate(register):out[prefix+str(j)]=evaluated(obs[ref])
    np.savez(path,**out)
if __name__=='__main__':
    key,path=sys.argv[sys.argv.index('--')+1:];export(key,path)
