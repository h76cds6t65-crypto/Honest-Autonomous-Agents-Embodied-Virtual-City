"""Inspect the evaluated meshes of the published Blender scene using triangle crossings and winding."""
from pathlib import Path
import hashlib,json,sys,time
import bpy,numpy as np
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from fit import MODEL,ROOT,SQUAT,TWIST
from demo import neutral,play
sys.path.insert(0,str(ROOT.parent/'v02/src'))
from geometry_checks import bvh,proper_hits,edges,self_test
from rig_poses import POSES as reference
BODY='Body continuous torso cage'
HEAD='Head v20 base (animeGirlBase)'
WINGS={s:[f'Wing membrane.{s}.{i}' for i in (0,1,2,3,'inner')] for s in 'LR'}
NATIVE=[BODY,HEAD,'Tail continuous quad curl',*[a+'.'+s for a in ('Eyeball v23','Ear shell','Horn v20','Wing arm') for s in 'LR']]+WINGS['L']+WINGS['R']
WALL='Q49 | Inner skin';OUTER='Q49 | Exterior envelope'
POSES={'stand':{},'arms_up':{'upper_arm.L':(0,0,100),'upper_arm.R':(0,0,-100),'forearm.L':(0,0,-12),'forearm.R':(0,0,12)},
       'sit':reference['sit'],'squat':SQUAT,'forward':{'spine.01':(22,0,0),'spine.02':(18,0,0),'neck':(7,0,0)},
       'knee120':reference['knee_bend_120'],'twist_L':TWIST,'twist_R':{k:tuple(-x for x in a) for k,a in TWIST.items()},
       'lateral':{'spine.01':(0,0,15),'spine.02':(0,0,15),'neck':(0,0,-8)},
       'stride_L':{'thigh.L':(-36,0,0),'shin.L':(12,0,0),'thigh.R':(22,0,0),'shin.R':(46,0,0),'upper_arm.L':(23,0,0),'upper_arm.R':(-23,0,0)},
       'head_wings_tail':{'neck':(8,16,0),'head':(6,12,0),'wing_arm.L':(12,17,16),'wing_arm.R':(12,-17,-16),**{f'tail.{i:02}':(4,4,2) for i in range(7)}}}
POSES['stride_R']={k[:-1]+('R' if k.endswith('L') else 'L'):v for k,v in POSES['stride_L'].items()}
for k in ('sit','squat','forward','arms_up'):POSES['half_'+k]={j:tuple(x*.5 for x in a) for j,a in POSES[k].items() if not j.startswith('_')}
def set_pose(sc,spec):
    rig=neutral(sc)
    for k,a in spec.items():
        if k.startswith('_'):continue
        p=rig.pose.bones[k];p.rotation_mode='XYZ';p.rotation_euler=np.radians(a)
    bpy.context.view_layer.update()
def mesh(ob,dg,raw=False):
    obj=ob.evaluated_get(dg);m=obj.to_mesh();m.calc_loop_triangles()
    v=np.empty((len(m.vertices),3),np.float32);m.vertices.foreach_get('co',v.ravel())
    f=np.empty((len(m.loop_triangles),3),np.int32);m.loop_triangles.foreach_get('vertices',f.ravel())
    transform=np.asarray(obj.matrix_world);v=v@transform[:3,:3].T+transform[:3,3];unconstrained=None
    if raw and (attr:=m.attributes.get('q49_unconstrained')):
        unconstrained=np.empty(v.shape,np.float32);attr.data.foreach_get('vector',unconstrained.ravel());unconstrained=unconstrained.astype(float)
    obj.to_mesh_clear();return v,f,unconstrained
def islands(n,f):
    parent=np.arange(n,dtype=np.int32)
    while True:
        rows=parent[f];lo=rows.min(1);mix=rows.max(1)!=lo
        if not mix.any():break
        rows=rows[mix];lo=lo[mix]
        for j in range(3):np.minimum.at(parent,rows[:,j],lo)
        while True:
            short=parent[parent]
            if np.array_equal(parent,short):break
            parent=short
    return np.unique(parent)
def bound(ob,dg):
    v,f,_=mesh(ob,dg);tri=v[f];return (v,f,bvh(v,f),tri.min(1),tri.max(1))
def crossings(v,f,s):
    w,g,tree,lo,hi=s
    near=((hi>=v.min(0))&(lo<=v.max(0))).all(1)
    if not near.any():return np.empty((0,2),np.int32)
    # A triangle outside the candidate shell box cannot intersect any shell triangle.
    tri=v[f];low=lo[near].min(0);high=hi[near].max(0)
    pick=np.flatnonzero(((tri.max(1)>=low)&(tri.min(1)<=high)).all(1))
    if not len(pick):return np.empty((0,2),np.int32)
    # Compact the submesh so BVHTree copies just the required vertices and faces.
    idx,remap=np.unique(f[pick],return_inverse=True);fv=remap.reshape(-1,3);vv=v[idx]
    pairs=proper_hits(vv,fv,bvh(vv,fv),w,g,tree)
    if len(pairs):pairs[:,0]=pick[pairs[:,0]]
    return pairs
D=np.array([[1.,.2137,.0391],[-.1631,1.,.2819],[.1139,-.2521,1.]]);D/=np.linalg.norm(D,axis=1)[:,None]
def parity(tree,p,d):
    q=p.copy();n=0;last=-1;step=2e-6
    for _ in range(128):
        hit,_,face,dist=tree.ray_cast(q,d,4.)
        if hit is None:return n%2
        if face!=last or dist>step*2:n+=1;step=2e-6
        else:step*=2
        q=np.asarray(hit)+d*step;last=face
    return None
def winding(v,f,p):
    a,b,c=[v[f[:,j]]-p for j in range(3)];an,bn,cn=[np.linalg.norm(j,axis=1) for j in (a,b,c)]
    dot=lambda x,y:np.einsum('ij,ij->i',x,y)
    return abs(np.arctan2(dot(a,np.cross(b,c)),an*bn*cn+dot(a,b)*cn+dot(b,c)*an+dot(c,a)*bn).sum()/(2*np.pi))>.5
def outside(s,points):
    bad=ties=0
    for p in points:
        a=[parity(s[2],p,d) for d in D]
        if a[0] is None or len(set(a))!=1:inside=winding(s[0],s[1],p);ties+=1
        else:inside=a[0]
        bad+=int(not inside)
    return bad,ties
def measure(v,f,s,idx):
    n=len(crossings(v,f,s));out,ties=outside(s,v[idx])
    return dict(pairs=n,outside_islands=out,ray_ties=ties)
def exterior(sc,dg):
    h=hashlib.sha256()
    for name in NATIVE:
        v,f,_=mesh(sc.objects[name],dg);h.update(v.astype('f').tobytes());h.update(f.tobytes())
    return h.hexdigest()
def set_visible(objs):
    for ob in objs:ob.hide_set(False)
def pore_indices(sc,dg,raw):
    mount=sc.objects['Mount_G09'];coll=bpy.data.collections['Q49 working geometry | G09']
    ob=next(o for o in coll.objects if o.name=='Coil_to_surface_pore')
    ev=ob.evaluated_get(dg);m=ev.to_mesh();t=np.asarray(mount.matrix_world)@np.asarray(ev.matrix_world)
    p=np.array([list(m.vertices[int(i)].co) for i in sc['q49_pore_ring']]);ev.to_mesh_clear()
    return [int(np.linalg.norm(raw-x,axis=1).argmin()) for x in (p@t[:3,:3].T+t[:3,3])]
def dump(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,default=lambda x:x.item(),separators=(',',':'))+'\n')
def run(cache,mode,keys):
    cache.mkdir(parents=True,exist_ok=True);self_test()
    original=mode=='original'
    source=next((ROOT.parent/'v05/systems').glob('GPT*.blend')) if original else MODEL
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
    if original:
        from native import body_copy,direct_case
        proxy=body_copy(sc,BODY);hashes={};extra={}
        for k,s in POSES.items():
            set_pose(sc,s);hashes[k]=exterior(sc,dg)
            visual=cache/(k+'.npz')
            if visual.is_file():extra[k]=direct_case(visual,bound(proxy,dg),islands,measure)
        dump(cache/'original.json',hashes);dump(cache/'native_surface.json',extra);return
    obs={o['component_id']:o for o in sc.objects if 'component_id' in o}
    inventory=json.loads((ROOT.parent/'v05/qa/inventory.json').read_text());assert set(inventory)==set(obs) and len(obs)==104
    for k,r in inventory.items():
        files={Path(bpy.path.abspath(x.library.filepath)).resolve() for x in bpy.data.collections['Q49 working geometry | '+k].objects}
        assert files=={(ROOT.parent/r['model']).resolve()},k
    libs={}
    for data in bpy.data.libraries:
        p=Path(bpy.path.abspath(data.filepath,library=data.parent)).resolve()
        assert data.filepath.startswith('//') and p.is_relative_to(ROOT.parent) and p.exists() and not data.is_missing
        libs[p.relative_to(ROOT.parent).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    dump(cache/'libraries.json',libs)
    set_visible([*obs.values(),sc.objects[OUTER],sc.objects[WALL]])
    moving=mode=='motion'
    if moving:play(sc,'MOTION')
    names=([f'frame_{i:02}' for i in range(1,14)] if moving else (keys or list(POSES)));reps={}
    for i,k in enumerate(names):
        t=time.monotonic()
        if moving:sc.frame_set(i+1)
        else:set_pose(sc,POSES[k])
        inn=bound(sc.objects[WALL],dg);ext=bound(sc.objects[OUTER],dg)
        assert np.all(np.ptp(inn[0],axis=0)>.35) and inn[0][:,2].max()>.75
        sample=inn[0][np.linspace(0,len(inn[0])-1,3000,dtype=int)]
        gap=[ext[2].find_nearest(p)[3]*1000 for p in sample]
        row=dict(case=k,rig_sha256=exterior(sc,dg),wall_edges=edges(inn[1]),wall_in_outer=measure(inn[0],inn[1],ext,islands(len(inn[0]),inn[1])),
                 gap_mm_p01_p50_p99=np.percentile(gap,[1,50,99]).tolist(),parts={})
        arm=sc.objects['RIG Dragon Q'];row['left_wrist_xyz_m']=list(arm.matrix_world@arm.pose.bones['forearm.L'].tail)
        visuals={};fig=k in ('stand','arms_up','forward','sit','squat') or (moving and i in (2,6,10))
        for key,o in sorted(obs.items()):
            v,f,raw=mesh(o,dg,True);assert len(v) and np.isfinite(v).all(),key
            tag=o['policy'];r=dict(policy=tag,vertices=len(v),triangles=len(f))
            if tag=='native_surface':
                names0={'G08':[BODY,HEAD],'J03':WINGS['L'],'J04':WINGS['R']}[key]
                native=np.vstack([mesh(sc.objects['Q49 source | '+p],dg)[0] for p in names0])
                def order(a):return a[np.lexsort((a[:,2],a[:,1],a[:,0]))]
                r['native_delta_mm']=np.linalg.norm(order(v)-order(native),axis=1).max()*1000
            else:
                sig=(key,hashlib.blake2s(f.tobytes()).digest())
                if sig not in reps:reps[sig]=islands(len(v),f)
                ref=reps[sig];r['islands']=len(ref);dv=np.linalg.norm(v-raw,axis=1)*1000
                r['max_response_mm']=round(float(dv.max()),5)
                if tag=='dermal_pore':
                    skin=bound(sc.objects['Q49 source | '+BODY],dg);pairs=crossings(v,f,skin)
                    ctr=v[pore_indices(sc,dg,raw)].mean(0);r['center_to_skin_mm']=skin[2].find_nearest(ctr)[3]*1000
                    r['contact_extent_mm']=float(np.linalg.norm(v[f[np.unique(pairs[:,0])]].reshape(-1,3)-ctr,axis=1).max()*1000) if len(pairs) else 0.
                    r['pore_contact_pairs']=len(pairs);r['outside_islands'],_=outside(skin,v[ref])
                else:
                    r.update(measure(v,f,ext if tag=='ocular_envelope' else inn,ref))
            row['parts'][key]=r
            if fig and key in ('A01','A02','A03','E09','D10','C01','C02','C05','R05','F01'):
                visuals['v'+key]=v.astype('f');visuals['f'+key]=f
        errors=[(key,r.get('pairs'),r.get('outside_islands')) for key,r in row['parts'].items() if r.get('pairs') or r.get('outside_islands') or r.get('contact_extent_mm',0)>.28 or r.get('native_delta_mm',0)>.001]
        if fig:np.savez(cache/(k+'.npz'),inner=inn[0].astype('f'),fi=inn[1],outer=ext[0].astype('f'),fo=ext[1],**visuals)
        dump(cache/(k+'.json'),row)
        print('QA',k,errors,row['wall_in_outer'],round(time.monotonic()-t,1),flush=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:];run(Path(args[0]).resolve(),args[1],args[2:])
