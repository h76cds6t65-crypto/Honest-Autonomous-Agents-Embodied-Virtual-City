"""Relink upstream native assemblies. The dressed character keeps its local rig and 96 live mounts."""
from pathlib import Path
import os,sys
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import PACKAGE,BASE,RIGHT_LUNG,SPEC,ORDER,model

def asset(k):
    if k in ORDER:return model(k)
    if k=='A03':return RIGHT_LUNG
    return BASE/'models'/SPEC[k]['file']
def linkpath(p,d):return '//'+os.path.relpath(p,d)
def externalize_static_character_data(original):
    # Preserve editable original objects, any animated shape keys and every armature modifier.
    # Reference identical stock mesh data and packed images from the upstream v01 character.
    static={o.data.name:o.data for o in bpy.context.scene.objects if o.type=='MESH'
            and not o.data.library and not (o.data.shape_keys and o.data.shape_keys.animation_data)}
    pictures={x.name:x for x in bpy.data.images if not x.library and x.packed_file}
    with bpy.data.libraries.load(str(original),link=True) as (source,dest):
        assert set(static)<=set(source.meshes) and set(pictures)<=set(source.images)
        dest.meshes=list(static);dest.images=list(pictures)
    for item in dest.meshes:static[item.name].user_remap(item)
    for item in dest.images:pictures[item.name].user_remap(item)
    for holder,old in [(bpy.data.meshes,static),(bpy.data.images,pictures)]:
        for obj in old.values():
            if obj.users==0:holder.remove(obj)
    ref=next(lib for lib in bpy.data.libraries if Path(bpy.path.abspath(lib.filepath)).resolve()==original)
    ref.filepath=linkpath(original,PACKAGE/'systems')
def build():
    bpy.context.preferences.filepaths.save_version=0
    by_name={row['file']:k for k,row in SPEC.items()}
    for old in sorted((BASE/'systems').glob('*.blend')):
        new=PACKAGE/'systems'/old.name.replace('_v01','_v02')
        bpy.ops.wm.open_mainfile(filepath=str(old),load_ui=False)
        # Establish the new base directory before assigning any child paths.
        bpy.ops.wm.save_as_mainfile(filepath=str(new),compress=True,relative_remap=True)
        sc=bpy.context.scene
        for lib in list(bpy.data.libraries):
            k=by_name[Path(lib.filepath).name];lib.filepath=linkpath(asset(k),new.parent)
        for ob in sc.objects:
            if 'organ_id' in ob:ob['source_model']=asset(ob['organ_id']).name
        sc['geometry_revision']='Q49 organs v02';sc['organ_assembly']='v02'
        for t in bpy.data.texts:
            if t.name in ('開啟與檢視','Q49 器官讀我'):
                t.write('\n器官更新 v02。96 件中，23 件取自 v02/models，右肺採用 v02-c01，其餘取自 v01/models。保留資料夾的相對位置。')
        bpy.ops.wm.save_as_mainfile(filepath=str(new),compress=True,relative_remap=False)
        if old.name.startswith('GPT'):
            externalize_static_character_data(old.resolve())
            bpy.ops.wm.save_as_mainfile(filepath=str(new),compress=True,relative_remap=False)
        print('ASSEMBLED',new.name,new.stat().st_size,flush=True)
if __name__=='__main__':build()
