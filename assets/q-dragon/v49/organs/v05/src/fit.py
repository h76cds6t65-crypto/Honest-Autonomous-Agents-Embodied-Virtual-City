"""Check every muscle endpoint against a rib, the actual sweat-pore ring against skin, and all six tissues against the posed exterior."""
from pathlib import Path
import json,sys
import numpy as np,bpy
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'src'))
from unit import IDS,file,write,evaluated,faces
from fittings import world,bvh
from geometry_checks import proper_hits
from rig_poses import POSES,set_pose,OUTER
from assembly import mounts
def winding(tree,point,dirn):
    d=np.asarray(dirn,float);d/=np.linalg.norm(d);q=point;total=0
    for _ in range(48):
        p,n,_,_=tree.ray_cast(q,d,.9)
        if p is None:return total
        total+=int(np.sign(np.asarray(n)@d));q=np.asarray(p)+d*.0000007
    raise ValueError('ray did not exit')
def run():
    info={}
    for k in ['G09','H08']:
        bpy.ops.wm.open_mainfile(filepath=str(file(k)),load_ui=False);info[k]=json.loads(bpy.context.scene['v05_design'])
    bpy.ops.wm.open_mainfile(filepath=str(next((V/'systems').glob('GPT*.blend'))),load_ui=False);sc=bpy.context.scene;rig=sc.objects['RIG Dragon Q'];ms=mounts(sc);groups={k:m.instance_collection.all_objects for k,m in ms.items()}
    skin=sc.objects[OUTER['body']]
    for mod in skin.modifiers:
        if 'outline' in mod.name.lower():mod.show_viewport=False
    def geo(o,k):return world(evaluated(o),np.array(ms[k].matrix_world)),faces(o.data)
    ribs={}
    for o in groups['H06']:
        s=o.name.lower().split()
        if len(s)<3 or s[0] not in ('left','right') or not s[2].startswith('rib_'):continue
        ix='first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth'.split().index(s[1])+1;ribs[s[0][0].upper()+str(ix).zfill(2)]=o
    assert len(ribs)==24;set_pose(rig,POSES['rest']);sc.frame_set(1);bpy.context.view_layer.update()
    pore=groups['G09']['Coil_to_surface_pore'];q=evaluated(pore)*1000;target=info['G09']['pore_ring'];ring=[np.linalg.norm(q-x,axis=1).argmin() for x in target];assert np.max(abs(q[ring]-target))<.0001
    ix=info['G09']['skin']['indices'];weights=np.array(info['G09']['skin']['weights']);anchors=[]
    for row in info['H08']['attachments']:
        v=evaluated(groups['H08'][row['object']])*1000
        for end,bone in [('start','upper'),('end','lower')]:
            i=np.linalg.norm(v-row[end],axis=1).argmin();assert np.linalg.norm(v[i]-row[end])<.0001;anchors.append((row['object'],i,row[bone]))
    out={};errors=[]
    for pose,conf in POSES.items():
        set_pose(rig,conf);sc.frame_set(1);bpy.context.view_layer.update();sv=evaluated(skin);sf=faces(skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data);st=bvh(sv,sf)
        co=weights@sv[ix];a,b,c=sv[ix];normal=np.cross(b-a,c-a);normal/=np.linalg.norm(normal);p=geo(pore,'G09')[0][ring];centre=p.mean(0);n=np.linalg.svd(p-centre,full_matrices=False)[2][-1];err=float(np.linalg.norm(centre-co)*1000);ang=float(np.degrees(np.arccos(np.clip(abs(n@normal),0,1))))
        marker=groups['G09']['05 port pore'].evaluated_get(bpy.context.evaluated_depsgraph_get());me=float(np.linalg.norm(world(np.array(marker.matrix_world)[:3,3],np.array(ms['G09'].matrix_world))-co)*1000)
        record=dict(pore_centre_mm=err,pore_marker_mm=me,pore_angle_deg=ang,anchors={},skin={});out[pose]=record
        if max(err,me)>.005 or ang>15:errors.append([pose,'pore',err,me,ang])
        for fr in (1,13,25):
            sc.frame_set(fr);bones={k:bvh(*geo(o,'H06')) for k,o in ribs.items()};mesh={};d=[]
            for nm,i,k in anchors:
                if nm not in mesh:mesh[nm]=geo(groups['H08'][nm],'H08')[0]
                d.append(bones[k].find_nearest(mesh[nm][i])[3]*1000)
            record['anchors'][str(fr)]=dict(count=len(d),max_mm=max(d))
            if max(d)>.035:errors.append([pose,fr,max(d)])
        sc.frame_set(1)
        for k in IDS:
            hits=outside=disagree=inside=near=0;furthest=0.
            for o in groups[k]:
                if not o.get('v05_tissue'):continue
                v,f=geo(o,k);pairs=proper_hits(v,f,bvh(v,f),sv,sf,st);hits+=len(pairs)
                if len(pairs):furthest=max(furthest,float(np.linalg.norm(v[f[np.unique(pairs[:,0])]].reshape(-1,3)-centre,axis=1).max()*1000))
                for j in np.linspace(0,len(v)-1,min(17,len(v))).astype(int):
                    pos=v[j]
                    if k=='G09' and st.find_nearest(pos)[3]<.00016 and np.linalg.norm(pos-centre)<.00029:near+=1;continue
                    w=[winding(st,pos,d)>0 for d in [[1,.023,.016],[-.93,.13,.05],[.08,1,-.04],[.04,-1,.05],[.039,.05,1]]]
                    inside+=int(all(w));outside+=int(not any(w));disagree+=int(any(w)!=all(w))
            record['skin'][k]=dict(crossing_pairs=hits,inside_samples=inside,outside=outside,ray_disagreements=disagree,near_pore_samples=near)
            if k=='G09':record['skin'][k]['furthest_pore_contact_mm']=furthest
            if (k!='G09' and hits) or (k=='G09' and furthest>.28) or outside or disagree:errors.append([pose,k,record['skin'][k]])
    write(V/'qa/tissue_fit.json',dict(poses=out,errors=errors));print('FIT ERRORS',errors,flush=True);assert not errors
if __name__=='__main__':run()
