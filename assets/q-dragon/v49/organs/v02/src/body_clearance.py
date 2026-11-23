"""Check every selected external surface against the actual deformed v49 torso in the dressed scene."""
from pathlib import Path
import sys
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import PACKAGE,load,evaluated,meshpoints,faces,world,join_parts,write
from rig_poses import POSES,set_pose
from fit_check import Mesh,enclosed_samples
from verify_systems import paths

def classify_outside(shell,points):
    from mathutils import Vector
    bad=0;least=1.e9
    directions=[Vector(a).normalized() for a in ((.87,.24,.39),(-.77,.53,.30),(.17,-.89,.40))]
    for p in points:
        nearest,normal,_,dist=shell.tree.find_nearest(p);least=min(least,dist)
        if (p-np.array(nearest))@np.array(normal)<=5.e-7:continue
        votes=0
        for direction in directions:
            start=Vector(p);count=0
            for _ in range(100):
                hit,_,_,_=shell.tree.ray_cast(start,direction,2.)
                if hit is None:break
                count+=1;start=hit+direction*1.e-6
            votes+=int(count%2==1)
        if votes<2:bad+=1
    return bad,float(least*1000)
def run():
    bpy.ops.wm.open_mainfile(filepath=str(next((PACKAGE/'systems').glob('GPT*.blend'))),load_ui=False)
    sc=bpy.context.scene;m=paths(sc);rig=sc.objects['RIG Dragon Q'];body=sc.objects['Body continuous torso cage']
    for mod in body.modifiers:
        if 'outline' in mod.name.lower():mod.show_viewport=False
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.name not in ('01_SKIN','80_RIG','Q49 · 96 independent organ components'):lc.exclude=True
    select=load(Path(__file__).with_name('representative_surfaces.json'));data={}
    for k,names in select.items():
        obs=[m[k].instance_collection.all_objects[n] for n in names];data[k]=(obs,[faces(o.data) for o in obs])
    result={}
    for pose,cfg in POSES.items():
        sc.frame_set(1);set_pose(rig,cfg);records={}
        for fr in (1,13):
            sc.frame_set(fr);dg=bpy.context.evaluated_depsgraph_get();ob=body.evaluated_get(dg)
            me=ob.to_mesh();skin=Mesh(meshpoints(me),faces(me),np.array(ob.matrix_world));ob.to_mesh_clear()
            rows={}
            for k,(obs,ff) in data.items():
                v,f=join_parts([(evaluated(o),sf) for o,sf in zip(obs,ff)])
                a=Mesh(v,f,np.array(m[k].matrix_world));out,d=classify_outside(skin,a.v[::max(1,len(a.v)//500)])
                rows[k]=dict(crossings=skin.count(a),outside_samples=out,minimum_sampled_distance_mm=d)
            records[str(fr)]=rows
        result[pose]=records
    write(PACKAGE/'qa'/'body_clearance.json',result)
    print('SHELL',[(p,fr,k,r['crossings'],r['outside_samples']) for p,fs in result.items() for fr,ks in fs.items() for k,r in ks.items() if r['crossings'] or r['outside_samples']],flush=True)
if __name__=='__main__':run()
