"""Mesh creation helpers. Modelled control geometry is in source component space."""
from pathlib import Path
import math
import numpy as np
import bpy
from common import faces,meshpoints,shape_points

def triangulate_strip(rings, cap=False):
    nr,ns,_=rings.shape;v=rings.reshape(-1,3);f=[]
    for i in range(nr-1):
        for j in range(ns):
            a=i*ns+j;b=i*ns+(j+1)%ns;c=a+ns;d=b+ns
            f.extend([(a,b,d),(a,d,c)])
    if cap:
        v=np.vstack([v,rings[0].mean(0),rings[-1].mean(0)])
        for j in range(ns):
            a=j;b=(j+1)%ns;c=(nr-1)*ns+a;d=(nr-1)*ns+b
            f.extend([(len(v)-2,b,a),(len(v)-1,c,d)])
    return v,np.array(f,dtype=np.int32)
def tube(points,radii,sides=24,cap=True):
    points=np.asarray(points,float);t=np.gradient(points,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]
    rad=np.broadcast_to(radii,(len(t),));a=np.arange(sides)*2*np.pi/sides
    u=np.eye(3)[np.argmin(np.abs(t[0]))];rings=[]
    for o,z,r in zip(points,t,rad):
        u=u-(u@z)*z
        if np.linalg.norm(u)<1e-8:u=np.cross(z,np.eye(3)[np.argmin(abs(z))])
        u=u/np.linalg.norm(u);w=np.cross(z,u)
        rings.append(o+r*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*w))
    return triangulate_strip(np.array(rings),cap)
def ellipse(c, radii, sides=32, layers=16):
    rows=[]
    c=np.asarray(c);r=np.asarray(radii)
    for phi in np.linspace(-np.pi/2,np.pi/2,layers+1)[1:-1]:
        a=np.arange(sides)*2*np.pi/sides
        rows.append(np.stack((np.cos(phi)*np.cos(a),np.cos(phi)*np.sin(a),np.full(sides,np.sin(phi))),axis=1)*r+c)
    v,f=triangulate_strip(np.asarray(rows),True);v[-2]=c+[0,0,-r[2]];v[-1]=c+[0,0,r[2]]
    return v,f
def torus(c,radius,minor,sides=48,section=12,axes=(1.,1.,1.)):
    c=np.asarray(c);pts=[]
    for a in np.arange(sides)*2*np.pi/sides:
        for b in np.arange(section)*2*np.pi/section:
            pts.append(c+np.array([(radius+minor*np.cos(b))*np.cos(a),(radius+minor*np.cos(b))*np.sin(a),minor*np.sin(b)])*axes)
    f=[]
    for i in range(sides):
        for j in range(section):
            a=i*section+j;b=((i+1)%sides)*section+j;c1=i*section+(j+1)%section;d=((i+1)%sides)*section+(j+1)%section
            f.extend([(a,b,d),(a,d,c1)])
    return np.array(pts),np.array(f)
def material(name,color):
    m=bpy.data.materials.get(name)
    if m is None:m=bpy.data.materials.new(name);m.diffuse_color=(*color,1.)
    return m
def set_mesh(obj,v,f):
    old=obj.data;new=bpy.data.meshes.new(old.name+'_v02')
    mat=list(old.materials);new.from_pydata(np.asarray(v).tolist(),[],np.asarray(f).tolist());new.update();obj.data=new
    for m in mat:new.materials.append(m)
    for p in new.polygons:p.use_smooth=True
    if old.users==0:bpy.data.meshes.remove(old)
def add_obj(collection,name,v,f,role,source,color=(.66,.32,.27)):
    me=bpy.data.meshes.new(name);me.from_pydata(np.asarray(v).tolist(),[],np.asarray(f).tolist());me.update()
    ob=bpy.data.objects.new(name,me);collection.objects.link(ob);ob['role']=role;ob['source']=source
    me.materials.append(material('Q49 '+role,color))
    for p in me.polygons:p.use_smooth=True
    return ob
def shape(ob,name,target,frames):
    if not ob.data.shape_keys:ob.shape_key_add(name='Rest')
    k=ob.shape_key_add(name=name);k.data.foreach_set('co',np.ascontiguousarray(target,dtype='f4').ravel())
    for fr,v in frames:k.value=v;k.keyframe_insert(data_path='value',frame=fr)
    return k
def replace_layers(ob,fn):
    layers=([k.data for k in ob.data.shape_keys.key_blocks] if ob.data.shape_keys else [])
    blocks=[ob.data.vertices,*layers];xs=[]
    for block in blocks:
        p=np.empty((len(block),3),'f4');block.foreach_get('co',p.ravel());xs.append(p.astype(float))
    for idx,(block,verts) in enumerate(zip(blocks,xs)):
        q=fn(verts,idx,xs[0])
        block.foreach_set('co',np.ascontiguousarray(q,dtype='f4').ravel())
    ob.data.update()
