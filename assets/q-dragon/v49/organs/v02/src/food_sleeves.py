"""Separate hollow tissue sleeves for four previously separated consecutive digestive components."""
from pathlib import Path
import numpy as np
from common import MOUNTS,inverse,load
from modeling import add_obj,tube
def add_if_needed(key,col):
    records=load(Path(__file__).with_name('food_junctions.json'))
    if key not in records:return
    r=records[key];a,b=np.array(r['s']),np.array(r['t']);axis=b-a;axis/=np.linalg.norm(axis)
    depth=r['insertion_mm'];start=a-depth*axis;end=b+depth*axis
    sides=28;t=np.linspace(0,1,29)[:,None];path=(1-t)*start+t*end
    # The inner and outer wall meet through annular rims, with an open bore at each end.
    rad=r['radius_mm']*(.88+.12*np.sin(np.pi*t.ravel()))
    v,outer=tube(path,rad,sides,False);iv,inner=tube(path,rad*.66,sides,False)
    n=len(v);rim=[]
    for i in range(sides):
        j=(i+1)%sides
        rim.extend([(i,n+j,j),(i,n+i,n+j)])
        a1,b1=n-sides+i,n-sides+j
        rim.extend([(a1,b1,b1+n),(a1,b1+n,a1+n)])
    vv=inverse(np.vstack([v,iv])*.001,MOUNTS[key]['rest'])
    ff=np.vstack([outer,inner[:,::-1]+n,np.array(rim)])
    ob=add_obj(col,r['name'],vv,ff,'junction_wall','Project Q49 / measured inter-organ junction')
    ob['v02_feature']='hollow engineering junction registered to adjacent native surfaces';ob['v02_new_feature']=True
    ob['receives_from_surface']=r['source_mesh'];ob['connects_to_surface']=r['target_mesh'];ob['target_component']=r['b']
