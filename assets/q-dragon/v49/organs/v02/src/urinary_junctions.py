"""Measure three anatomical duct endpoints against the current bladder lumen in the mounted character."""
from pathlib import Path
import sys
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import PACKAGE,evaluated,faces,world,write
from fit_check import Mesh
from verify_systems import paths
from rig_poses import POSES,set_pose
def run():
    bpy.ops.wm.open_mainfile(filepath=str(next((PACKAGE/'systems').glob('GPT*.blend'))),load_ui=False);sc=bpy.context.scene
    m=paths(sc);rig=sc.objects['RIG Dragon Q']
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.name not in ('80_RIG','Q49 · 96 independent organ components'):lc.exclude=True
    wall=next(o for o in m['C05'].instance_collection.all_objects if o.get('role')=='inner_reference')
    wf=faces(wall.data)
    outs={k:next(o for o in m[k].instance_collection.all_objects if o.get('v02_urinary_endpoint_vertices')) for k in ('C03','C04','C06')}
    results={}
    for pose,cfg in POSES.items():
        sc.frame_set(1);set_pose(rig,cfg);rows=[]
        for fr in np.arange(1,25.1,.5):
            sc.frame_set(int(fr),subframe=float(fr%1))
            bladder=Mesh(evaluated(wall),wf,np.array(m['C05'].matrix_world))
            margins={}
            for k,o in outs.items():
                vertices=world(evaluated(o),np.array(m[k].matrix_world))
                tip=vertices[list(o['v02_urinary_endpoint_vertices'])].mean(0)
                nearest,n,_,dist=bladder.tree.find_nearest(tip)
                inward=-(tip-np.array(nearest))@np.array(n)
                # Sign comes from a parity count, valid for this closed exterior, independent of normals.
                from mathutils import Vector
                direction=Vector((.913,.301,.276)).normalized();start=Vector(tip);count=0
                for _ in range(64):
                    hit,_,_,_=bladder.tree.ray_cast(start,direction,1.)
                    if hit is None:break
                    count+=1;start=hit+direction*1e-6
                margins[k]=float(dist*1000)*(1 if count%2==1 else -1)
            rows.append({'frame':float(fr),'insertion_mm':margins})
        results[pose]=rows
    write(PACKAGE/'qa'/'urinary_junctions.json',results)
    minima={k:min(r['insertion_mm'][k] for rows in results.values() for r in rows) for k in outs}
    print('URINARY inserted tip distances mm',minima,flush=True);assert min(minima.values())>.10,minima
if __name__=='__main__':run()
