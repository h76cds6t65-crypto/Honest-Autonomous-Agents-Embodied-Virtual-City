"""Body and mount comparison for the three poses of the original v49 audit."""
import math,bpy,numpy as np
def set_pose(rig, config):
    for bone in rig.pose.bones:
        bone.matrix_basis.identity()
        for c in bone.constraints:
            if c.type in ('IK','COPY_ROTATION') and bone.name.startswith(('shin','foot')):
                c.mute=bool(config.get('_mute_ik'))
    for name,ang in config.items():
        if name=='_mute_ik':continue
        bone=rig.pose.bones[name];bone.rotation_mode='XYZ';bone.rotation_euler=[math.radians(x) for x in ang]
    bpy.context.view_layer.update()

POSES={'rest':{},'sit':{'_mute_ik':1,'thigh.L':[-90,0,-8],'thigh.R':[-90,0,8],'shin.L':[90,0,0],'shin.R':[90,0,0],
       'upper_arm.L':[0,0,-35],'upper_arm.R':[0,0,35],'forearm.L':[0,0,-30],'forearm.R':[0,0,30]},
       'knee_bend_120':{'_mute_ik':1,'shin.L':[120,0,0],'shin.R':[120,0,0]}}
OUTER={'body':'Body continuous torso cage','head':'Head v20 base (animeGirlBase)','eyeL':'Eyeball v23.L','eyeR':'Eyeball v23.R'}

def skin_data(scene):
    rig=scene.objects['RIG Dragon Q']
    for n in OUTER.values():
        for m in scene.objects[n].modifiers:
            if 'outline' in m.name.lower():m.show_viewport=False
    for pose in ['as_saved',*POSES]:
        if pose!='as_saved':set_pose(rig,POSES[pose])
        bpy.context.view_layer.update();geom={}
        for key,n in OUTER.items():
            ob=scene.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get());me=ob.to_mesh()
            v=np.empty((len(me.vertices),3),'f4');me.vertices.foreach_get('co',v.ravel());m=np.array(ob.matrix_world);v=(v@m[:3,:3].T+m[:3,3]).astype('f4')
            me.calc_loop_triangles();f=np.empty((len(me.loop_triangles),3),'i4');me.loop_triangles.foreach_get('vertices',f.ravel());ob.to_mesh_clear()
            geom['v'+key]=v;geom['f'+key]=f
        yield pose,geom
