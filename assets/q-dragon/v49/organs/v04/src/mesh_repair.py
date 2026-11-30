"""Repair source meshes in place by object identity and retain indexed animation and source metadata."""
import os, sys, subprocess, tempfile
from pathlib import Path
import bpy, numpy as np
from mathutils.kdtree import KDTree
from common import faces, meshpoints, shape_points
from geometry_checks import bvh, proper_hits, topology

SRC=Path(__file__).resolve().parent
def welded(v,f):
    p, ids, inv = np.unique(v,axis=0,return_index=True,return_inverse=True)
    return p,inv.ravel()[f],ids

def clean(v,f):
    p,f,source=welded(v,f)
    keep=np.all(np.diff(np.sort(f,axis=1),axis=1)>0,axis=1)
    f=f[keep]
    _,first,inv,cnt=np.unique(np.sort(f,axis=1),axis=0,return_index=True,return_inverse=True,return_counts=True)
    inv=inv.ravel()
    rank=(f[:,1]-f[:,0]).astype('i8')*(f[:,2]-f[:,1]).astype('i8')*(f[:,2]-f[:,0]).astype('i8')
    balance=np.bincount(inv,weights=np.sign(rank))
    # Paired, oppositely oriented interior faces cancel. Prefer the surviving orientation.
    valid=(balance[inv]*np.sign(rank)>0)
    cand=np.flatnonzero(valid);_,ix=np.unique(inv[cand],return_index=True)
    f=f[np.sort(cand[ix])]; used,inv=np.unique(f,return_inverse=True)
    return p[used],inv.reshape(f.shape),source[used]

def flags(v,f):
    result,w=topology(v,f)
    tr=bvh(v,f);h=proper_hits(v,f,tr,v,f,tr,same=w)
    return dict(self_pairs=len(h),duplicate_faces=result['duplicate_geometric_faces'],
                multi_edges=result['welded']['nonmanifold'],winding=result['welded']['winding_conflicts'],
                orphan=result['orphan_vertices'],zero=result['zero_area'],boundary=result['welded']['boundary']),h

def broken(d):return any(n for k,n in d.items() if k!='boundary')

def fair(v,f,hits):
    v=v.copy()
    edge=np.unique(np.sort(np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])),axis=1),axis=0)
    a,b=np.vstack((edge,edge[:,::-1])).T
    degree=np.maximum(np.bincount(a,minlength=len(v)),1)[:,None]
    for step in range(22):
        if not len(hits):break
        rr=np.unique(f[hits.ravel()])
        for _ in range(1+min(step//8,2)):
            rr=np.unique(np.r_[rr,b[np.isin(a,rr)]])
        for _ in range(2):
            total=np.stack([np.bincount(a,weights=c[b],minlength=len(v)) for c in v.T],axis=1)
            v[rr]+=.36*(total[rr]/degree[rr]-v[rr])
        tr=bvh(v,f);hits=proper_hits(v,f,tr,v,f,tr,same=f)
    return v

def distances(pts,tree):
    return np.fromiter((tree.find_nearest(v)[3] for v in pts),float,count=len(pts))

def surface_errors(old,of,v,f):
    # Vertex and face-centre samples from each surface, in component space.
    d=[]
    for p,t,q,g in ((old,of,v,f),(v,f,old,of)):
        points=np.vstack([p,take_centres(p,t)])
        if len(points)>24000:points=points[np.linspace(0,len(points)-1,24000).astype(int)]
        z=distances(points,bvh(q,g))*1000
        d.append({'samples':len(z),'p95_mm':float(np.percentile(z,95)),'max_mm':float(z.max())})
    return d

def take_centres(v,f):return v[f].mean(axis=1)

def reconstruct(v,f,closed,mode):
    with tempfile.TemporaryDirectory() as d:
        i,o=Path(d)/'source.npz',Path(d)/'result.npz'
        np.savez(i,v=v,f=f,closed=closed)
        candidates=[(412,.928),(390,.88),(390,.64)] if mode==2 else [(224,.63),(240,.30),(236,0.)]
        for resolution,reduction in candidates:
            subprocess.run([os.environ.get('Q49_PYTHON','python3'),str(SRC/'voxel_repair.py'),str(i),str(o),str(resolution),str(reduction),str(mode)],check=True)
            with np.load(o) as a:
                p,g,ids=clean(a['v'].astype('f4').astype(float),a['f'])
                stats,_=flags(p,g)
                if not broken(stats):return p,g,float(a['pitch'])
    raise ValueError('voxel surface failed the geometry checks')

def correspondence(v,f,target):
    tree=bvh(v,f)
    info=[tree.find_nearest(p) for p in target]
    idx=np.array([x[2] for x in info]);points=np.asarray([x[0][:] for x in info]);tri=v[f[idx]]
    a,b=tri[:,1]-tri[:,0],tri[:,2]-tri[:,0];r=points-tri[:,0];dot=lambda u,w:np.einsum('ij,ij->i',u,w)
    aa,bb,ab,ar,br=dot(a,a),dot(b,b),dot(a,b),dot(a,r),dot(b,r)
    det=np.maximum(aa*bb-ab*ab,1e-38);u=np.clip((bb*ar-ab*br)/det,0,1);z=np.clip((aa*br-ab*ar)/det,0,1)
    weights=np.stack((np.maximum(1-u-z,0),u,z),axis=1);weights/=weights.sum(1)[:,None]
    return f[idx],weights

def replace_mesh(ob,v,f,layers):
    old=ob.data;save=old.shape_keys
    action=save.animation_data.action if save and save.animation_data else None
    slot=save.animation_data.action_slot if action else None
    assert not ob.vertex_groups and not old.uv_layers and len(old.materials)==1 and not ob.modifiers,ob.name
    keys=[(k.name,k.value,k.slider_min,k.slider_max,k.interpolation,k.relative_key.name) for k in save.key_blocks] if save else []
    new=bpy.data.meshes.new(old.name+'_v04');new.from_pydata(v.tolist(),[],f.tolist());new.materials.append(old.materials[0]);new.update()
    new.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool));ob.data=new
    for i,(name,value,lo,hi,interp,rel) in enumerate(keys):
        key=ob.shape_key_add(name=name,from_mix=False)
        key.data.foreach_set('co',np.ascontiguousarray(layers[i],dtype='f4').ravel())
        key.slider_min=lo;key.slider_max=hi;key.value=value;key.interpolation=interp
    if keys:
        for n,_,_,_,_,rel in keys:new.shape_keys.key_blocks[n].relative_key=new.shape_keys.key_blocks[rel]
    if action:
        anim=new.shape_keys.animation_data_create();anim.action=action
        if slot:anim.action_slot=slot
    if old.users==0:bpy.data.meshes.remove(old)

def repair(ob):
    old=meshpoints(ob.data);of=faces(ob.data)
    oldkeys=[shape_points(k) for k in ob.data.shape_keys.key_blocks] if ob.data.shape_keys else []
    before,_=flags(old,of)
    v,f,ids=clean(old,of);metrics,hits=flags(v,f);method='cancel coincident faces and compact exact positions'
    if len(hits) and not metrics['multi_edges'] and not metrics['winding']:
        v=fair(v,f,hits);method+='; local fairing of crossing triangles'
    metrics,_=flags(v.astype('f4').astype(float),f)
    pitch=None
    if broken(metrics) or (before['boundary']==0 and metrics['boundary']) or metrics['boundary']>before['boundary']:
        v,f,pitch=reconstruct(old,of,before['boundary']==0,2 if ob.name=='Craniofacial_integument' else int('tertiary_bronchus' in ob.name))
        method='voxel union of solid' if before['boundary']==0 else 'thin tissue envelope of open source surface, with rim around its existing openings'
        if oldkeys:idx,weights=correspondence(old,of,v)
        layers=[v+np.einsum('ij,ijk->ik',weights,(k-old)[idx]) for k in oldkeys]
    else:
        layers=[v+(k-old)[ids] for k in oldkeys]
    motion_error=None
    if ob.name in {'VH_F_cartilage_of_tertiary_bronchus_L','VH_F_cartilage_of_lobar_bronchus_R','VH_F_cartilage_of_tertiary_bronchus_R','VH_F_hilum_R'}:
        # The original hilar key is near-affine. Evaluate the fitted motion on the repaired
        # surface to avoid nearby triangles acquiring different offsets at the inspiratory peak.
        base=np.c_[old,np.ones(len(old))];target=np.c_[v,np.ones(len(v))]
        layers=[v];motion_error=[]
        for k in oldkeys[1:]:
            matrix=np.linalg.lstsq(base,k,rcond=None)[0]
            assert np.linalg.det(matrix[:3,:])>.9
            layers.append(target@matrix)
            e=np.linalg.norm(base@matrix-k,axis=1)*1000
            motion_error.append(dict(max_mm=float(e.max()),rms_mm=float(np.mean(e**2)**.5)))
        method+='; fitted original inspiratory displacement field'
    evidence=surface_errors(old,of,v,f)
    replace_mesh(ob,v,f,layers)
    ob['v04_repair']=method
    return dict(method=method,source_metrics=before,result_metrics=flags(meshpoints(ob.data),faces(ob.data))[0],
                source_triangles=len(of),result_triangles=len(f),pitch_mm=pitch*1000 if pitch else None,
                source_to_result=evidence[0],result_to_source=evidence[1],retained_keys=len(oldkeys),motion_fit=motion_error)
