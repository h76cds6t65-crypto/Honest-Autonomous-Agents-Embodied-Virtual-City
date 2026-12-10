"""Measure millimetres along the actual white surface normals and across the rigged envelope."""
from pathlib import Path
import sys,json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
cache,out=map(Path,sys.argv[sys.argv.index('--')+1:])
def load(n):
    with np.load(cache/'surface/1'/(n+'.npz')) as a:return a['v'],a['f']
def stats(v):
    return dict(hits=len(v),p05_mm=float(np.percentile(v,5)),median_mm=float(np.median(v)),p95_mm=float(np.percentile(v,95))) if v else dict(hits=0)
def tree(v,f):return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
v,f=load('Body');w,g=load('Inner');o,h=load('Outer');wt=tree(w,g);ot=tree(o,h)
face=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
normals=np.zeros_like(v)
for i in range(3):np.add.at(normals,f[:,i],face)
normals/=np.maximum(np.linalg.norm(normals,axis=1),1e-30)[:,None]
x,y,z=(v/(1.8/(1.85050810-.01101906))).T;rng=np.random.default_rng(4923);regions={}
for name,mask in {'waist':(z>1.17)&(z<1.28)&(abs(x)<.16),'axilla':(abs(x)>.125)&(abs(x)<.21)&(z>1.35)&(z<1.48),'finger_region':(abs(x)>.406)&(z<1.16)}.items():
    ix=np.flatnonzero(mask);ix=rng.choice(ix,min(600,len(ix)),replace=False);ds=[]
    for i in ix:
        n=Vector(normals[i]);hit,_,_,l=wt.ray_cast(Vector(v[i])+n*.00015,-n,.01215)
        if hit is not None and l>=.00015:ds.append((l-.00015)*1000)
    regions[name]=dict(sampled=len(ix),**stats(ds))
ix=rng.choice(len(w),min(4000,len(w)),replace=False)
rep=dict(frame=1,height_m=float(np.ptp(v[:,2])),inner_vertices=len(w),inner_triangles=len(g),nominal_gap_mm=2.,normal_rays=regions,inner_to_outer_envelope=stats([1000*ot.find_nearest(w[i])[3] for i in ix]))
out.write_text(json.dumps(rep,indent=1)+'\n')
