"""Create and test the independent fitted organs and their true annular lumina."""
from pathlib import Path
import sys,json
import numpy as np,bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT.parent/'v02/src'),str(ROOT.parent/'v01/src')]
from common import SPEC,MOUNTS,PORTS,load,write,digest,world,inverse,evaluated,faces,shape_points,smoothstep,set_view
from geometry_checks import bvh
from mesh_repair import flags,broken,repair
from modeling import add_obj,shape
from repair_batch import ORDER,old
HOST={'G12':'G02','G13':'G03','G14':'G02','G15':'G03','G16':'G02','G17':'G03','G18':'G10','G19':'G11'}
FUNCTIONS=['分泌淚液，經小導管送至眼表。','收集兩個淚點的淚液並送入鼻淚管。','引導淚液向下鼻道排出。','連接中耳與鼻咽，模擬吞嚥時的管腔擴張。']
COLORS={'airway_wall':(.60,.35,.30),'pleural_wall':(.30,.57,.57),'gastric_wall':(.68,.31,.27),'pelvic_wall':(.65,.31,.38),'pelvic_fold':(.67,.39,.44),'follicle':(.78,.55,.27),'lacrimal_gland':(.67,.36,.39),'tear_sac':(.28,.56,.58),'tear_duct':(.38,.67,.65),'auditory_tube':(.71,.53,.36)}
def reg():return {**SPEC,**load(ROOT/'src/extensions.json')}
def file(k):return ROOT/'models'/('Q_'+reg()[k]['slug']+'_v04.blend')
def asset(k):return file(k) if file(k).is_file() else old(k)
PROP='q49_seated_inlet';TIP=np.array([6.473739,-.329490,401.867498]);WALL=np.array([18.423206,-7.927863,394.756491])
def shift(k):return (np.array(MOUNTS[k]['sit'])[:3,3]-np.array(MOUNTS[k]['rest'])[:3,3])*1000
def warp(v,value):
    vec=(TIP-WALL)[[0,2]];t=(v[:,[0,2]]-WALL[[0,2]])@vec/(vec@vec)
    return v+smoothstep((t-.08)/.79)[:,None]*(shift('D09')-shift('D10'))*value
def gastric(sc,ob):
    basis,peak=ob.data.shape_keys.key_blocks;rest=shape_points(basis);motion=shape_points(peak)-rest;f=faces(ob.data)
    for iteration in range(8):
        hits=[]
        for t in (.02,.25,.5,.75,1.):
            _,pairs=flags((rest+t*motion).astype('f4').astype(float),f)
            if len(pairs):hits.append(pairs)
        if not hits:break
        idx=np.unique(f[np.concatenate(hits).ravel()])
        for _ in range(3):idx=np.unique(f[np.any(np.isin(f,idx),axis=1)])
        motion[idx]=np.median(motion[idx],axis=0)
        if iteration:
            for i in np.unique(f[np.concatenate(hits).ravel()]):
                adjacent=np.unique(f[(f==i).any(axis=1)]);rest[i]=.88*rest[i]+.12*rest[adjacent].mean(axis=0)
    else:raise ValueError('Unresolved gastric motion')
    for layer,target in ((basis.data,rest),(ob.data.vertices,rest),(peak.data,rest+motion)):layer.foreach_set('co',np.ascontiguousarray(target,'f4').ravel())
    mt=MOUNTS['D10']['rest'];seated=inverse(warp(world(rest,mt)*1000,1.)*.001,mt)
    sc[PROP]=0.;sc.id_properties_ui(PROP).update(min=0.,max=1.)
    key=ob.shape_key_add(name='Seated cardia fit',from_mix=False);key.data.foreach_set('co',np.ascontiguousarray(seated,'f4').ravel())
    dr=key.driver_add('value').driver;dr.type='AVERAGE';var=dr.variables.new();var.name='seat';var.type='CONTEXT_PROP'
    tar=var.targets[0];tar.context_property='ACTIVE_SCENE';tar.data_path='["'+PROP+'"]';tar.use_fallback_value=True;tar.fallback_value=0.;ob.data.update()
def selected(sc,k,n):
    obs=[o for o in sc.objects if o.get('v04_tissue')]
    if k=='D10':obs=[o for o in obs if o.name.startswith('Pyloric_sleeve' if n=='pyloric_sleeve' else 'Gastric_wall')]
    if n.startswith('duct_'):obs=[o for o in obs if o.name=='Excretory_'+n]
    if k in ('R03','R04'):obs=[o for o in obs if o.name.startswith('Uterine_tube_wall')]
    assert len(obs)==1,(k,n);return obs[0]
def traverse(path,tree):
    hits=0;limit=float('inf');points=0
    for a,b in zip(path,path[1:]):
        length=np.linalg.norm(b-a)
        if length<1e-10:continue
        if tree.ray_cast(a,(b-a)/length,float(length))[0] is not None:hits+=1
        pts=np.linspace(a,b,max(2,int(np.ceil(length/.00022))+1));limit=min(limit,*[tree.find_nearest(q)[3] for q in pts]);points+=len(pts)
    return dict(crossings=hits,min_mm=round(limit*1000,6),probes=points)
def check(k,repeat):
    bpy.ops.wm.open_mainfile(filepath=str(file(k)),load_ui=False);sc=bpy.context.scene
    assert sc['component_id']==k and not bpy.data.libraries;sc.frame_set(1)
    stats={};animated=[]
    for ob in sc.objects:
        if ob.type!='MESH':continue
        counts,_=flags(evaluated(ob),faces(ob.data));assert not broken(counts),(k,ob.name,counts)
        if ob.get('v04_tissue'):assert counts['boundary']==0
        if ob.get('v04_tissue') and ob.data.shape_keys:animated.append(ob)
        stats[ob.name]=counts
    traces=json.loads(sc['v04_traces']);measured={};frames={}
    for fr in range(1,26) if repeat else [1]:
        sc.frame_set(fr)
        for o in animated:
            counts,_=flags(evaluated(o),faces(o.data));assert not broken(counts),(k,fr,o.name,counts)
        if animated:frames[str(fr)]=len(animated)
        if fr not in (1,13,25):continue
        values={}
        for n,p in traces.items():
            ob=selected(sc,k,n);v=traverse(np.array(p),bvh(evaluated(ob),faces(ob.data)))
            assert not v['crossings'] and v['min_mm']>.025,(k,n,fr,v);values[n]=v
        measured[str(fr)]=values
    write(ROOT/'qa'/('fit_'+('repeat_' if repeat else 'first_')+k+'.json'),dict(id=k,sha256=digest(file(k)),rest=stats,lumina=measured,motion_frames=frames))
    print('CHECKED',k,repeat,flush=True)
def build(k,d,stage):
    row=reg()[k];mt=MOUNTS[HOST.get(k,k)]['rest']
    if k in HOST:
        bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;root=bpy.data.collections.new(k+'_'+row['slug']);sc.collection.children.link(root)
        sc.name=k+' '+row['slug'];sc['component_id']=k;sc['component_name_zh']=row['name'];sc['function_zh']=row['func'];sc['mount_host']=HOST[k]
        sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS';sc.frame_end=25
    else:
        bpy.ops.wm.open_mainfile(filepath=str(asset(k) if k in ORDER else old(k)),load_ui=False);sc=bpy.context.scene;root=bpy.data.collections[k+'_'+row['slug']]
        prev=next((c for c in root.children if c.name.startswith('04 Working tissue')),None)
        if prev:
            for o in list(prev.objects):bpy.data.objects.remove(o,do_unlink=True)
            bpy.data.collections.remove(prev)
        for o in list(root.all_objects):
            if o.type=='MESH' and k not in ('R01','R02'):o['v04_reference']=True;o.hide_viewport=True;o.hide_render=True
    bpy.context.preferences.filepaths.save_version=0;sc.frame_set(1);sc['geometry_revision']='v04';col=bpy.data.collections.new('04 Working tissue');root.children.link(col)
    with np.load(stage/(k+'.npz')) as data:
        for obj in d['objects'][k]:
            n=obj['name'];o=add_obj(col,n,inverse(data['v_'+n]*.001,mt),data['f_'+n],obj['role'],obj['source'],COLORS[obj['role']]);o['v04_tissue']=True
            if 'p_'+n in data:shape(o,'Swallowing' if k in ('G18','G19') else 'Native cycle',inverse(data['p_'+n]*.001,mt),[(1,0),(13,1),(25,0)])
            sc.frame_set(1);f,_=flags(evaluated(o),faces(o.data))
            if broken(f):repair(o)
            if n.startswith('Gastric_wall'):gastric(sc,o)
    traces={}
    for n,p in d['traces'].get(k,{}).items():
        line=inverse(np.array(p)*.001,mt);traces[n]=line.tolist()
        for endpoint,i in [('start',0),('end',-1)]:
            o=bpy.data.objects.new('Port_'+n+'_'+endpoint,None);col.objects.link(o);o.location=line[i];o.empty_display_size=.00024;o['v04_station']=n;o.hide_render=True
    sc['v04_traces']=json.dumps(traces,separators=(',',':'));sc.frame_set(1);set_view(sc,k)
    bpy.ops.wm.save_as_mainfile(filepath=str(file(k)),compress=True);check(k,False)
if __name__=='__main__':
    cmd,stage,*keys=sys.argv[sys.argv.index('--')+1:];stage=Path(stage);d=load(stage/'design.json')
    write(ROOT/'src/extensions.json',{k:dict(name=n,slug=s,host=HOST[k],func=FUNCTIONS[(int(k[1:])-12)//2]) for k,(n,s) in d['names'].items()})
    for k in keys or sorted(d['objects']):
        if cmd=='build':build(k,d,stage)
        else:check(k,True)
