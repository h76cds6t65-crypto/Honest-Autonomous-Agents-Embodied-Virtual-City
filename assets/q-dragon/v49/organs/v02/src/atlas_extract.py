"""Export directly from the reopened organ assembly for the registered eight-view atlas."""
from pathlib import Path
import sys
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import PACKAGE,SPEC,ORDER,world,evaluated,faces,write
def run(dest,assembly=None):
    dest.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(assembly or PACKAGE/'systems/Q_Organ_Systems_v02.blend'),load_ui=False)
    sc=bpy.context.scene
    for lc in bpy.context.view_layer.layer_collection.children:
        for child in lc.children:child.exclude=False
    sc.frame_set(1)
    mounts={o['organ_id']:o for o in sc.objects if 'organ_id' in o};assert len(mounts)==96
    meta={}
    for k,mount in sorted(mounts.items()):
        group=mount.instance_collection;meshes=[o for o in group.all_objects if o.type=='MESH' and not o.hide_render]
        assert meshes,k
        obs=[o for o in meshes if o.get('role') not in ('inner_reference','atlas_reference','measurement')]
        if not obs:obs=meshes
        rows=[];store={}
        for i,o in enumerate(obs):
            n=str(i);v=world(evaluated(o),np.array(mount.matrix_world))*1000
            f=faces(o.data);assert len(v) and len(f)
            store['v'+n]=v.astype('f4');store['f'+n]=f.astype('i4')
            mat=o.active_material;rgb=tuple(mat.diffuse_color)[:3] if mat else (.45,.40,.34)
            rows.append({'index':i,'name':o.name,'role':o.get('role',''),'source':o.get('source',''),
                         'rgb':list(rgb),'triangles':int(len(f))})
        np.savez(dest/(k+'.npz'),**store);meta[k]={'name':SPEC[k]['name'],'meshes':rows,'file':group.library.filepath}
    write(dest/'index.json',meta)
if __name__=='__main__':run(Path(sys.argv[-1]))
