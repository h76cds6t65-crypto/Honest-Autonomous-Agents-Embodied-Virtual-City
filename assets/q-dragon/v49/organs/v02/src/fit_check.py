"""Run paired surfaces at integer and half frames, in the three v49 mount poses."""
from pathlib import Path
import sys,itertools
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import BASE,RIGHT_LUNG,PACKAGE,SPEC,model,load,write,MOUNTS,world,evaluated,faces,join_parts
from geometry_checks import bvh,proper_hits

NAMES=load(Path(__file__).with_name('lung_surface_sources.json'))
def sourcefile(k,base=False):
    if k=='A03':return RIGHT_LUNG
    return BASE/'models'/SPEC[k]['file'] if base or not model(k).is_file() else model(k)
def selected(k,o,layer):
    n=o.name
    if k in NAMES:return o.get('source') in NAMES[k]
    if k in ('A09','A10'):return n==layer
    if k=='A01':return n in ('VH_F_left_cardiac_atrium','VH_F_right_cardiac_atrium','VH_F_left_ventricle','VH_F_right_ventricle')
    if k in ('C01','C02','E09'):return 'capsule' in n.lower()
    if k in ('C03','C04') and layer:return n==layer
    if k in ('C05','D10'):return o.get('role')=='anatomy' and not o.get('v02_new_feature',False)
    return o.get('role')=='anatomy'
def extract(k,layers,times,baseline=False):
    bpy.ops.wm.open_mainfile(filepath=str(sourcefile(k,baseline)),load_ui=False);sc=bpy.context.scene
    out={n:[] for n in layers}
    for n in layers:
        obs=[o for o in sc.objects if o.type=='MESH' and selected(k,o,n)]
        assert obs and (k not in NAMES or len(obs)==10),(k,n)
        fs=[faces(o.data) for o in obs]
        dynamic=any(o.data.shape_keys and o.data.shape_keys.animation_data for o in obs)
        for i,time in enumerate(times):
            if i and not dynamic:out[n].append(out[n][0]);continue
            sc.frame_set(int(time),subframe=time%1);out[n].append(join_parts([(evaluated(o),f) for o,f in zip(obs,fs)]))
    return out
class Mesh:
    def __init__(self,v,f,m):
        self.v=world(v,m);self.f=f;self.tree=bvh(self.v,self.f)
    def count(self,other):
        return len(proper_hits(self.v,self.f,self.tree,other.v,other.f,other.tree))
def enclosed_samples(shell, points):
    # Either outward face normal or its signed orientation at the nearest non-tangent point.
    bad=0;min_d=1e9
    for p in points:
        nearest,n,idx,dist=shell.tree.find_nearest(p)
        if nearest is None:raise ValueError('empty bounding tree')
        dot=(p-np.asarray(nearest))@np.asarray(n)
        if dot>5e-7:bad+=1
        min_d=min(min_d,dist)
    return bad,float(min_d*1000)
def verify_case(case,run,baseline=False):
    keys={'A09':['A02','A09','A01'],'A10':['A03','A10','A01'],'pelvis':['C05','E03'],'upper':['D10','E09']}[case]
    times=np.arange(1,25.1,.5);pleura=case.startswith('A')
    data={k:extract(k,(['Visceral_surface','Parietal_surface'] if pleura and k==case else ['']),times,baseline) for k in keys}
    result={};poses=['rest','sit','knee_bend_120'];all_err=0;worst=1e9
    for p in poses:
        rows=[]
        for i,tm in enumerate(times):
            def mesh(k,layer=''):
                v,f=data[k][layer][i];return Mesh(v,f,MOUNTS[k][p])
            a=mesh(keys[0])
            if pleura:
                inner=mesh(case,'Visceral_surface');outer=mesh(case,'Parietal_surface');heart=mesh('A01')
                ii,di=enclosed_samples(inner,a.v[::max(1,len(a.v)//650)]);oo,do=enclosed_samples(outer,inner.v[::max(1,len(inner.v)//650)])
                r={'lung_inner':a.count(inner),'lung_outer':a.count(outer),'layer_crossings':inner.count(outer),'outside_lung_samples':ii,'outside_inner_samples':oo,
                   'min_sampled_lung_to_inner_mm':di,'min_sampled_inner_to_outer_mm':do,'heart_lung':a.count(heart),'heart_inner':heart.count(inner),'heart_outer':heart.count(outer)}
                all_err+=sum(r[x] for x in ('lung_inner','lung_outer','layer_crossings','outside_lung_samples','outside_inner_samples','heart_lung','heart_inner','heart_outer'));worst=min(worst,di,do)
            else:
                r={'strict_crossings':a.count(mesh(keys[1]))};all_err+=r['strict_crossings']
            r['frame']=float(tm);rows.append(r)
        result[p]=rows
    dest=PACKAGE/'qa'/run;dest.mkdir(parents=True,exist_ok=True);write(dest/(case+'_fit.json'),result)
    print('FIT',case,run,'errors',all_err,'min_sample_mm',worst,flush=True)
    if not baseline:assert all_err==0,(case,all_err)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:];verify_case(args[0],args[1],len(args)>2 and args[2]=='baseline')
