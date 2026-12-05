"""Apply the final vascular and airway fit to either native assembly from the released v13 rest meshes."""
import sys,bpy,numpy as np
from pathlib import Path
source=Path(__file__).resolve().parent; package=source.parent; sys.path.insert(0,str(source))
from form import vessel,vascular_parameters,throat,trachea
mode=sys.argv[sys.argv.index('--')+1]
ids=['A05','D09',*vascular_parameters,'B10'];base=package/'base/Dragon_M_v13.blend';lib=package/'base/Fit_Thorax.blend'
def native(m):
    a=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',a.ravel());return a
if mode=='library':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # The model uses a single uniform parent scale; stand-pose fields use real metres.
    scale=np.float32(1.8/(1.85050810-.01101906))
    with bpy.data.libraries.load(str(base)) as(src,dst):
        names={n.split(' | ')[0]:n for n in src.meshes if n.split(' | ')[0] in ids}
        assert set(names)==set(ids)
        dst.meshes=[names[c] for c in ids]
    blocks={}
    for c,m in zip(ids,dst.meshes):
        q=native(m)*scale
        result=throat(q) if c=='D09' else trachea(q) if c=='A05' else vessel(q,c)
        m.vertices.foreach_set('co',np.ascontiguousarray(result/scale,'f').ravel());m.update()
        m.name='M14 rest | '+c
        blocks[c]=m
    bpy.data.libraries.write(str(lib),set(blocks.values()),compress=True)
    print('THORAX',lib.stat().st_size,flush=True)
else:
    sc=bpy.context.scene;org={o['component_id']:o for o in sc.objects if o.get('component_id')}
    assert len(org)==104
    with bpy.data.libraries.load(str(lib),link=mode=='portable') as(src,dst):
        dst.meshes=['M14 rest | '+c for c in ids]
    for c,m in zip(ids,dst.meshes):
        assert m is not None and len(org[c].data.vertices)==len(m.vertices)
        org[c].data=m
    if mode=='portable':dst.meshes[0].library.filepath='//base/Fit_Thorax.blend'
    sc['M14 thoracic fit']='Lower pulmonary and coronary branches, capillary sample, trachea and oesophagus.'
    bpy.data.orphans_purge(do_recursive=True);bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True,relative_remap=False)
    print('UPDATED',mode,flush=True)
