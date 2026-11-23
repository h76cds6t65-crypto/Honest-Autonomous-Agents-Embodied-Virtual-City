"""Subdivide the closed atlas surface and apply the exact same stencil to each filling pose."""
import numpy as np
from common import faces,meshpoints,shape_points
from modeling import set_mesh,shape
def soften(ob):
    data=ob.data;original=meshpoints(data)
    v,starts,inv=np.unique(original,axis=0,return_index=True,return_inverse=True)
    f=inv.ravel()[faces(data)]
    layers=[(k.name,shape_points(k)[starts]) for k in list(data.shape_keys.key_blocks)[1:]] if data.shape_keys else []
    sets=[v]+[a for _,a in layers]
    for _ in range(2):
        directed=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
        ed,inverse,counts=np.unique(np.sort(directed,axis=1),axis=0,return_inverse=True,return_counts=True)
        inverse=inverse.ravel();assert (counts==2).all()
        tip=np.r_[f[:,2],f[:,0],f[:,1]]
        a,b=ed.T;degree=np.bincount(ed.ravel(),minlength=len(sets[0]))
        n=len(sets[0]);updated=[]
        for v in sets:
            neighbors=np.zeros_like(v);np.add.at(neighbors,a,v[b]);np.add.at(neighbors,b,v[a])
            old=.84*v+.16*neighbors/degree[:,None]
            opposite=np.zeros((len(ed),3));np.add.at(opposite,inverse,v[tip])
            mids=.425*(v[a]+v[b])+.075*opposite
            updated.append(np.vstack([old,mids]))
        m0,m1,m2=inverse.reshape(3,-1)+n;x,y,z=f.T
        f=np.vstack([np.stack([x,m0,m2],axis=1),np.stack([m0,y,m1],axis=1),
                     np.stack([m2,m1,z],axis=1),np.stack([m0,m1,m2],axis=1)])
        sets=updated
    if data.shape_keys:ob.shape_key_clear()
    set_mesh(ob,sets[0],f)
    for (name,_),v in zip(layers,sets[1:]):shape(ob,name,v,[(1,0.),(13,1.),(25,0.)])
    ob['v02_multiview_revision']='Two topology-preserving refinements of the faceted silhouette, applied to rest and filling coordinates.'
