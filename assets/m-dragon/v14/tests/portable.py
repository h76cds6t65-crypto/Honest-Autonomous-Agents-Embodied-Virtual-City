"""Check relative dependencies and compare native editable objects with the fully packed authoring master."""
from pathlib import Path
import sys, json, hashlib
import bpy, numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import geo
full,portable,out=map(lambda s:Path(s).resolve(),sys.argv[sys.argv.index('--')+1:])
required={'Body','Skirt','Bodice','Sleeve_Puff.L','Sleeve_Puff.R','Wing_Membrane.L','Wing_Membrane.R','M13 | Inner skin','M13 | Outer envelope','M14 | Wing collision sheet.L','M14 | Wing collision sheet.R'}
codes={'B05','B06','B07','B08','B09','B10','H09','A04','A05','D08','D09','E09','R05','C01','C02','G08','J03','J04'}
def inspect(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    with bpy.data.libraries.load(str(path)) as(src,dst):
        names=sorted(n for n in src.objects if n in required or (n.startswith('M13 ') and n.split(' | ')[0][4:] in codes))
        dst.objects=list(names)
    for o in list(bpy.data.objects):
        if o.name not in sc.objects:sc.collection.objects.link(o)
    sc.render.use_simplify=True;sc.render.simplify_subdivision=2
    rows={}
    for fr in [1,25,49,73]:
        sc.frame_set(fr);dg=bpy.context.evaluated_depsgraph_get()
        for n in names:
            v,f,mi=geo(bpy.data.objects[n],dg);assert len(f)>0,n
            h=hashlib.sha256()
            for a in [v,f,mi]:h.update(a.tobytes())
            rows[n+'/'+str(fr)]=h.hexdigest()
        print('portable',path.name,fr,flush=True)
    return rows

# Read the master directly to verify the actual scene paths. Appending individual objects
# has different Library bookkeeping and is used only for the coordinate comparison.
bpy.ops.wm.open_mainfile(filepath=str(portable),load_ui=False,use_scripts=False)
sc=bpy.context.scene
diaphragm=next(o for o in sc.objects if o.get('component_id')=='A04')
users=bpy.data.user_map(subset=[diaphragm,diaphragm.data])
assert set(users[diaphragm.data])=={diaphragm}
other=sorted([u.bl_rna.identifier,u.name] for u in users[diaphragm] if u!=diaphragm)
assert all(kind in ('Scene','Collection') for kind,name in other)
dependencies=dict(mesh=diaphragm.data.name,mesh_used_by=[diaphragm.name],object_used_by=other)
ids=sorted(o.get('component_id') for o in sc.objects if o.get('component_id'))
assert len(ids)==len(set(ids))==104
assert sc.objects[next(o.name for o in sc.objects if o.get('component_id')=='A04')]['M14 diaphragm guard, local mm']==1.75
assert sc.objects['Bodice'].modifiers.get('M14 | Open fabric edges')
assert len(sc.objects['M13_Rig'].data.bones)==30
libs={}
for lib in bpy.data.libraries:
    target=Path(bpy.path.abspath(lib.filepath)).resolve()
    assert lib.filepath.startswith('//') and target.is_file() and target.is_relative_to(portable.parent),(lib.name,lib.filepath)
    libs[lib.filepath]=target.stat().st_size
images={i.name:hashlib.sha256(i.packed_file.data).hexdigest() for i in bpy.data.images if i.type=='IMAGE' and i.packed_file}
old=inspect(full);new=inspect(portable)
mismatches=[k for k in old if old[k]!=new.get(k)]
data=dict(organs=len(ids),bones=30,mesh_pose_comparisons=len(old),mismatches=mismatches,libraries=libs,packed_images=images,diaphragm_dependencies=dependencies)
out.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')
assert not mismatches,mismatches
