"""Regression for the neighboring tissues moved after the multi-angle fit review."""
from pathlib import Path
import sys
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import PACKAGE,load,write,evaluated,faces,join_parts
from fit_check import Mesh
from rig_poses import POSES,set_pose
from verify_systems import paths
PAIRS=[('C01','E06'),('C02','E06'),('C06','E06'),('D10','E06'),('E01','E03'),('E01','E06'),
       ('E01','E10'),('E01','E11'),('E02','E06'),('E03','E06'),('E06','E11'),('E06','E12'),
       ('E06','E13'),('E12','B11'),('E12','E13'),('E05','E06')]
def run():
    bpy.ops.wm.open_mainfile(filepath=str(next((PACKAGE/'systems').glob('GPT*.blend'))),load_ui=False)
    sc=bpy.context.scene;m=paths(sc);rig=sc.objects['RIG Dragon Q']
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.name not in ('80_RIG','Q49 · 96 independent organ components'):lc.exclude=True
    selection=load(Path(__file__).with_name('representative_surfaces.json'));data={}
    for k in {k for pair in PAIRS for k in pair}:
        obs=[m[k].instance_collection.all_objects[n] for n in selection[k]];dynamic=any(o.data.shape_keys and o.data.shape_keys.animation_data for o in obs)
        data[k]=(obs,[faces(o.data) for o in obs],dynamic)
    records={}
    for pose,cfg in POSES.items():
        sc.frame_set(1);set_pose(rig,cfg);rows=[];static={}
        for fr in np.arange(1,25.1,.5):
            sc.frame_set(int(fr),subframe=float(fr%1));meshes={}
            for k,(obs,ff,dynamic) in data.items():
                if k in static:meshes[k]=static[k];continue
                v,f=join_parts([(evaluated(o),sf) for o,sf in zip(obs,ff)])
                meshes[k]=Mesh(v,f,np.array(m[k].matrix_world))
                if not dynamic:static[k]=meshes[k]
            rows.append({'frame':float(fr),'crossings':{a+'-'+b:meshes[a].count(meshes[b]) for a,b in PAIRS}})
        records[pose]=rows
    write(PACKAGE/'qa'/'target_clearance.json',records)
    issues=[(p,row['frame'],k,v) for p,rows in records.items() for row in rows for k,v in row['crossings'].items() if v]
    print('TARGET CLEARANCE',len(issues),issues[:6],flush=True);assert not issues
if __name__=='__main__':run()
