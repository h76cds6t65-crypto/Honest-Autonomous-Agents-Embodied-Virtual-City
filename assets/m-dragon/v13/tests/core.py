from pathlib import Path
import bpy, numpy as np, json,sys
from mathutils import Vector,Quaternion,Matrix
from mathutils.bvhtree import BVHTree
W=Path.cwd()/'work/M';OUT=Path.cwd()/'outputs/dragon-m13';S=1.8/(1.85050810-.01101906)
def xyz(m):
 a=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',a);return a.reshape(-1,3)
def geo(o,dg=None):
 oe=o.evaluated_get(dg or bpy.context.evaluated_depsgraph_get());m=oe.to_mesh();v=xyz(m);w=np.array(oe.matrix_world);v=np.asarray(v@w[:3,:3].T+w[:3,3],'f');m.calc_loop_triangles();f=np.empty(3*len(m.loop_triangles),'i');m.loop_triangles.foreach_get('vertices',f);mi=np.empty(len(f)//3,'i');m.loop_triangles.foreach_get('material_index',mi);oe.to_mesh_clear();return v,f.reshape(-1,3),mi
def mesh(name,v,f):
 m=bpy.data.meshes.new(name);v=np.array(v,dtype='f');f=np.asarray(f,'i');m.vertices.add(len(v));m.vertices.foreach_set('co',v.ravel());m.loops.add(f.size);m.loops.foreach_set('vertex_index',f.ravel());m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'));m.polygons.foreach_set('use_smooth',np.ones(len(f),bool));m.update(calc_edges=True);return m
def ob(name,data,col):
 o=bpy.data.objects.new(name,data);col.objects.link(o);return o
def collection(name,root=None):
 c=bpy.data.collections.new(name);(root or bpy.context.scene.collection).children.link(c);return c
def bvh(v,f):return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
def front(g,x):return g[x] if isinstance(x,str) else g[x]
def save(path):
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
def arg():return sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def start(p):pass
