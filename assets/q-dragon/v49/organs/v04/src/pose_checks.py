"""Sample anatomical walls and actual organ mounts in the dressed, reopened character."""
import sys
from pathlib import Path
import numpy as np,bpy,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from fittings import HOST,asset,evaluated,faces,world,inverse,load,write,MOUNTS,selected,traverse,bvh,flags,broken,warp,PROP,TIP
from geometry_checks import proper_hits
from rig_poses import POSES,set_pose,OUTER
from assembly import mounts
JOINTS=[('A05','to_A06','A06','airway'),('A05','to_A07','A07','airway'),('R05','to_left','R03','lumen'),('R05','to_right','R04','lumen'),('R06','lumen','R05','cervical_canal'),('G14','sac','G16','drain'),('G15','sac','G17','drain')]
def point(p,dist):
    t=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    return np.array([np.interp(dist,t,q) for q in p.T])
def count_hits(tree,start,d,length):
    p=start.copy();total=0.;out=[]
    for _ in range(18):
        r=tree.ray_cast(p,d,length-total)
        if r[0] is None:break
        total+=r[3];out.append(total);total+=.000002
        if total>=length:break
        p=start+total*d
    return out
def cross_area(tree,line):
    i=len(line)//2;c=line[i];t=line[i+1]-line[i-1];t/=np.linalg.norm(t)
    u=np.cross(t,np.eye(3)[np.argmin(abs(t))]);u/=np.linalg.norm(u);v=np.cross(t,u);r=[]
    for a in np.arange(32)*2*np.pi/32:
        hit=tree.ray_cast(c,np.cos(a)*u+np.sin(a)*v,.015);assert hit[0] is not None;r.append(hit[3]*1000)
    return round(float(.5*np.sin(2*np.pi/32)*np.sum(r*np.roll(r,-1))),6)
def run():
    keys=set(HOST)|{s[i] for s in JOINTS for i in (0,2)}|{'D10'}
    curves={};names={}
    for k in keys:
        bpy.ops.wm.open_mainfile(filepath=str(asset(k)),load_ui=False);sc=bpy.context.scene;sc.frame_set(1)
        curves[k]={n:np.array(p) for n,p in json.loads(sc['v04_traces']).items()};names[k]={n:selected(sc,k,n).name for n in curves[k]}
        if k=='D10':neutral=evaluated(sc.objects[names[k]['cardia']]);ref=world(neutral,MOUNTS[k]['rest'])*1000;lip=np.flatnonzero(np.linalg.norm(ref-TIP,axis=1)<2.1)
    assert len(lip)>15
    bpy.ops.wm.open_mainfile(filepath=str(next((ROOT/'systems').glob('GPT*.blend'))),load_ui=False)
    sc=bpy.context.scene;ms=mounts(sc);groups={k:m.instance_collection.all_objects for k,m in ms.items()};rig=sc.objects['RIG Dragon Q']
    # Expose the two normally hidden anatomy eye instances to the evaluated dependency graph for this read-only test.
    for k in ('G02','G03'):ms[k].hide_viewport=False
    bpy.context.view_layer.update()
    head=sc.objects[OUTER['head']]
    for mod in head.modifiers:
        if 'outline' in mod.name.lower():mod.show_viewport=False
    def mat(k):return np.array(ms[k].evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)
    def surf(k,name):
        ob=groups[k][name];v=world(evaluated(ob),mat(k));f=faces(ob.data);return v,f,bvh(v,f)
    def path(k,n):return world(curves[k][n],mat(k))
    def tree(k,n):return surf(k,names[k][n])[2]
    set_pose(rig,POSES['rest']);sc.frame_set(1)
    esname='Inner_esophagus_FJ2563';es=surf('D09',esname)[0];tip_idx=np.flatnonzero(es[:,2]<es[:,2].min()+.002)
    lip0=inverse(TIP[None]*.001,MOUNTS['D10']['rest'])[0];gas={};strict={};tissues={};errors=[]
    for pose,conf in POSES.items():
        set_pose(rig,conf);sc.frame_set(1);bpy.context.view_layer.update();gas[pose]={}
        factor=float(sc.evaluated_get(bpy.context.evaluated_depsgraph_get())[PROP])
        for fr in range(1,26):
            sc.frame_set(fr);gobj=groups['D10'][names['D10']['cardia']];v=evaluated(gobj);f=faces(gobj.data)
            gmat=mat('D10');gwall=bvh(world(v,gmat),f);stat,_=flags(v,f);assert not broken(stat),(pose,fr,stat)
            actual=world((lip0+(v[lip]-neutral[lip]).mean(0))[None],gmat)[0];es=surf('D09',esname)[0][tip_idx].mean(0)
            def gpath(n):
                q=world(curves['D10'][n],MOUNTS['D10']['rest'])*1000
                return world(inverse(warp(q,factor)*.001,MOUNTS['D10']['rest']),gmat)
            cardia=gpath('cardia');cardia[0]=es;cp=traverse(cardia,gwall);py=gpath('pylorus');sleeve=gpath('pyloric_sleeve')
            trace=np.vstack((py[0],py[1],sleeve[0],py[-1],sleeve[22],sleeve[-1]));ex=[traverse(trace,t) for t in (gwall,tree('D10','pyloric_sleeve'))]
            r=dict(seat_factor=factor,uncompensated_mm=round(np.linalg.norm(world(lip0[None],gmat)[0]-es)*1000,6),fitted_mm=round(np.linalg.norm(actual-es)*1000,6),
                   wall_crossings=cp['crossings']+sum(a['crossings'] for a in ex),minimum_mm=min(cp['min_mm'],*[a['min_mm'] for a in ex]),self_pairs=stat['self_pairs'])
            gas[pose][str(fr)]=r
            if r['fitted_mm']>.55 or r['wall_crossings'] or r['minimum_mm']<.04 or (pose=='sit')!=(factor>.99):errors.append([pose,fr,'stomach',r])
            if fr not in (1,13):continue
            case=pose+'_'+str(fr);row={};strict[case]=row
            for a,n,b,m in JOINTS:
                src=path(a,n);dst=path(b,m);p=np.array([point(src[::-1],.002),src[-1],dst[0],point(dst,.002)])
                pair=[traverse(p,t) for t in (tree(a,n),tree(b,m))];r=dict(crossings=sum(t['crossings'] for t in pair),min_mm=min(t['min_mm'] for t in pair),station_spacing_mm=float(np.linalg.norm(src[-1]-dst[0])*1000))
                row[a+'_'+b]=r
                if r['crossings'] or r['min_mm']<.025:errors.append([case,a,b,r])
            he=head.evaluated_get(bpy.context.evaluated_depsgraph_get());hv=evaluated(head);hf=faces(he.data);skull=(hv,hf,bvh(hv,hf));eyes={k:surf(k,'Sclera') for k in ('G02','G03')}
            for k in HOST:
                hits=[0,0,0]
                for ob in groups[k]:
                    if ob.type=='MESH' and ob.get('v04_tissue'):
                        geo=surf(k,ob.name)
                        for j,other in enumerate([skull,eyes['G02'],eyes['G03']]):hits[j]+=len(proper_hits(*geo,*other))
                row[k]=dict(outer_head_crossings=hits[0],left_eye_crossings=hits[1],right_eye_crossings=hits[2])
                if any(hits):errors.append([case,k,hits])
            atrium=surf('A01','VH_F_right_cardiac_atrium');sources=set(load(ROOT.parent/'v02/src/lung_surface_sources.json')['A03'])
            lung=[o for o in groups['A03'] if o.type=='MESH' and o.get('source') in sources];assert len(lung)==10
            cnt=sum(len(proper_hits(*atrium,*surf('A03',o.name))) for o in lung);row['right_atrium_right_lung']=dict(crossings=cnt,lung_regions=10)
            if cnt:errors.append([case,'atrium_lung',cnt])
            if pose=='rest':
                r={};tissues[str(fr)]=r
                for k in HOST:
                    r[k]={}
                    for n in curves[k]:
                        p=path(k,n);z=dict(midsection_area_mm2=cross_area(tree(k,n),p));r[k][n]=z
                        if k in ('G12','G13'):
                            gland=next(o for o in groups[k] if o.name.startswith('Lacrimal_gland'));gt=surf(k,gland.name)[2]
                            count=0
                            for a,b in zip(p,p[1:]):
                                dist=np.linalg.norm(b-a);count+=len(count_hits(gt,a,(b-a)/dist,dist))
                            z['gland_surface_exits']=count;z['eye_surface_distance_mm']=eyes[HOST[k]][2].find_nearest(p[-1])[3]*1000
                            assert count==1 and .1<z['eye_surface_distance_mm']<.65,(k,n,fr,count,z)
                t=tree('R05','cervical_canal');r['R05']={}
                for label,d in [('anterior',[0,-1,0]),('posterior',[0,1,0]),('fundus',[0,0,1])]:
                    h=count_hits(t,np.array([0.,28.9,344.2])*.001,np.array(d,float),.035);assert len(h)==2;r['R05'][label+'_mm']=(h[1]-h[0])*1000
    for k in ('G18','G19'):assert tissues['13'][k]['vent']['midsection_area_mm2']>1.8*tissues['1'][k]['vent']['midsection_area_mm2']
    write(ROOT/'qa/posed_interfaces.json',dict(gastric=gas,joined= strict,tissues=tissues,errors=errors,lip_vertices=len(lip),oesophageal_tip_vertices=len(tip_idx)))
    print('POSED ERRORS',errors[:2],flush=True);assert not errors,errors[:2]
if __name__=='__main__':run()
