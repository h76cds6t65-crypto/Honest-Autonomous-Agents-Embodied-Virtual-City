"""Save and re-open each of the four named pieces of E06 in its original local coordinates."""
from pathlib import Path
import sys,hashlib
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import PACKAGE,model,meshpoints,faces,write,digest,set_view
from geometry_checks import topology,bvh,proper_hits
SEGMENTS={'Ascending':'ascending colon_FJ2566','Transverse':'transverse colon_FJ2572',
          'Descending':'descending colon_FJ2567','Sigmoid':'Sigmoid_target_segment'}
def geom(ob):
    v=meshpoints(ob.data);f=faces(ob.data)
    return hashlib.sha256(v.astype('<f4').tobytes()+f.astype('<i4').tobytes()).hexdigest()
def main(run):
    out={};bpy.context.preferences.filepaths.save_version=0
    for slug,name in SEGMENTS.items():
        bpy.ops.wm.open_mainfile(filepath=str(model('E06')),load_ui=False)
        old=bpy.context.scene.objects[name];signature=geom(old)
        file=PACKAGE/'segments'/('Q_Colon_'+slug+'_v02.blend')
        if run=='first':
            for ob in list(bpy.context.scene.objects):
                if ob!=old:bpy.data.objects.remove(ob,do_unlink=True)
            sc=bpy.context.scene;sc['component_id']='E06/'+slug;sc['parent_component']='E06'
            sc['segment_geometry_sha256']=signature;sc['source_attribution']=old['source']
            sc.name='E06 '+slug;set_view(sc,slug)
            bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True,relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False)
        sc=bpy.context.scene;obs=list(sc.objects);assert len(obs)==1 and not bpy.data.libraries and obs[0].name==name
        ob=obs[0];v=meshpoints(ob.data);f=faces(ob.data);t,wf=topology(v,f);tree=bvh(v,f)
        n=len(proper_hits(v,f,tree,v,f,tree,same=wf))
        assert geom(ob)==sc['segment_geometry_sha256']==signature and not n
        assert not any([t['zero_area'],t['duplicate_geometric_faces'],*t['welded'].values(),t['orphan_vertices']])
        out[slug]=dict(file=file.name,source=name,sha256=digest(file),geometry_sha256=signature,triangles=len(f),strict_self_crossings=n,closed=True)
        print('SEGMENT',run,slug,len(f),flush=True)
    write(PACKAGE/'qa'/run/'colon_segments.json',out)
if __name__=='__main__':main(sys.argv[-1])
