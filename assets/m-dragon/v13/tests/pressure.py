from pathlib import Path
import sys,hashlib
sys.path.insert(0,str(Path.cwd()/'work/M/src'))
from qa_common import *
sc=bpy.context.scene;lean(sc,{'C01'});sc.frame_start=97;sc.frame_end=147;o=next(o for o in sc.objects if o.get('component_id')=='C01');o.hide_set(False)
wall=bpy.data.objects['M13 | Inner skin'];probe=bpy.data.objects['M13 | Left kidney pressure probe']
sc.frame_set(97);rest,ff,mi=geo(o);rows=[];last=None;fixture={}
for frame in range(97,148):
 sc.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get();v,f,_=geo(o,dg);w,g,_=geo(wall,dg);key=hashlib.blake2b(w.tobytes()+g.tobytes(),digest_size=16).digest()
 if key!=last:t=bvh(w,g);last=key
 if frame==97:neutral=t
 if frame==108:
  pv,_,_=geo(probe,dg);p=(pv.max(0)+pv.min(0))*.5;h,_,_,_=neutral.ray_cast((p[0],.8,p[2]),(0,-1,0));fixture={'posterior_pad_y_m':float(pv[:,1].max()),'rest_posterior_inner_skin_y_m':float(h.y),'anterior_pad_y_m':float(pv[:,1].min()),'continuous_with_exterior':bool(pv[:,1].max()>h.y>pv[:,1].min())}
 d=np.linalg.norm(v-rest,axis=1);r=dict(frame=frame,peak_mm=float(d.max()*1000),shortening_mm=float((np.ptp(rest[:,1])-np.ptp(v[:,1]))*1000),free_crosses=crosses((rest,ff),(w,g)) if frame in (108,113,119) else None,**contain(v,f,w,g,t));rows.append(r)
 if frame in (97,108,119,123,147):np.savez(W/'rest'/f'contact_{frame}.npz',v=v,f=f,mi=mi);print('PRESS',r,flush=True)
 (W/'qa/pressure.json').write_text(json.dumps({'frames':rows,'fixture':fixture},indent=1))
