"""Check that the saved, complete candidate opens and resolves its five mesh libraries."""
from pathlib import Path
import sys,json,hashlib
import bpy

root, output=map(Path,sys.argv[sys.argv.index('--')+1:])
root=root.resolve()
model=root/'Dragon_M_v14_A04.blend'
bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
scene=bpy.context.scene
parts=[o for o in scene.objects if o.get('component_id')]
codes={o['component_id']:o for o in parts}
assert len(parts)==len(codes)==104 and len(scene.objects['M13_Rig'].data.bones)==30
a=codes['A04']
assert [x.type for x in a.modifiers]==['ARMATURE','NODES','WELD']
assert a['M14 diaphragm guard, local mm']==1.75
assert a.modifiers[1].node_group.name=='M14 | A04 shared displacement'
assert not any(o.name.startswith('Trial |') for o in scene.objects)
assert len(codes['C02'].data.polygons)==80574 and codes['C02'].get('M14 | right kidney closed patch')
assert scene.objects['Bodice'].modifiers.get('M14 | Open fabric edges')
libs={}
for lib in bpy.data.libraries:
    p=Path(bpy.path.abspath(lib.filepath)).resolve()
    assert lib.filepath.startswith('//base/') and p.is_relative_to(root) and p.is_file()
    libs[lib.filepath]=p.stat().st_size
images={i.name:hashlib.sha256(i.packed_file.data).hexdigest() for i in bpy.data.images if i.type=='IMAGE' and i.packed_file}
base=json.loads((root/'measurements/portable.json').read_text())
assert libs==base['libraries'] and images==base['packed_images']
data=dict(input_sha256=hashlib.sha256(model.read_bytes()).hexdigest(),version=bpy.app.version_string,
          components=len(parts),bones=30,libraries=libs,packed_images=images,
          probe_scope='C01 in full candidate. A04 fixture separate.',
          component_ids=sorted(codes))
output.write_text(json.dumps(data,indent=1)+'\n')
print('complete assembly',len(parts),len(libs),len(images))
