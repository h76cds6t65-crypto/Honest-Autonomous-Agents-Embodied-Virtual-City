"""Check joins on the alimentary route. Separate fluid seals are needed for a continuous 3-D flow model."""
from pathlib import Path
import sys
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import PACKAGE,evaluated,faces,join_parts,load,write
from fit_check import Mesh
from rig_poses import POSES,set_pose
from verify_systems import paths
def run():
    bpy.ops.wm.open_mainfile(filepath=str(next((PACKAGE/'systems').glob('GPT*.blend'))),load_ui=False)
    sc=bpy.context.scene;m=paths(sc);rig=sc.objects['RIG Dragon Q']
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.name not in ('80_RIG','Q49 · 96 independent organ components'):lc.exclude=True
    sel=load(Path(__file__).with_name('representative_surfaces.json'))
    order=['D10','E01','E02','E03','E04','ascending','transverse','descending','sigmoid','E07','E08']
    groups={}
    tested=[*zip(order,order[1:]),('E04','E05')]
    for tag in [*order,'E05']:
        k=tag if tag in sel else 'E06'
        names=sel[k] if tag==k else [n for n in sel[k] if n.lower().startswith(tag)]
        objects=[m[k].instance_collection.all_objects[n] for n in names];groups[tag]=(k,objects,[faces(o.data) for o in objects])
    out={}
    for pose,cfg in POSES.items():
        sc.frame_set(1);set_pose(rig,cfg);rec={}
        for fr in (1,13):
            sc.frame_set(fr);ge={}
            for tag,(k,objects,ff) in groups.items():
                v,f=join_parts([(evaluated(o),sf) for o,sf in zip(objects,ff)]);ge[tag]=Mesh(v,f,np.array(m[k].matrix_world))
            edges={}
            for a,b in tested:
                l,r=ge[a],ge[b];n=l.count(r);gap=None
                if not n:
                    gap=min(min(r.tree.find_nearest(v)[3] for v in l.v),min(l.tree.find_nearest(v)[3] for v in r.v))*1000
                edges[a+'-'+b]={'proper_surface_crossings':n,'symmetric_vertex_to_surface_min_mm_if_separate':gap}
            rec[str(fr)]=edges
        out[pose]=rec
    write(PACKAGE/'qa'/'digestive_junctions.json',out)
    for pose,frames in out.items():
        for fr,edges in frames.items():
            for a,b in tested:assert edges[a+'-'+b]['proper_surface_crossings']>0,(pose,fr,a,b)
    print('BOWEL',[(k,v['symmetric_vertex_to_surface_min_mm_if_separate']) for k,v in out['rest']['1'].items() if v['proper_surface_crossings']==0],flush=True)
if __name__=='__main__':run()
