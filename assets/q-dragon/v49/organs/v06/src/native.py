"""Independent cross-check against the original torso mesh; local thickness by inward normal rays."""
import numpy as np
from geometry_checks import bvh

def body_copy(scene,name):
    proxy=scene.objects[name].copy();proxy.name='QA native torso without drawing outline';scene.collection.objects.link(proxy)
    for mod in list(proxy.modifiers):
        if 'outline' in mod.name.lower():proxy.modifiers.remove(mod)
    proxy.hide_render=True
    return proxy

def sample_thickness(v,f,inside):
    n=np.zeros_like(v);t=v[f];face=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    for j in range(3):np.add.at(n,f[:,j],face)
    if (t[:,0]*np.cross(t[:,1],t[:,2])).sum()<0:n=-n
    lengths=np.linalg.norm(n,axis=1);n/=np.maximum(lengths,1e-15)[:,None]
    x,y,z=v.T;x=abs(x)
    sets={'waist':(x<.072)&(z>.378)&(z<.403),
          'fingers_distal':(x>.220)&(z>.290)&(z<.338),
          'axillary_nearby':((x-.078)**2+(y-.003)**2+(z-.480)**2<.014**2)}
    out={}
    for k,mask in sets.items():
        inds=np.flatnonzero(mask&(lengths>0))
        assert len(inds)>30,k
        inds=inds[np.linspace(0,len(inds)-1,min(800,len(inds)),dtype=int)]
        distances=[];nearest=[]
        for i in inds:
            nearest.append(inside.find_nearest(v[i])[3]*1000)
            hit,_,_,dist=inside.ray_cast(v[i],-n[i],.008)
            if hit is not None:distances.append(dist*1000)
        out[k]=dict(native_vertices_sampled=len(inds),inward_ray_hits_within_8mm=len(distances),
                    normal_distance_mm_p10_p50_p90=np.percentile(distances,[10,50,90]).tolist() if distances else None,
                    nearest_surface_mm_p10_p50_p90=np.percentile(nearest,[10,50,90]).tolist())
    return out

def direct_case(path,skin,islands,measure):
    with np.load(path) as q:
        result={}
        for k in ('A01','A02','A03','C01','C02','C05','D10','E09','R05'):
            v=q['v'+k].astype(float);f=q['f'+k];result[k]=measure(v,f,skin,islands(len(v),f))
        if path.stem=='stand':
            result['regional_thickness']=sample_thickness(skin[0],skin[1],bvh(q['inner'],q['fi']))
    return result
