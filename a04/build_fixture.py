"""A separate replay scene. No edits to the C01 motion in the character.
Run with Blender 5.2.3, passing the live model and a new fixture path after --.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import bpy, load, WALL, KPROBE
from build_live import connect, operation, LIVE
from mathutils import Vector

PROBE = 'Trial | A04 posterior probe'
CONTROL = 'Trial | A04 contact only'
FIELD = 'M13 | Anatomical field'
FIXTURE = 'Pressure_A04.blend'
S = 1.8/(1.85050810-.01101906)
SIGMA = .022
FRONT = .058
PIVOT = -.010
MARGIN = .006
TAU = .160


def compression(o, probe):
    """Prescribed displacement along -Y, reduced away from the probe axis.
    Only active on the test object. World constants are in metres.
    """
    mod = o.modifiers.new('Trial | smooth posterior compression', 'NODES')
    o.modifiers.move(len(o.modifiers)-1,1)
    g = bpy.data.node_groups.new('Trial | A04 posterior compression', 'GeometryNodeTree')
    mod.node_group = g
    for direction in ('INPUT','OUTPUT'):
        g.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')

    def node(t,x,y,label=''):
        n=g.nodes.new(t)
        n.location=x,y
        n.label=label
        return n

    def scalar(op,a,b,x,y):
        return operation(g,op,a,b,x,y)

    def split(a,x,y):
        n=node('ShaderNodeSeparateXYZ',x,y)
        connect(g,n.inputs[0],a)
        return n.outputs

    src=node('NodeGroupInput',-1100,620)
    dst=node('NodeGroupOutput',2220,620)
    info=node('GeometryNodeObjectInfo',-1460,100,'Independent pressure fixture')
    info.transform_space='RELATIVE'
    info.inputs['Object'].default_value=probe
    box=node('GeometryNodeBoundBox',-1250,-160)
    connect(g,box.inputs['Geometry'],info.outputs['Geometry'])
    tip=split(box.outputs['Min'],-1040,-160)['Y']
    reach=scalar('SUBTRACT',(FRONT+MARGIN)/S,tip,-825,-180)
    fraction=scalar('DIVIDE',reach,(FRONT-PIVOT)/S,-610,-180)
    capped=scalar('MINIMUM',.5,fraction,-400,-180)
    active=scalar('MAXIMUM',0.,capped,-190,-180)
    # Hold the larger of requested compression and the old decayed state.
    start=node('GeometryNodeSimulationInput',30,-390)
    end=node('GeometryNodeSimulationOutput',1080,-390)
    start.pair_with_output(end)
    end.state_items.new('FLOAT','Compression')
    dt=scalar('DIVIDE',start.outputs['Delta Time'],-TAU,240,-420)
    exp=node('ShaderNodeMath',445,-435)
    exp.operation='EXPONENT'
    connect(g,exp.inputs[0],dt)
    tail=scalar('MULTIPLY',exp.outputs[0],start.outputs['Compression'],650,-410)
    held=scalar('MAXIMUM',active,tail,865,-405)
    connect(g,end.inputs['Compression'],held)
    pressure=scalar('MAXIMUM',active,end.outputs['Compression'],1300,-250)
    pos=node('GeometryNodeInputPosition',-1460,375).outputs[0]
    diff=operation(g,'SUBTRACT',pos,info.outputs['Location'],-1110,330,True)
    xyz=split(diff,-880,330)
    sx=scalar('MULTIPLY',xyz['X'],xyz['X'],-655,395)
    sz=scalar('MULTIPLY',xyz['Z'],xyz['Z'],-655,170)
    r2=scalar('ADD',sx,sz,-420,340)
    exponent=scalar('DIVIDE',r2,-2*(SIGMA/S)**2,-200,340)
    weight=node('ShaderNodeMath',20,340,'Gaussian support in XZ')
    weight.operation='EXPONENT'
    connect(g,weight.inputs[0],exponent)
    y=split(pos,230,100)['Y']
    lever=scalar('SUBTRACT',PIVOT/S,y,445,90)
    signed=scalar('MINIMUM',lever,0.,675,90)
    amount=scalar('MULTIPLY',signed,weight.outputs[0],925,220)
    shift=scalar('MULTIPLY',amount,pressure,1505,180)
    off=node('ShaderNodeCombineXYZ',1705,180)
    connect(g,off.inputs['Y'],shift)
    move=node('GeometryNodeSetPosition',1930,500)
    connect(g,move.inputs['Geometry'],src.outputs['Geometry'])
    connect(g,move.inputs['Offset'],off.outputs[0])
    connect(g,dst.inputs['Geometry'],move.outputs['Geometry'])


def build(model,path):
    assert model.name==LIVE and path.name==FIXTURE and model.resolve()!=path.resolve()
    sc,org=load(model,['A04'],[KPROBE])
    sc.frame_start,sc.frame_end=97,147
    sc.render.fps=24
    sc.render.fps_base=1.
    obj=org['A04']
    control=obj.copy()
    control.name=CONTROL
    del control['component_id']
    sc.collection.objects.link(control)
    # Move only this isolated copy of the fixture. The original C01 test stays intact.
    probe=bpy.data.objects[KPROBE]
    probe.name=PROBE
    probe.delta_location=(-.045/S-.0726800263, .036/S-.14436332881+.043*2.6, 1.250/S-1.175769806)
    field=bpy.data.objects[FIELD].modifiers[0].node_group
    assert field.nodes['Object Info.010'].inputs['Object'].default_value == probe
    compression(obj,probe)
    sc['Scope']='A04 only. Frame 97 through 147 in order. No C01 in this fixture.'
    for fr,label in [(97,'Initial'),(108,'Hold'),(119,'Last hold'),(120,'Release'),(147,'Residual')]:
        sc.timeline_markers.new(label,frame=fr)
    for o in sc.objects:
        o.hide_viewport=False
        o.hide_set(o not in (obj,probe))
        o.hide_render=o!=obj
    probe.display_type='WIRE'
    bpy.data.objects[WALL].display_type='WIRE'
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    sc.frame_set(97)
    s=obj.matrix_world.to_scale().x
    assert abs(s-S)<1e-6 and abs(s-probe.parent.matrix_world.to_scale().x)<1e-6
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.region_3d.view_perspective='ORTHO'
                view.region_3d.view_rotation=Vector((-.95,-.35,-.18)).to_track_quat('-Z','Y')
                view.region_3d.view_location=(0.,.0,1.265)
                view.region_3d.view_distance=.36
                view.shading.color_type='MATERIAL'
                view.overlay.show_overlays=False
    bpy.data.orphans_purge(do_recursive=True)
    for lib in bpy.data.libraries:
        print('dependency',lib.filepath,lib.users)
        if Path(lib.filepath).name == model.name:
            lib.filepath='//'+model.name
            assert (path.parent/model.name).is_file()
            continue
        lib.filepath='//base/'+Path(lib.filepath).name
        assert (path.parent/lib.filepath[2:]).is_file()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()),compress=True,relative_remap=False)
    print('fixture',path.stat().st_size,'bytes',[(x.name,x.filepath) for x in bpy.data.libraries])

if __name__=='__main__':
    build(*map(Path,sys.argv[sys.argv.index('--')+1:]))
