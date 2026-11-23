"""Measure useable apertures from the revised Blender meshes, then replay the approved system fixtures."""
from pathlib import Path
import sys
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import PACKAGE,BASE,model,write,load,evaluated,faces
sys.path.insert(0,str(BASE/'src'))
from system_bench import run
from retest_saved import compare
def volume(v,f):
    a,b,c=(v[f]-v.mean(0)).transpose(1,0,2)
    return float(abs(np.einsum('ij,ij->i',a,np.cross(b,c)).sum()/6e-6))
def measure():
    q={}
    for k,name in [('C06','Urethral_lumen'),('E08','Anal_canal_fluid_domain'),('C05',None),('D10',None)]:
        bpy.ops.wm.open_mainfile(filepath=str(model(k)),load_ui=False);sc=bpy.context.scene
        ob=sc.objects[name] if name else next(o for o in sc.objects if o.get('role')=='inner_reference')
        f=faces(ob.data);trace=[]
        for fr in (1,13,25):
            sc.frame_set(fr);v=evaluated(ob)
            if name:
                rings=v[:-2].reshape(-1,24,3);center=rings.mean(1);r=rings[round(.66*(len(rings)-1))]-center[round(.66*(len(rings)-1))]
                area=float(.5*np.linalg.norm(np.cross(r,np.roll(r,-1,axis=0)).sum(0))*1.e6)
                trace.append(area)
            else:trace.append(volume(v,f))
        assert abs(trace[2]-trace[0])<1e-6
        if name:assert 0<trace[1]/trace[0]<.25
        else:assert trace[1]>trace[0]
        q[k]=dict(mesh=ob.name,frames=[1,13,25],measurement='local aperture area / mm2' if name else 'source-space enclosed volume / mL',
                  values=trace,frame13_over_rest=trace[1]/trace[0])
    write(PACKAGE/'qa'/'measured_function.json',q)
    out=PACKAGE/'qa'/'integrated_fixtures.json';data=run(out);compare(data,load(BASE/'qa/integrated_trials.json'),'legacy system fixtures')
    print('FUNCTION',q,'SYSTEM',data['components'],data['directed_edges'],flush=True)
if __name__=='__main__':measure()
