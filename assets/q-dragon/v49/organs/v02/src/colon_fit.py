"""Adjust the four colon segments in registered v49 coordinates, preserving the original atlas mesh on three segments."""
import numpy as np
from common import meshpoints,faces,world,inverse,MOUNTS,smoothstep
from modeling import set_mesh,tube
from geometry_checks import bvh
def fit(col):
    m=MOUNTS['E06']['rest']
    for ob in col.all_objects:
        if ob.type!='MESH' or ob.name.startswith('Sigmoid'):continue
        v=meshpoints(ob.data);f=faces(ob.data);w=world(v,m)*1000
        if ob.name.startswith('transverse'):
            x=w[:,0];ax=np.linspace(x.min(),x.max(),90);wt=np.exp(-.5*((ax[:,None]-x[None,:])/2.6)**2)
            cv=wt@w[:,1:]/wt.sum(1)[:,None];ctr=np.array([np.interp(x,ax,cv[:,a]) for a in [0,1]]).T
            dorsal=smoothstep((w[:,1]+23)/12)
            shift=3+4*dorsal;lateral=4*dorsal
            w[:,1:]=ctr+(w[:,1:]-ctr)*.60
        else:shift=12.;lateral=5.
        x,y,z=w.T
        dx=lateral*np.tanh(x/15)*smoothstep((z-314)/15)*smoothstep((380-z)/10)
        dx+=8*np.exp(-(x/13)**4)*smoothstep((333-z)/10)
        dy=-shift*smoothstep((z-326)/20)*smoothstep((387-z)/9)
        dy+=9*smoothstep((334-z)/9)*np.exp(-(x/23)**4)
        w[:,0]+=dx;w[:,1]+=dy
        if not ob.name.startswith('transverse'):
            z=w[:,2];ax=np.linspace(z.min(),z.max(),90);wt=np.exp(-.5*((ax[:,None]-z[None,:])/2.8)**2)
            centers=wt@w[:,:2]/wt.sum(1)[:,None];ctr=np.array([np.interp(z,ax,centers[:,a]) for a in [0,1]]).T
            weight=smoothstep((z-328)/9)
            ascending=ob.name.startswith('ascending')
            w[:,:2]-=(w[:,:2]-ctr)*((.15 if ascending else .25)*weight[:,None])
            if not ascending:w[:,0]+=7.5*weight
        if ob.name.startswith('transverse'):
            distance=np.linalg.norm(w-np.array([41.83,-14.65,367.88]),axis=1)
            w+=np.exp(-(distance/6.)**2)[:,None]*np.array([1.2,2.4,-1.35])
        set_mesh(ob,inverse(w*.001,m),f)
        if ob.name.startswith('transverse'):
            from repair import fix_reference
            fix_reference(ob)
        ob['v02_feature']='atlas mesh locally repositioned to clear kidneys, urethra and abdominal neighbours'
    desc=next(o for o in col.all_objects if o.name.startswith('descending'))
    vv=world(meshpoints(desc.data),m)*1000
    tree=bvh(vv,faces(desc.data));p,_,_,_=tree.find_nearest((14.,24.,309.))
    p=np.array(p);vnear=vv[(np.linalg.norm(vv-p,axis=1)<4)]
    if len(vnear):p=.55*p+.45*vnear.mean(0)
    anchors=np.array([p,[18,29,310],[21,34,317],[18,41,322],[12,45,329],[5,44,336],[2.6,41.3,343.7]],float)
    # Cubic Hermite segments keep the centerline smooth at every intermediate anchor.
    h=np.r_[0,np.cumsum(np.linalg.norm(np.diff(anchors,axis=0),axis=1))];t=np.linspace(0,h[-1],96)
    tangents=np.gradient(anchors,h,axis=0);path=[]
    for z in t:
        i=min(np.searchsorted(h,z,side='right')-1,len(anchors)-2);dt=h[i+1]-h[i];u=(z-h[i])/dt
        path.append((2*u**3-3*u*u+1)*anchors[i]+(u**3-2*u*u+u)*dt*tangents[i]+(-2*u**3+3*u*u)*anchors[i+1]+(u**3-u*u)*dt*tangents[i+1])
    rr=2.8+.38*np.sin(np.pi*t/h[-1])+.13*np.sin(12*np.pi*t/h[-1])
    v,f=tube(np.array(path),rr,32,True);sig=next(o for o in col.all_objects if o.name.startswith('Sigmoid'))
    set_mesh(sig,inverse(v*.001,m),f);sig['v02_feature']='pelvic sigmoid route from the descending colon to the native rectum'
