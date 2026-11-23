"""Local reference-mesh repairs, plus explicit alternatives for a collapsed thin organ shell."""
import numpy as np
from mathutils import Vector
from common import meshpoints,faces
from geometry_checks import bvh,proper_hits,topology
from modeling import set_mesh,triangulate_strip

def unique_mesh(v,f):
    v,inv=np.unique(v,axis=0,return_inverse=True);f=inv.ravel()[f]
    valid=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,2]!=f[:,0]);f=f[valid]
    _,idx=np.unique(np.sort(f,axis=1),axis=0,return_index=True);f=f[np.sort(idx)]
    used,inv=np.unique(f,return_inverse=True);return v[used],inv.reshape(f.shape)
def cross_ids(v,f):
    tree=bvh(v,f);return proper_hits(v,f,tree,v,f,tree,same=f)
def smooth_at_crossings(v,f):
    edges=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[0,2]]]),axis=1),axis=0)
    a,b=np.vstack([edges,edges[:,::-1]]).T
    for step in range(64):
        hits=cross_ids(v,f)
        if not len(hits):return v
        ids=np.unique(f[hits.ravel()]);belt=ids
        for depth in range(1+min(step//18,2)):
            belt=np.unique(np.r_[belt,b[np.isin(a,belt)]])
        total=np.zeros_like(v);np.add.at(total,a,v[b]);mean=total/np.maximum(1,np.bincount(a,minlength=len(v)))[:,None]
        v[belt]+=.27*(mean[belt]-v[belt]);v[ids]+=.19*(mean[ids]-v[ids])
    return v
def radial_surface(v,f,inner=None):
    tree=bvh(v,f);c=(v.min(0)+v.max(0))/2
    size=float(np.linalg.norm(v.max(0)-v.min(0)));rings=[];ns=96;levels=60
    direction=lambda a,b:np.array([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)])
    def hit(d):
        co,_,_,_=tree.ray_cast(Vector(c+2*size*d),Vector(-d),4*size)
        if co is None:return c-d*size
        return np.array(co)
    # The center of the bounding box can sit outside the renal hilum. Choose an interior origin
    # using widely distributed oriented rays, then verify every actual reconstruction ray.
    tests=[direction(a,b) for b in np.linspace(-1.45,1.45,11) for a in np.linspace(0,2*np.pi,28,endpoint=False)]
    middle=c.copy();span=np.ptp(v,axis=0);best=-np.inf;best_center=c.copy()
    for dx in (0,-.15,.15,-.28,.28):
        for dy in (0,-.16,.16):
            for dz in (0,-.16,.16):
                c=middle+span*np.array([dx,dy,dz])
                rs=np.array([(hit(d)-c)@d for d in tests])
                score=np.percentile(rs,1)+.35*rs.min()
                if score>best:best,best_center=score,c.copy()
    c=best_center
    phi=np.linspace(-np.pi/2,np.pi/2,levels+1)
    dirs=np.asarray([[direction(a,p) for a in np.arange(ns)*2*np.pi/ns] for p in phi])
    radii=np.array([[(hit(d)-c)@d for d in row] for row in dirs])
    ok=radii>size*.045
    if not np.all(ok):
        # Hilum openings can leave a narrow band with no same-side measurement.
        # Interpolate this band from its angular neighbours without folding through the origin.
        radii[~ok]=0.
        while not ok.all():
            total=np.zeros_like(radii);num=np.zeros_like(radii)
            for axis,step in [(1,-1),(1,1),(0,-1),(0,1)]:
                rr=np.roll(radii,step,axis);oo=np.roll(ok,step,axis)
                if axis==0:oo[0 if step>0 else -1]=False
                total+=rr*oo;num+=oo
            update=(~ok)&(num>0);assert update.any()
            radii[update]=total[update]/num[update];ok|=update
    radii[0]=np.mean(radii[0]);radii[-1]=np.mean(radii[-1])
    for _ in range(2):
        avg=(np.roll(radii,1,1)+np.roll(radii,-1,1)+np.roll(radii,1,0)+np.roll(radii,-1,0))*.25
        radii[1:-1]=.78*radii[1:-1]+.22*avg[1:-1]
    grid=c+dirs*radii[:,:,None]
    vertices,tri=triangulate_strip(grid[1:-1],True)
    vertices[-2]=c+np.array([0,0,-radii[0,0]]);vertices[-1]=c+np.array([0,0,radii[-1,0]])
    if inner is not None:
        radial=vertices-c;n=np.linalg.norm(radial,axis=1)
        internal=c+radial*((n-inner)/n)[:,None]
        tri=np.vstack([tri,tri[:,::-1]+len(vertices)]);vertices=np.vstack([vertices,internal])
    return vertices,tri
def fix_reference(ob):
    v,f=unique_mesh(meshpoints(ob.data),faces(ob.data))
    original=v.copy()
    t,_=topology(v,f)
    method='exact weld and duplicate removal; local fairing of intersecting triangles'
    if t['welded']['nonmanifold'] and 'cortex' in ob.name:
        v,f=radial_surface(original,f);method='outer-cortex envelope sampled directly from the original outer surface'
    else:
        v=smooth_at_crossings(v,f);t,_=topology(v,f)
        if len(cross_ids(v,f)) or t['welded']['winding_conflicts'] or t['welded']['nonmanifold']:
            if 'capsule' in ob.name or 'cortex' in ob.name:
                v,f=radial_surface(original,f,inner=.00028 if 'capsule' in ob.name else None)
                method='radial outer surface sampled from source; paired 0.28 mm inner surface for capsule'
    set_mesh(ob,v,f)
    ob['v02_feature']=method;return method
def thin_tube(ob,factor):
    v=meshpoints(ob.data);f=faces(ob.data);rings=v[:-2].reshape(-1,14,3);center=rings.mean(1)
    rings[:]=center[:,None,:]+(rings-center[:,None,:])*factor
    set_mesh(ob,v,f);ob['v02_feature']='reduced tube calibre around the original editable centerline'
