"""v02 component register and dependency paths. Lengths in Blender are metres."""
from pathlib import Path
import json
import hashlib
import numpy as np

PACKAGE = Path(__file__).resolve().parents[1]
BASE = PACKAGE.parent / 'v01'
RIGHT_LUNG = PACKAGE.parent / 'candidates/v02-c01/Q_Lung_R_v02_Candidate01.blend'
ORDER = ['A09','A10','C01','C02','C03','C04','C05','C06','D10',
         'E01','E02','E03','E04','E05','E06','E07','E08','E09','E10','E11','E12','E13','B11']
def load(path):
    return json.loads(Path(path).read_text())
def write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=1,allow_nan=False)+'\n')
def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
SPEC = {r['id']:r for r in load(BASE/'src/specification.json')['items']}
MOUNTS = load(BASE/'src/placements.json')
PORTS = load(BASE/'src/interfaces.json')
ORIGINS = load(BASE/'src/origins.json')
def model(key):
    return PACKAGE/'models'/SPEC[key]['file'].replace('_v01','_v02')
def world(v, matrix):
    m=np.asanyarray(matrix)
    return v @ m[:3,:3].T + m[:3,3]
def inverse(v, matrix):
    m=np.asanyarray(matrix)
    return (v-m[:3,3]) @ np.linalg.inv(m[:3,:3]).T
def smoothstep(x):
    x=np.clip(x,0.,1.)
    return x*x*(3.-2.*x)
def port(key, peer):
    record=next(p for p in PORTS[key] if p['peer']==peer)
    return np.array(record['point_m'])-ORIGINS[key]
def meshpoints(me):
    v=np.empty((len(me.vertices),3),'f4');me.vertices.foreach_get('co',v.ravel());return v.astype(float)
def evaluated(ob):
    import bpy
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return world(meshpoints(ev.data),np.array(ev.matrix_world))
def faces(me):
    me.calc_loop_triangles();f=np.empty((len(me.loop_triangles),3),'i4');me.loop_triangles.foreach_get('vertices',f.ravel());return f
def shape_points(layer):
    v=np.empty((len(layer.data),3),'f4');layer.data.foreach_get('co',v.ravel());return v.astype(float)
def join_parts(parts):
    vv=[];ff=[];offset=0
    for v,f in parts:
        vv.append(v);ff.append(f+offset);offset+=len(v)
    return np.vstack(vv),np.vstack(ff)
def set_view(sc,key):
    from mathutils import Vector
    points=[evaluated(o) for o in sc.objects if o.type=='MESH']
    v=np.vstack(points);center=(v.max(0)+v.min(0))*.5;size=np.ptp(v,axis=0).max()
    import bpy
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            s=area.spaces.active;s.region_3d.view_distance=max(.012,size*1.55)
            s.region_3d.view_location=center;s.region_3d.view_rotation=Vector((-.28,1,-.11)).to_track_quat('-Z','Y')
            s.overlay.show_extras=False;s.overlay.show_floor=False;s.clip_start=.00002;s.shading.color_type='MATERIAL'
