"""Reopen, and screen each available wall and its fluid reference for proper crossings."""
from pathlib import Path
import sys
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import PACKAGE,model,evaluated,faces,write
from geometry_checks import bvh,proper_hits

PAIRED=['C03','C04','C05','D10','E01','E04','E05','E07','E10','E13']
def run(k,stage):
    bpy.ops.wm.open_mainfile(filepath=str(model(k)),load_ui=False);sc=bpy.context.scene
    outer=next(o for o in sc.objects if o.get('role')=='anatomy')
    inner=next(o for o in sc.objects if o.get('role')=='inner_reference')
    f,g=faces(outer.data),faces(inner.data)
    times=np.arange(1,25.1,.5) if outer.data.shape_keys and outer.data.shape_keys.animation_data else [1.]
    results=[]
    for fr in times:
        sc.frame_set(int(fr),subframe=float(fr%1));v,w=evaluated(outer),evaluated(inner)
        outer_tree=bvh(v,f);inner_tree=bvh(w,g)
        count=len(proper_hits(v,f,outer_tree,w,g,inner_tree))
        results.append([float(fr),count])
    q=PACKAGE/'qa'/stage;q.mkdir(exist_ok=True,parents=True);write(q/(k+'_layers.json'),results)
    print('PAIR',k,'max',max(x[1] for x in results),flush=True)
    return max(x[1] for x in results)
if __name__=='__main__':
    stage, *keys=sys.argv[sys.argv.index('--')+1:];errors={k:run(k,stage) for k in keys or PAIRED};assert not any(errors.values()),errors
