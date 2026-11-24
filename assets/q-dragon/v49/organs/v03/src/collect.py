"""Read posed organ and lumen geometry from the published native v02 character."""
from pathlib import Path
import sys
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
V02=ROOT.parent/'v02'
sys.path.insert(0,str(ROOT/"src"))
sys.path.insert(0,str(V02/'src'))
from common import load,write,evaluated,faces,world,digest
from repair_connections import asset
from assemblies import asset as previous_asset
from rig_poses import set_pose,POSES
from geometry_checks import bvh,proper_hits,edges
from itertools import combinations

def objectkey(key,name):
    return key+'|'+name

def estimate_depth(points,verts,faceset,tree):
    """Depth at crossing-adjacent vertices only. Use three independent parity rays."""
    from mathutils import Vector
    rays=[Vector(d).normalized() for d in [(0.92,0.29,0.26),(-.23,.93,.26),(.19,-.33,.925)]]
    result=0.
    for point in points:
        d=tree.find_nearest(point)[3]
        if d<1e-8:continue
        parity=[]
        for ray in rays:
            start=Vector(point);count=0
            for step in range(180):
                hit,_,_,dist=tree.ray_cast(start,ray,1.0)
                if hit is None:break
                count+=1;start=hit+ray*2e-8
            parity.append(count%2)
        if sum(parity)>=2:result=max(result,float(d)*1000)
    return result

def run(cache,stage):
    cache.mkdir(parents=True,exist_ok=True)
    source=ROOT if stage=='after' else V02
    destination=ROOT/'qa'/stage;destination.mkdir(exist_ok=True,parents=True)
    scene_file=next((source/'systems').glob('GPT*.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(scene_file),load_ui=False)
    sc=bpy.context.scene; mounts={o['organ_id']:o for o in sc.objects if o.get('organ_id')};rig=sc.objects['RIG Dragon Q']
    assert len(mounts)==96
    for key,mount in mounts.items():
        lib=mount.instance_collection.library
        assert Path(bpy.path.abspath(lib.filepath,library=lib.parent)).resolve()==(asset if stage=='after' else previous_asset)(key).resolve()
    for collection in bpy.context.view_layer.layer_collection.children:
        if collection.name not in ('80_RIG','Q49 · 96 independent organ components'):collection.exclude=True
    selection=load(V02/'src/representative_surfaces.json')
    expected=load(V02/'qa/neighbor_screen.json')['counts_by_pose_and_frame']
    meta={}; obs={}; topology={}
    for key,names in selection.items():
        col=mounts[key].instance_collection
        for ob in col.all_objects:
            if ob.type!='MESH' or ob.get('role')=='atlas_reference':continue
            name=objectkey(key,ob.name);obs[name]=ob
            vertices=evaluated(ob);tri=faces(ob.data)
            _,imap=np.unique(vertices,axis=0,return_inverse=True)
            edge=edges(imap.ravel()[tri]);topology[name]=tri
            meta[name]=dict(component=key,mesh=ob.name,role=ob.get('role',''),representative=ob.name in names,
                   closed=not any(edge.values()),boundary_edges=edge['boundary'],native_sha256=digest(Path(bpy.path.abspath(col.library.filepath))))
            if ob.get('v02_urinary_endpoint_vertices'):meta[name]['tip']=list(ob['v02_urinary_endpoint_vertices'])
    write(cache/'index.json',meta);np.savez(cache/'faces.npz',**topology)
    summary={};first_hits={}
    for pose,cfg in POSES.items():
        sc.frame_set(1);set_pose(rig,cfg);summary[pose]={}
        for frame in (1,13):
            sc.frame_set(frame);points={n:world(evaluated(o),np.array(mounts[meta[n]['component']].matrix_world)) for n,o in obs.items()}
            np.savez(cache/f'{pose}_{frame}.npz',**{n:(v*1000).astype('f4') for n,v in points.items()})
            chosen={k:[objectkey(k,s) for s in names] for k,names in selection.items()}
            bboxes={n:(v.min(0),v.max(0)) for n,v in points.items()}
            trees={n:bvh(points[n],topology[n]) for parts in chosen.values() for n in parts}
            rec={}; compare={}
            for a,b in combinations(selection,2):
                pair=a+'-'+b;partlist=[];bounds=[]
                for an in chosen[a]:
                    for bn in chosen[b]:
                        low,high=bboxes[an];otherlow,otherhigh=bboxes[bn]
                        if (high<otherlow).any() or (otherhigh<low).any():continue
                        A,B=points[an],points[bn];F,G=topology[an],topology[bn]
                        hits=proper_hits(A,F,trees[an],B,G,trees[bn])
                        if not len(hits):continue
                        ia,ib=np.unique(hits[:,0]),np.unique(hits[:,1]);va=A[np.unique(F[ia])];vb=B[np.unique(G[ib])]
                        xyz=np.vstack((A[F[ia]].reshape(-1,3),B[G[ib]].reshape(-1,3)))*1000;bounds.append(xyz)
                        item=dict(a=meta[an]['mesh'],b=meta[bn]['mesh'],triangle_pairs=len(hits),
                                  a_vertex_depth_in_b_mm=estimate_depth(va,B,G,trees[bn]) if meta[bn]['closed'] else None,
                                  b_vertex_depth_in_a_mm=estimate_depth(vb,A,F,trees[an]) if meta[an]['closed'] else None)
                        partlist.append(item)
                        if pose=='rest' and frame==1:
                            first_hits[an+'>'+bn+'_a']=ia;first_hits[an+'>'+bn+'_b']=ib
                if partlist:
                    xyz=np.vstack(bounds)
                    rec[pair]=dict(contacts=partlist,affected_triangle_bbox_mm=[xyz.min(0).tolist(),xyz.max(0).tolist()])
                    compare[pair]=sum(i['triangle_pairs'] for i in partlist)
            if stage=='before':assert compare==expected[pose][str(frame)],(pose,frame,{k:(v,expected[pose][str(frame)].get(k)) for k,v in compare.items() if expected[pose][str(frame)].get(k)!=v})
            summary[pose][str(frame)]=rec
            print('CONTACT',pose,frame,len(rec),flush=True)
    write(destination/'contacts.json',summary);np.savez(cache/'contact_faces.npz',**first_hits)
    write(destination/'review_scope.json',dict(character_sha256=digest(scene_file),organ_ids=list(selection),pairs_tested_per_condition=325,
          baseline_counts_cross_checked=(stage=='before'),poses=list(POSES),frames=[1,13],depth='maximum nearest-surface distance for inside vertices of intersecting triangles; open targets omitted'))
if __name__=='__main__':
    cache,stage=sys.argv[sys.argv.index('--')+1:];assert stage in ('before','after');run(Path(cache).resolve(),stage)
