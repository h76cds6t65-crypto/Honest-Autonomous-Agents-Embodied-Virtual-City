"""Reconstruct one working bowel lumen per organ from the union of its named native segments."""
from pathlib import Path
import json,sys
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter,label
from volumes import mask,isosurface
def make(cache,key):
    index=json.loads((cache/'index.json').read_text());vdata=np.load(cache/'rest_1.npz');faces=np.load(cache/'faces.npz')
    text={'E02':'jejunum_','E03':'ileum_','E06':''}[key]
    members=[n for n,r in index.items() if r['component']==key and r['representative'] and text in n and r['role']=='anatomy']
    points=np.vstack([vdata[m] for m in members]);h=.24;origin=points.min(0)-1.2;shape=np.ceil((points.max(0)+1.2-origin)/h).astype(int)[::-1]
    occupied=np.zeros(shape,bool)
    for n in members:occupied|=mask(vdata[n],faces[n],origin,shape,h)
    field=gaussian_filter(distance_transform_edt(occupied).astype('f4')*h,.90)-.42
    units,n=label(field>0);counts=np.bincount(units.ravel())[1:];winner=int(np.argmax(counts)+1)
    field[(units!=0)&(units!=winner)]=-.15
    v,f=isosurface(field,origin,h,.0,.76)
    dest=cache/(key+'_cavity.npz');np.savez_compressed(dest,v=v,f=f)
    return dict(segments=members,grid_mm=h,nominal_erosion_mm=.42,discarded_disconnected_voxels=int(counts.sum()-max(counts)),triangle_count=len(f))
if __name__=='__main__':
    cache=Path(sys.argv[1]);key=sys.argv[2];rec=make(cache,key);(cache/(key+'_cavity.json')).write_text(json.dumps(rec,indent=1));print(key,rec['triangle_count'],rec['discarded_disconnected_voxels'])
