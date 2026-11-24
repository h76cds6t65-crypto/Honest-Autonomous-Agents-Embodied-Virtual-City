"""Refit the distal duodenal wall and its cavity in the neutral native mount, in mm."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'v02/src'))
from common import MOUNTS,world,inverse,meshpoints,shape_points,smoothstep
AFFECTED=('duodenum_FJ2573','Inner_duodenum_FJ2573')
def deform(points_mm):
    center=np.array([10.36,-7.76,364.72])
    w=1-smoothstep((np.linalg.norm(points_mm-center,axis=1)-4.1)/10.)
    # The gastric sleeve enters superiorly. Keep the proximal mount and its mating wall fixed.
    w*=1-smoothstep((points_mm[:,2]-366.8)/3.6)
    gastric_anchor=np.array([6.10714,-8.38216,366.39091])
    w*=smoothstep((np.linalg.norm(points_mm-gastric_anchor,axis=1)-2.6)/2.0)
    return points_mm+w[:,None]*[1.,3.,-3.]
def fit_distal(col):
    for name in AFFECTED:
        ob=col.all_objects[name]
        frame=np.asarray(MOUNTS['E01']['rest']) @ np.asarray(ob.matrix_world)
        def mapped(v):
            return np.ascontiguousarray(inverse(deform(world(v,frame)*1000)*.001,frame),'f4').ravel()
        me=ob.data
        if me.shape_keys:
            for layer in me.shape_keys.key_blocks:
                layer.data.foreach_set('co',mapped(shape_points(layer)))
            me.vertices.foreach_set('co',np.array([p.co[:] for p in me.shape_keys.key_blocks[0].data],'f4').ravel())
        else:me.vertices.foreach_set('co',mapped(meshpoints(me)))
        me.update();ob['v03_distal_refit']=True
