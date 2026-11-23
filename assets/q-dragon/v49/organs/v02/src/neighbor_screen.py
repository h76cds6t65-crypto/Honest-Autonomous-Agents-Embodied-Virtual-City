"""Enumerate all strict intersections among the 26 selected components at two phases and three poses."""
import itertools,sys
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import PACKAGE,load,write,evaluated,faces,join_parts
from fit_check import Mesh
from rig_poses import POSES,set_pose
from verify_systems import paths
def run():
    bpy.ops.wm.open_mainfile(filepath=str(next((PACKAGE/'systems').glob('GPT*.blend'))),load_ui=False)
    sc=bpy.context.scene;mounts=paths(sc);rig=sc.objects['RIG Dragon Q']
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.name not in ('80_RIG','Q49 · 96 independent organ components'):lc.exclude=True
    select=load(Path(__file__).with_name('representative_surfaces.json'))
    groups={};fs={}
    for k,names in select.items():
        m=mounts[k].instance_collection.all_objects;groups[k]=[m[n] for n in names];fs[k]=[faces(o.data) for o in groups[k]]
    results={};above=set()
    for pose,cfg in POSES.items():
        sc.frame_set(1);set_pose(rig,cfg);out={}
        for fr in (1,13):
            sc.frame_set(fr);parts={}
            for k,obs in groups.items():
                v,f=join_parts([(evaluated(o),sf) for o,sf in zip(obs,fs[k])]);parts[k]=Mesh(v,f,np.array(mounts[k].matrix_world))
            crossings={}
            for a,b in itertools.combinations(parts,2):
                n=parts[a].count(parts[b])
                if n:crossings[a+'-'+b]=n
            out[str(fr)]=crossings;above.update(crossings)
        results[pose]=out
    write(PACKAGE/'qa'/'neighbor_screen.json',dict(components=len(groups),pairs_per_condition=len(groups)*(len(groups)-1)//2,
            unique_crossing_pairs=len(above),counts_by_pose_and_frame=results))
    print('SCREEN',len(above),sorted(above))
if __name__=='__main__':run()
