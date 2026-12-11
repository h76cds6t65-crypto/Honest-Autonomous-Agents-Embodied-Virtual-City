"""Publish actual evaluated standing-pose parts and verify them after opening each file."""
from pathlib import Path
import bpy, numpy as np, sys, json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import geo, mesh
from mathutils import Matrix
package,cache,report=map(lambda s:Path(s).resolve(),sys.argv[sys.argv.index('--')+1:])
meta=json.loads((cache/'organs/objects.json').read_text())
bpy.context.preferences.filepaths.save_version=0


def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def file_part(code):
    return package/'parts'/(code+'.blend')


def load_objects(path,link=False):
    with bpy.data.libraries.load(str(path),link=link) as (src,dst):
        dst.objects=list(src.objects)
    return dst.objects


def frame_view(center,size):
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                s=area.spaces.active
                s.region_3d.view_distance=max(.01,float(size)*1.9)
                s.region_3d.view_location=center
                s.shading.color_type='MATERIAL'


def difference(o,v,f):
    a,b,_=geo(o)
    delta=float(np.max(np.abs(a-v)))*1000 if a.shape==v.shape else None
    return delta,bool(b.shape==f.shape and np.array_equal(b,f))


def colors_match(ob, colors):
    current=[list(slot.material.diffuse_color)[:3] if slot.material else [.7]*3 for slot in ob.material_slots]
    return len(current)==len(colors) and (not current or np.allclose(current,colors,atol=0.000001,rtol=0))


diagnosis={}
for code in sorted(meta):
    bpy.ops.wm.open_mainfile(filepath=str(file_part(code)),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    ob,=sc.objects
    bpy.context.view_layer.update()
    a=np.load(cache/'organs/1'/(code+'.npz'))
    v,f,mi=a['v'],a['f'],a['mi']
    diff,same=difference(ob,v,f)
    source_colors=meta[code]['colors']
    same_mat=colors_match(ob,source_colors) and np.array_equal(geo(ob)[2],mi)
    update=not same_mat or not same or diff is None or diff>.00005
    if update:
        materials=list(ob.data.materials)
        nm=mesh(ob.name+' | M14',v,f)
        ob.data=nm
        ob.parent=None
        ob.matrix_world=Matrix.Identity(4)
        for i,color in enumerate(meta[code]['colors']):
            mat=materials[i] if i<len(materials) else bpy.data.materials.new(code+' tissue '+str(i))
            if not np.allclose(list(mat.diffuse_color)[:3],color,atol=.000001,rtol=0):
                mat=mat.copy()
                mat.name='M14 | '+mat.name
                mat.diffuse_color=(*color,1)
                if mat.node_tree:
                    for node in mat.node_tree.nodes:
                        if node.type=='BSDF_PRINCIPLED':node.inputs['Base Color'].default_value=(*color,1)
            nm.materials.append(mat)
        nm.polygons.foreach_set('material_index',np.ascontiguousarray(mi,'i'))
        sc.name=ob.name
        frame_view((v.min(0)+v.max(0))*.5,np.ptp(v,axis=0).max())
        ob['M14 export']='Standing pose, world coordinates in metres'
        bpy.data.orphans_purge(do_recursive=True)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(file_part(code)),compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(file_part(code)),load_ui=False,use_scripts=False)
        ob,=bpy.context.scene.objects
        bpy.context.view_layer.update()
    delta,top=difference(ob,v,f)
    assert top and delta<=.00005 and colors_match(ob,source_colors) and np.array_equal(geo(ob)[2],mi),(code,delta,top)
    diagnosis[code]=dict(triangles=len(f),max_axis_error_mm=delta,rebuilt=bool(ob.get('M14 export')),name=ob.name)
    print('part',code,update,flush=True)
folder=package/'systems'
folder.mkdir(exist_ok=True)
for group in 'ABCDEFGHJR':
    path=folder/(group+'.blend')
    codes=[k for k in sorted(meta) if k.startswith(group)]
    if not path.exists():
        empty()
        sc=bpy.context.scene
        sc.name='M14 system '+group
        lo,hi=[],[]
        for code in codes:
            o,=load_objects(file_part(code),True)
            sc.collection.objects.link(o)
            v=np.load(cache/'organs/1'/(code+'.npz'))['v']
            lo.append(v.min(0));hi.append(v.max(0))
        for lib in bpy.data.libraries:
            lib.filepath='//../parts/'+Path(lib.filepath).name
        low,high=np.min(lo,0),np.max(hi,0)
        frame_view((low+high)*.5,(high-low).max())
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    assert sorted(o['component_id'] for o in bpy.context.scene.objects)==codes
    assert sorted(lib.filepath for lib in bpy.data.libraries)==['//../parts/'+c+'.blend' for c in codes]
    for o in bpy.context.scene.objects:
        code=o['component_id']
        a=np.load(cache/'organs/1'/(code+'.npz'))
        dv,match=difference(o,a['v'],a['f'])
        assert match and dv<=.00005 and colors_match(o,meta[code]['colors']) and np.array_equal(geo(o)[2],a['mi'])
    print('system',group,len(codes),flush=True)
report.write_text(json.dumps(diagnosis,ensure_ascii=False,indent=1)+'\n')
