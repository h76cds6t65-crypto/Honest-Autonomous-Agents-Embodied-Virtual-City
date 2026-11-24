"""Measure the junction inside the first jejunal segment and check an exclusive-side seed through the joint to the other side."""
import sys,json,argparse
from pathlib import Path
import numpy as np
from scipy.ndimage import label,distance_transform_edt
from volumes import mask
ROOT=Path(__file__).resolve().parents[1]
A='E01|Inner_duodenum_FJ2573'; B='E02|Continuous_lumen_E02'; FIRST='E02|proximal part of jejunum_FJ2606'
ANCHORS={'rest':[9.60,-6.22,362.36],'knee_bend_120':[9.60,-6.22,362.36],'sit':[10.48,5.7783,362.58]}
def test(v,f,pose,h):
    anchor=np.array(ANCHORS[pose]);half=5.4;n=2*int(np.ceil(half/h))+1;origin=anchor-h*((n-1)/2);shape=(n,)*3
    def solid(name):return mask(v[name],f[name],origin,shape,h)
    a=solid(A);outer=solid(FIRST);b=solid(B)&outer;joint=a&b
    ids,count=label(joint);counts=np.bincount(ids.ravel());counts[0]=0;main=ids==np.argmax(counts) if count else np.zeros(shape,bool)
    def depth(x):return distance_transform_edt(np.pad(x,1))[1:-1,1:-1,1:-1]*h
    radius=depth(main);peak=np.unravel_index(radius.argmax(),shape)
    # Only the two selected organs and the proximal source segment can participate.
    # Flood on an eroded union; choose independently interior seeds well inside each exclusive side.
    walk=depth(a|b)>=.45;lands,_=label(walk);tag=lands[peak]
    exclusive=[];xyz=[]
    for side in [a&~b,b&~a]:
        field=depth(side)*((lands==tag)&walk if tag else 0);p=np.unravel_index(field.argmax(),shape)
        exclusive.append(round(float(field[p]),4));xyz.append((origin+np.array(p)[::-1]*h).tolist())
    return dict(pitch_mm=h,center_mm=anchor.tolist(),proximal_shared_mm3=float(main.sum()*h**3),
                overlap_inscribed_mm=float(radius.max()),exclusive_seed_depth_mm=exclusive,
                exclusive_seeds_world_mm=xyz,joined_at_045mm_clearance=bool(tag and min(exclusive)>.45))
def run(cache,strict=False):
    out={};f=np.load(cache/'faces.npz')
    for pose in ANCHORS:
        for frame in (1,13):
            k=pose+'_'+str(frame)
            with np.load(cache/(k+'.npz')) as v:out[k]=[test(v,f,pose,h) for h in [.16,.10]]
            if strict:assert all(q['joined_at_045mm_clearance'] and q['overlap_inscribed_mm']>.8 and q['proximal_shared_mm3']>5 for q in out[k]),(k,out[k])
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('cache',type=Path);p.add_argument('out',type=Path);p.add_argument('--strict',action='store_true');opts=p.parse_args()
    results=run(opts.cache,opts.strict);opts.out.write_text(json.dumps(results,indent=1)+'\n')
    print([(k,round(v[-1]['proximal_shared_mm3'],2),round(v[-1]['overlap_inscribed_mm'],2),v[-1]['joined_at_045mm_clearance']) for k,v in results.items()])
