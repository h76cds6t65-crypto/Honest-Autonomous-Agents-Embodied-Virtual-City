"""Build selected native v03 models in order, preserving upstream reference surfaces and mounts."""
import os,sys
from pathlib import Path
import bpy,numpy as np
ROOT=Path(__file__).resolve().parents[1];V02=ROOT.parent/'v02'
sys.path.insert(0,str(V02/'src'))
from common import MOUNTS,SPEC,inverse,faces,evaluated,load,write,digest
from geometry_checks import topology,bvh,proper_hits
from modeling import add_obj,tube
from assemblies import asset as previous
sys.path.insert(0,str(ROOT/'src'))
from duodenum import fit_distal
KEYS=('C01','C02','E01','E02','E03','E06','E10','E12')
def model(key):
    return ROOT/'models'/SPEC[key]['file'].replace('_v01','_v03')
def asset(key):
    return model(key) if key in KEYS else previous(key)

def curve(ctrl,n=55):
    t=np.linspace(0,1,n)[:,None];a,b,c,d=np.array(ctrl)
    return (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t**2*c+t**3*d
def preserve(col,name):
    obj=col.all_objects[name];obj.name='v02_ref_'+obj.name;obj['previous_role']=obj.get('role','anatomy')
    obj['role']='atlas_reference';obj.hide_render=True;obj.hide_viewport=True
    return obj
def branch(col,k,name,ctrl,r1,r2,role,inner_ratio):
    xyz=curve(ctrl);rad=np.linspace(r1,r2,len(xyz));source='Q49 v03 / individually registered curved channel in assembled Q-millimetres'
    for meshname,r,kind,color in [(name,rad,role,(.33,.50,.29) if k.startswith('E') else (.69,.39,.24)),
            ('Lumen_'+name,rad*inner_ratio,'working_lumen',(.32,.60,.69))]:
        v,f=tube(xyz,r,32);v=inverse(v*.001,MOUNTS[k]['rest'])
        ob=add_obj(col,meshname,v,f,kind,source,color)
        ob['v03_branch']=name;ob['stations']=len(xyz);ob['ring_size']=32
        if kind=='working_lumen':ob.hide_render=True;ob.display_type='WIRE'
def build(k,cache):
    bpy.ops.wm.open_mainfile(filepath=str(previous(k)),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    col=bpy.data.collections[k+'_'+SPEC[k]['slug']]
    if k=='E01':fit_distal(col)
    if k in ('C01','C02'):
        name='Renal_pelvis_to_ureter';preserve(col,name)
        if k=='C01':ctrl=[[30.7,17.5,360.7],[32.4,18.0,366.6],[25.3,21.3,371.6],[20.76,21.80,371.08]]
        else:ctrl=[[-29.9,17.9,366.1],[-29.7,18.0,371.4],[-23.0,19.5,372.4],[-19.12,19.48,371.88]]
        branch(col,k,name,ctrl,1.00,.57,'collecting_funnel',.72)
    if k in ('E02','E03','E06'):
        with np.load(cache/(k+'_cavity.npz')) as data:
            v=inverse(data['v']*.001,MOUNTS[k]['rest']);f=data['f']
        provenance=load(cache/(k+'_cavity.json'))
        ob=add_obj(col,'Continuous_lumen_'+k,v,f,'working_lumen','v03 / eroded union of native segmented bowel surfaces',(.74,.47,.30))
        ob.hide_render=True;ob.display_type='WIRE';ob['source_segments']=len(provenance['segments'])
        ob['grid_mm']=provenance['grid_mm'];ob['nominal_erosion_mm']=provenance['nominal_erosion_mm']
        ob['v03_lumen']=True
    if k=='E10':
        name='Gallbladder_neck_outlet';preserve(col,name)
        branch(col,k,name,[[-16.65,-10.0,383.2],[-16.1,-11.3,384.5],[-15.6,-12.4,387.0],[-14.5,-12.5,388.0]],.74,.56,'gallbladder_outlet',.68)
    if k=='E12':
        join=[-12.5,-10.4,384.5];hep=[-9.8,-9.75,390.55]
        inside_common=[-12.90,-10.20,383.83]
        parts=[
            ('common hepatic duct_FJ3079',[hep,[-9.9,-10.5,389.45],[-11.82,-10.88,386.02],inside_common],.62,.58,'anatomy'),
            ('cystic duct_FJ3080',[[-15.2,-12.40,387.50],[-14.4,-12.5,387.42],[-13.55,-11.5,386.0],join],.63,.48,'anatomy'),
            ('Common_bile_duct_to_duodenum',[join,[-14,-9.7,382.0],[-17.4,-5.7,374.4],[-19.8,.8,368.2]],.60,.52,'bile_outflow')]
        for name,ctrl,r1,r2,role in parts:
            preserve(col,name);branch(col,k,name,ctrl,r1,r2,role,.70)
    sc=bpy.context.scene;sc['interface_revision']='Q49 native v03';sc['previous_sha256']=digest(previous(k))
    bpy.ops.wm.save_as_mainfile(filepath=str(model(k)),compress=True)
def check(k,stage):
    path=model(k);bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);sc=bpy.context.scene
    assert sc['component_id']==k and sc['previous_sha256']==digest(previous(k)) and not bpy.data.libraries
    col=bpy.data.collections[k+'_'+SPEC[k]['slug']];out={}
    for ob in col.all_objects:
        if not (ob.get('v03_branch') or ob.get('v03_lumen') or ob.get('v03_distal_refit')):continue
        v=evaluated(ob);f=faces(ob.data);t,w=topology(v,f);bb=bvh(v,f)
        n=len(proper_hits(v,f,bb,v,f,bb,same=w))
        assert not any([n,*t['welded'].values(),t['orphan_vertices'],t['zero_area'],t['duplicate_geometric_faces']]),ob.name
        out[ob.name]=dict(triangles=len(f),self_crossings=n,topology=t['welded'],source=ob['source'])
        if ob.get('role')=='working_lumen' and ob.get('v03_branch'):
            ext=col.all_objects[ob['v03_branch']];a=evaluated(ext);g=faces(ext.data)
            # Coincident end planes delimit test ports. Check the two lateral walls independently.
            side=(int(ob['stations'])-1)*int(ob['ring_size'])*2
            nwall=len(proper_hits(v,f[:side],bvh(v,f[:side]),a,g[:side],bvh(a,g[:side])))
            assert nwall==0,ob.name
            out[ob.name]['lateral_wall_crossings']=nwall
    assert out
    rec=dict(component=k,sha256=digest(path),features=out,ports=len([o for o in col.all_objects if o.get('shared_connection')]))
    write(ROOT/'qa'/stage/(k+'.json'),rec);print('UNIT',stage,k,len(out),flush=True)
def systems():
    bpy.context.preferences.filepaths.save_version=0
    for old in sorted((V02/'systems').glob('*.blend')):
        new=ROOT/'systems'/old.name.replace('_v02','_v03')
        bpy.ops.wm.open_mainfile(filepath=str(old),load_ui=False)
        bpy.ops.wm.save_as_mainfile(filepath=str(new),compress=True,relative_remap=True)
        sc=bpy.context.scene
        for ob in sc.objects:
            k=ob.get('organ_id')
            if k not in KEYS:continue
            lib=ob.instance_collection.library;lib.filepath='//'+os.path.relpath(asset(k),new.parent)
            ob['source_model']=asset(k).name
        sc['geometry_revision']='Q49 organs v03 interfaces';sc['organ_assembly']='v03'
        bpy.ops.wm.save_as_mainfile(filepath=str(new),compress=True,relative_remap=False)
def verify_systems():
    rec={}
    for file in sorted((ROOT/'systems').glob('*.blend')):
        bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False);sc=bpy.context.scene
        mounts={o['organ_id']:o for o in sc.objects if o.get('organ_id')}
        prefix=file.stem.split('_')[2] if file.stem.startswith('Q_System_') else ''
        assert set(mounts)=={k for k in SPEC if k.startswith(prefix)}
        for key,o in mounts.items():
            lib=o.instance_collection.library
            assert Path(bpy.path.abspath(lib.filepath,library=lib.parent)).resolve()==asset(key).resolve() and any(x.type=='MESH' for x in o.instance_collection.all_objects)
        for lib in bpy.data.libraries:
            assert not lib.is_missing and Path(bpy.path.abspath(lib.filepath,library=lib.parent)).is_file()
        rec[file.name]=dict(components=len(mounts),sha256=digest(file))
    write(ROOT/'qa/systems.json',rec)
if __name__=='__main__':
    cmd,*args=sys.argv[sys.argv.index('--')+1:]
    (ROOT/'qa/first').mkdir(exist_ok=True);(ROOT/'qa/repeat').mkdir(exist_ok=True)
    if cmd=='build':
        cache=Path(args.pop(0)).resolve()
        for k in (args or KEYS):build(k,cache);check(k,'first')
    if cmd=='repeat':
        for k in KEYS:check(k,'repeat')
    if cmd=='assemble':systems();verify_systems()
