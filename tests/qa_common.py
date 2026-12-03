from core import *
from geometry_checks import proper_hits
import ctypes
def lean(sc,keep=None):
 source={'Body','Eye.L','Eye.R','Ear.L','Ear.R','Horn.L','Horn.R','Tail','Wing_Bones.L','Wing_Bones.R','Wing_Membrane.L','Wing_Membrane.R','M13_Rig','M13 | Anatomical field','M13 | Inner skin','M13 | Outer envelope','M13 | Left kidney pressure probe'}
 for o in list(sc.objects):
  if o.name in source or (o.get('component_id') and (keep is None or o['component_id'] in keep)):continue
  bpy.data.objects.remove(o,do_unlink=True)
 bpy.data.orphans_purge(do_recursive=True)
def crosses(a,b):
 v,f=a[:2];w,g=b[:2];lo,hi=v.min(0),v.max(0);lo2,hi2=w.min(0),w.max(0)
 if np.any(lo>hi2) or np.any(lo2>hi):return 0
 def crop(v,f,lo,hi):
  t=v[f];f=f[np.all((t.min(1)<=hi)&(t.max(1)>=lo),axis=1)];ix,ii=np.unique(f,return_inverse=True);return v[ix].astype('d'),ii.reshape(-1,3)
 v,f=crop(v,f,lo2,hi2);w,g=crop(w,g,lo,hi)
 return len(proper_hits(v,f,bvh(v,f),w,g,bvh(w,g))) if len(f) and len(g) else 0
def ray(p,tree,direction):
 origin=Vector(p);d=Vector(direction).normalized();k=0
 for _ in range(80):
  h,n,i,dist=tree.ray_cast(origin,d)
  if h is None:break
  origin=h+d*.00000045;k+=1
 return k%2==1
def inside(p,tree):
 a=ray(p,tree,(.91373,.31749,.25491));b=ray(p,tree,(.7321,-.4618,.5173))
 return a if a==b else ray(p,tree,(-.351,.764,-.542))
P=ctypes.c_void_p
reps=ctypes.CDLL(str(W/'src/cc.so')).reps;reps.argtypes=[ctypes.c_int,ctypes.c_int,P,P];reps.restype=ctypes.c_int
def contain(v,f,w,g,t):
 h=proper_hits(v.astype('d'),f,bvh(v,f),w.astype('d'),g,t);p=np.empty(len(v),'i');n=reps(len(v),len(f),f.ctypes.data,p.ctypes.data);assert n>=0
 return dict(crossing_pairs=len(h),islands=n,outside_islands=sum(not inside(v[i],t) for i in p[:n]))
