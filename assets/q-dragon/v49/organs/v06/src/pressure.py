"""Exercise the actual saved probe actions at 24 fps; check every output frame and a bypass control."""
import sys
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify import MODEL,mesh,bound,measure,islands,dump,WALL
from demo import play
AXES={'C01':(0,1,0),'A01':(0,-1,0),'E09':(0,-1,0)}
def run(folder,keys):
    folder.mkdir(exist_ok=True,parents=True)
    for k in keys:
        bpy.ops.wm.open_mainfile(filepath=str(MODEL),load_ui=False);sc=bpy.context.scene
        obs={o['component_id']:o for o in sc.objects if 'component_id' in o}
        for j,o in obs.items():
            if j!=k:o.hide_viewport=True
        ob=obs[k];wall=sc.objects[WALL];tool=sc.objects['Q49 | Local pressure probe']
        ob.hide_set(False);wall.hide_set(False);tool.hide_set(False)
        play(sc,k);dg=bpy.context.evaluated_depsgraph_get();tr=[];axis=np.array(AXES[k]);last=None
        for frame in range(1,41):
            sc.frame_set(frame);v,f,raw=mesh(ob,dg,True)
            if frame==1:
                idx=islands(len(v),f);assert np.linalg.norm(v-raw,axis=1).max()<1e-6
            position=tuple(tool.matrix_world.translation)
            if position!=last:wall_mesh=bound(wall,dg);last=position
            dv=np.linalg.norm(v-raw,axis=1)*1000
            row=dict(frame=frame,time_s=(frame-1)/(sc.render.fps/sc.render.fps_base),max_mm=round(float(dv.max()),6),
                     mean_mm=round(float(dv.mean()),6),vertices_over_0p01mm=int((dv>.01).sum()),
                     span_shortening_mm=round(float((np.ptp(raw@axis)-np.ptp(v@axis))*1000),6),probe_position_m=position)
            row.update(measure(v,f,wall_mesh,idx))
            if frame==10:row['response_bypassed']=measure(raw,f,wall_mesh,idx)
            if k=='C01' and frame in (1,10,12,40):np.savez(folder/f'{k}_{frame}.npz',v=v.astype('f'),raw=raw.astype('f'),f=f)
            tr.append(row)
            if frame in (1,10,12,40):print('PRESS',k,frame,row['max_mm'],row.get('response_bypassed'),row['pairs'],row['outside_islands'],flush=True)
        dump(folder/(k+'.json'),tr)
        assert tr[9]['response_bypassed']['pairs']>0 and tr[9]['span_shortening_mm']>1
        assert min(tr[i]['max_mm'] for i in (5,9,10))>1 and tr[-1]['max_mm']<.02 and 0<tr[11]['max_mm']<tr[10]['max_mm']
        assert not any(r['pairs'] or r['outside_islands'] for r in tr)
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:];run(Path(a[0]).resolve(),a[1:] or list(AXES))
