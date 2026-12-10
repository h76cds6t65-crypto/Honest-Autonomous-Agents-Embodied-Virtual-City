"""Run in an empty Blender instance. Arguments are MODEL, shared intersection library, output, first, last, suite."""
import bpy, sys, json, numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
model,lib,out,first,last,mode=sys.argv[sys.argv.index('--')+1:]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import geo
from meshcheck import Engine,Mesh,controls
e=Engine(lib);controls(e);bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
sheet=['M14 | Wing collision sheet.'+s for s in 'LR'];socket=['M14 | Wing socket.'+s for s in 'LR'];wing=['Wing_Membrane.'+s for s in 'LR'];spar=['Wing_Bones.'+s for s in 'LR']
wall=['M13 | Inner skin','M13 | Outer envelope'];base=['Body',*wall]
cloth=['Body','Blouse','Bodice','Skirt','Hair_Back','Hair_Back_Core',*['Sleeve_Puff.'+s for s in 'LR']]
with bpy.data.libraries.load(str(Path(model).resolve())) as (src,dst):
    if mode=='walls': names=base+[next(n for n in src.objects if n.startswith('M13 H09 '))]
    else:names=cloth+wing+spar+sheet+socket
    dst.objects=list(names)
for o in list(bpy.data.objects):
    if o.name not in sc.objects:sc.collection.objects.link(o)
sc.render.use_simplify=True;sc.render.simplify_subdivision=2
out=Path(out);out.mkdir(parents=True,exist_ok=True)
for fr in range(int(first),int(last)+1):
    sc.frame_set(fr);dg=bpy.context.evaluated_depsgraph_get()
    ms={n:Mesh(e,*geo(bpy.data.objects[n],dg)[:2]) for n in names};r={'frame':fr}
    if mode=='walls':
        body,h,i,j=ms['Body'],ms[names[-1]],ms[wall[0]],ms[wall[1]]
        r.update(body_self=e.check(body,body),inner_self=e.check(i,i),outer_self=e.check(j,j),wall_pairs=e.check(i,j),body_H09=e.check(body,h),inner_H09=e.check(i,h))
        if fr in (1,25,49,73):r['body_inner']=e.check(body,i)
    else:
        r['pairs']={n+'/'+k:e.check(ms[n],ms[k]) for n in cloth for k in wing+spar}
        r['bodice_body']=e.check(ms['Body'],ms['Bodice'])
        r['root']={s:e.check(ms[socket[j]],ms[spar[j]]) for j,s in enumerate('LR')}
        if fr in (1,25,49,73,97):
            r['sheet']={}
            for k,n in enumerate(sheet):
                o=bpy.data.objects[n];m=ms[n];src=ms[wing[k]];bt=BVHTree.FromPolygons(m.v.tolist(),m.f.tolist(),all_triangles=True)
                tr=src.v[src.f].astype('d');a=np.linalg.norm(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]),axis=1);pts=tr.mean(1)
                distances=np.array([bt.find_nearest(p)[3]*1000 for p in pts]);idx=np.argsort(distances);cum=np.cumsum(a[idx])
                p=m.v[m.f].astype('d');norm=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);size=np.linalg.norm(norm,axis=1);ids=np.flatnonzero(size>1e-10)[::13];normal=norm[ids]/size[ids,None];cent=p[ids].mean(1)
                hits=[sum(bt.ray_cast(q+sg*.002*t,-sg*t,.004)[0] is not None for q,t in zip(cent,normal)) for sg in (1,-1)]
                r['sheet'][n]={'median_mm':float(distances[idx[np.searchsorted(cum,.5*cum[-1])]]),'max_mm':float(distances.max()),'area_over_4mm':float(a[distances>4].sum()/a.sum()),'rays_per_side':len(ids),'hits_positive_negative':hits,'blender_two_sided':bool(o.collision.use and not o.collision.use_culling)}
    (out/(mode+f'_{fr:03d}.json')).write_text(json.dumps(r,sort_keys=True)+'\n');print(mode,fr,flush=True)
