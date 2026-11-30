"""Link the effective independent organs and check every dependency from disk."""
from pathlib import Path
import sys,os
import bpy,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from fittings import HOST,reg,file,asset,PROP,write,digest
from rig_poses import POSES,set_pose
def mounts(sc):return {o['organ_id']:o for o in sc.objects if o.get('organ_id')}
def rel(f,d):return '//'+os.path.relpath(f,d)
def driver(o):
    return next((f.driver for f in o.animation_data.drivers if f.data_path=='location' and f.array_index==1),None) if o.animation_data else None
def assemble():
    bpy.context.preferences.filepaths.save_version=0
    for old in sorted((ROOT.parent/'v03/systems').glob('*.blend')):
        dst=ROOT/'systems'/old.name.replace('_v03','_v04');bpy.ops.wm.open_mainfile(filepath=str(old),load_ui=False)
        bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True,relative_remap=True);sc=bpy.context.scene;ms=mounts(sc);count=len(ms);sc[PROP]=0.
        for k,o in ms.items():
            if file(k).is_file():o.instance_collection.library.filepath=rel(file(k),dst.parent);o['source_model']=file(k).name
        if dst.name.startswith('GPT'):
            rig=sc.objects['RIG Dragon Q'];dr=sc.driver_add('["'+PROP+'"]').driver;dr.type='SCRIPTED';v=dr.variables.new();v.name='hip';v.type='TRANSFORMS';t=v.targets[0];t.id=rig;t.bone_target='thigh.L';t.transform_type='ROT_X';t.transform_space='LOCAL_SPACE';dr.expression='min(1.0, abs(hip) / 1.5707963)'
            for k in ('R01','R02','R03','R04','R06'):driver(ms[k]).expression=driver(ms['R05']).expression
            for k in ('A06','A07'):
                if driver(ms[k]):driver(ms[k]).expression=driver(ms['A05']).expression if driver(ms['A05']) else '0.0'
        for k,h in HOST.items():
            if h not in ms:continue
            name=k+'_'+reg()[k]['slug']
            with bpy.data.libraries.load(str(file(k)),link=True,relative=True) as (av,d):assert name in av.collections;d.collections=[name]
            g=d.collections[0];g.library.filepath=rel(file(k),dst.parent);m=ms[h];o=m.copy();m.users_collection[0].objects.link(o);o.name=k+' '+reg()[k]['name'];o.instance_collection=g
            o.hide_render=False;o.hide_viewport=False;o['organ_id']=k;o['source_model']=file(k).name;o['v04_mount_host']=h;count+=1
        for g in bpy.data.collections:
            if '96 independent' in g.name:g.name=g.name.replace('96 independent','104 independent')
        for doc in bpy.data.texts:
            if doc.name in ('開啟與檢視','Q49 器官讀我'):
                doc.clear();doc.write('Q 型 v49 器官 v04。總裝包含 104 個獨立部件。開啟包膜集合可切換外壁。單件、來源及重測紀錄請見 v04/README.md。')
        sc['organ_count']=count;sc['inventory_count']=count;sc['organ_assembly']='v04';sc['geometry_revision']='Q49 organs v04'
        bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True,relative_remap=False)
def verify():
    rows={}
    for f in sorted((ROOT/'systems').glob('*.blend')):
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False);sc=bpy.context.scene;ms=mounts(sc)
        prefix=f.stem.split('_')[2] if f.stem.startswith('Q_System_') else ''
        assert set(ms)=={k for k in reg() if k.startswith(prefix)}
        for k,o in ms.items():
            lib=o.instance_collection.library
            assert Path(bpy.path.abspath(lib.filepath,library=lib.parent)).resolve()==asset(k).resolve() and any(p.type=='MESH' for p in o.instance_collection.all_objects)
        for lib in bpy.data.libraries:assert lib.filepath.startswith('//') and not lib.is_missing and Path(bpy.path.abspath(lib.filepath,library=lib.parent)).is_file()
        rows[f.name]=dict(components=len(ms),sha256=digest(f))
        if f.name.startswith('GPT'):
            poses={}
            for n,c in POSES.items():set_pose(sc.objects['RIG Dragon Q'],c);bpy.context.view_layer.update();poses[n]={k:np.array(o.matrix_world).tolist() for k,o in ms.items()}
            write(ROOT/'qa/mounts.json',poses)
    assert len(rows)==12;write(ROOT/'qa/systems.json',rows)
if __name__=='__main__':assemble();verify()
