"""In the Blender Text Editor choose C01, A01, E09 or MOTION, run, then play from frame 1."""
import bpy
from mathutils import Matrix
DEMO = 'C01'  # 左腎 C01　心臟 A01　肝臟 E09　蹲下轉身 MOTION
PARK=(0,-2,.4)
def neutral(scene):
    rig=scene.objects['RIG Dragon Q']
    for bone in rig.pose.bones:
        bone.matrix_basis=Matrix.Identity(4)
        for c in bone.constraints:
            if bone.name.startswith(('shin','foot')) and c.type in ('IK','COPY_ROTATION'):
                c.mute=True
    return rig

def play(scene,choice):
    probe=scene.objects['Q49 | Local pressure probe']
    rig=scene.objects['RIG Dragon Q']
    for actor in (rig,probe):
        if actor.animation_data:
            actor.animation_data.action=None
            for track in actor.animation_data.nla_tracks:track.mute=True
    # Keep sequential deformation state, without retaining a separate full mesh for every
    # frame of every component. Only the selected pressure specimen needs scrub history.
    for obj in scene.objects:
        if 'component_id' in obj:
            obj.use_simulation_cache=(obj['component_id']==choice)
    scene.frame_set(1)
    neutral(scene)
    probe.location=PARK
    if choice=='MOTION':
        actor,action,end=rig,bpy.data.actions['Q49 skeleton | Squat and turn'],13
    else:
        actor,action,end=probe,bpy.data.actions['Q49 pressure | '+choice],40
    animation=actor.animation_data_create()
    animation.action=action
    if action.slots:animation.action_slot=action.slots[0]
    scene.frame_start=1
    scene.frame_end=end
    scene.frame_set(1)
    bpy.context.view_layer.update()

if __name__=='__main__':
    play(bpy.context.scene,DEMO)
