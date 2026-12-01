"""Apply the final fitting corrections to the saved, fully articulated contact baseline."""
from pathlib import Path
import bpy, math, sys
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from demo import neutral
MODEL=ROOT/'systems/GPT_Dragon_Q_v49_SkinContainment_v06.blend'
SQUAT={'thigh.L':(-82,0,-10),'thigh.R':(-82,0,10),'shin.L':(113,0,0),'shin.R':(113,0,0),'spine.01':(15,0,0),'spine.02':(10,0,0)}
TWIST={'spine.01':(0,15,0),'spine.02':(0,20,0),'neck':(0,8,0)}
def fit_part(ob,key):
    g=ob.modifiers[0].node_group
    store=next(n for n in g.nodes if n.bl_idname=='GeometryNodeStoreNamedAttribute')
    transform=store.inputs['Geometry'].links[0].from_node
    assert transform.bl_idname=='GeometryNodeTransform'
    local=transform.inputs['Geometry'].links[0].from_socket
    def node(kind,label):
        n=g.nodes.new(kind);n.label=label;return n
    def put(s,val):
        if isinstance(val,bpy.types.NodeSocket):g.links.new(val,s)
        else:s.default_value=val
    def vector(op,a,b=None):
        n=node('ShaderNodeVectorMath',op);n.operation=op;put(n.inputs[0],a)
        if b is not None:put(n.inputs['Scale'] if op=='SCALE' else n.inputs[1],b)
        return n.outputs['Value' if op=='DISTANCE' else 'Vector']
    pos=node('GeometryNodeInputPosition','Source mount coordinates').outputs[0]
    if key=='H08':
        patch=[vector('DISTANCE',pos,(s*.0434,.0263,-.0167)) for s in (1,-1)]
        distance=node('ShaderNodeMath','Nearest posterolateral intercostal patch');distance.operation='MINIMUM'
        put(distance.inputs[0],patch[0]);put(distance.inputs[1],patch[1])
        weight=node('ShaderNodeMapRange','Smooth local fit');weight.interpolation_type='SMOOTHERSTEP'
        for label,val in [('Value',distance.outputs[0]),('From Min',.006),('From Max',.019),('To Min',1.),('To Max',0.)]:put(weight.inputs[label],val)
        offset=vector('SCALE',vector('MULTIPLY',pos,(-.065,-.065,0)),weight.outputs[0])
    else:
        bounds=node('GeometryNodeBoundBox','Native wing-root bounds');put(bounds.inputs[0],local)
        center=vector('SCALE',vector('ADD',bounds.outputs['Min'],bounds.outputs['Max']),.5)
        offset=vector('SCALE',vector('SUBTRACT',center,pos),.05)
    fit=node('GeometryNodeSetPosition','Local chest-wall fit' if key=='H08' else 'Seat in the wing socket')
    put(fit.inputs[0],local);put(fit.inputs['Offset'],offset);put(transform.inputs['Geometry'],fit.outputs[0])
    # Lay out the new nodes between source and mount for editing.
    upstream=local.node;old_x=upstream.location.x
    new=[n for n in g.nodes if n.location.length==0 and n not in (g.nodes.get('Group Output'),)]
    for i,n in enumerate(new):n.location=(old_x-1250+(i%4)*225,-350-(i//4)*215)
def save_motion(scene):
    rig=scene.objects['RIG Dragon Q']
    old=[(p,p.rotation_mode,p.matrix_basis.copy()) for p in rig.pose.bones]
    constraints=[(c,c.mute) for b in rig.pose.bones for c in b.constraints]
    anim=rig.animation_data_create();old_action=anim.action;old_slot=anim.action_slot
    anim.action=None;neutral(scene)
    for f,spec in [(1,{}),(5,SQUAT),(9,TWIST),(13,{})]:
        for key in sorted(set(SQUAT)|set(TWIST)):
            p=rig.pose.bones[key];p.rotation_mode='XYZ'
            p.rotation_euler=[math.radians(x) for x in spec.get(key,(0,0,0))]
            p.keyframe_insert(data_path='rotation_euler',frame=f,group=key)
    act=anim.action;act.name='Q49 skeleton | Squat and turn';act.use_fake_user=True
    anim.action=old_action
    if old_action and old_slot:anim.action_slot=old_slot
    for p,mode,basis in old:p.rotation_mode=mode;p.matrix_basis=basis
    for c,m in constraints:c.mute=m
def run():
    bpy.ops.wm.open_mainfile(filepath=str(MODEL),load_ui=False);bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    assert scene.get('q49_contact_fit_revision') is None,'Start from the recorded baseline commit.'
    for ob in scene.objects:
        k=ob.get('component_id')
        if k in ('H08','J01','J02'):fit_part(ob,k)
    save_motion(scene)
    scene['q49_contact_fit_revision']='v06.1'
    t=bpy.data.texts.new('Q49 | 播放內皮試驗.py');t.write((ROOT/'src/demo.py').read_text())
    bpy.ops.wm.save_as_mainfile(filepath=str(MODEL),compress=True,relative_remap=False)
    print('SAVED',MODEL,flush=True)
if __name__=='__main__':run()
