"""Reversible in-memory edit of an independent derivative of Pressure_A04.blend.
Usage: python3.13 build_direction.py V14_DIR ALTERNATE_DIR
The new directory must contain a copy of base/ or a link to the same libraries.
"""
from pathlib import Path
import sys
import bpy

root,out=[Path(x).resolve() for x in sys.argv[1:]]
sys.path.insert(0,str(root/'a04'))
from build_fixture import FIXTURE, CONTROL, connect, operation
from checkpoint import sha

NAME='a04_before_trial'
BASE='f2ae9e35a5d8a1d75cad96aa784edb2fbde613f35f66139941caeb40bf77ab2c'

def attach(trial):
    # Store the current skeletal position immediately before the prescribed Y displacement.
    comp=trial.modifiers[1].node_group
    dst=next(n for n in comp.nodes if n.type=='SET_POSITION').inputs['Geometry']
    source=dst.links[0].from_socket
    keep=comp.nodes.new('GeometryNodeStoreNamedAttribute')
    keep.location=(1200,935)
    keep.label='Current position before local pressure'
    keep.data_type='FLOAT_VECTOR'
    keep.domain='POINT'
    keep.inputs['Name'].default_value=NAME
    coord=comp.nodes.new('GeometryNodeInputPosition')
    coord.location=(980,800)
    connect(comp,keep.inputs['Value'],coord.outputs['Position'])
    connect(comp,keep.inputs['Geometry'],source)
    connect(comp,dst,keep.outputs['Geometry'])

    wrapper=trial.modifiers[2].node_group
    tree=next(n.node_tree for n in wrapper.nodes if n.type=='GROUP')
    n=tree.nodes
    target=n['Switch'].inputs['True']
    assert target.links[0].from_node==n['Vector Math.003']
    mobile=target.links[0].from_socket
    pos=n['Position'].outputs['Position']
    width=n['Math.024'].inputs[1].default_value
    assert abs(width-.00175)<1e-9
    def node(kind,x,y):
        k=n.new(kind)
        k.location=x,y
        return k
    def vec(kind,a,b,x,y):
        return operation(tree,kind,a,b,x,y,True)
    baseline=node('GeometryNodeInputNamedAttribute',-2180,2030)
    baseline.data_type='FLOAT_VECTOR'
    baseline.inputs['Name'].default_value=NAME
    start=baseline.outputs['Attribute']
    nearest=node('GeometryNodeProximity',-1880,2090)
    nearest.target_element='FACES'
    connect(tree,nearest.inputs['Geometry'],n['Group Input'].outputs['Wall'])
    connect(tree,nearest.inputs['Sample Position'],start)
    # The same moving wall is used at both locations. Never consult a previous frame here.
    offset=vec('SUBTRACT',start,nearest.outputs['Position'],-1650,2090)
    anchor=vec('NORMALIZE',offset,(0.,0.,0.),-1430,2090)
    delta=vec('SUBTRACT',pos,start,-1870,1740)
    length=node('ShaderNodeVectorMath',-1640,1740)
    length.operation='LENGTH'
    connect(tree,length.inputs[0],delta)
    curve=node('ShaderNodeMapRange',-1430,1740)
    curve.data_type='FLOAT'
    curve.interpolation_type='SMOOTHSTEP'
    curve.clamp=True
    connect(tree,curve.inputs['Value'],length.outputs['Value'])
    curve.inputs['From Min'].default_value=0.
    curve.inputs['From Max'].default_value=width
    curve.inputs['To Min'].default_value=1.
    curve.inputs['To Max'].default_value=0.
    curve.label='Use existing clearance as the transition width'
    dot=node('ShaderNodeVectorMath',-1190,2230)
    dot.operation='DOT_PRODUCT'
    connect(tree,dot.inputs[0],anchor)
    connect(tree,dot.inputs[1],mobile)
    agreed=operation(tree,'GREATER_THAN',dot.outputs['Value'],0.,-970,2230)
    enabled=operation(tree,'MULTIPLY',agreed,baseline.outputs['Exists'],-760,2220)
    # Exact rest must bypass the second normalization; even one ULP is a failed rest check.
    shifted=operation(tree,'GREATER_THAN',length.outputs['Value'],0.,-950,2480)
    active=operation(tree,'MULTIPLY',enabled,shifted,-715,2460)
    amount=operation(tree,'MULTIPLY',active,curve.outputs['Result'],-535,2220)
    change=vec('SUBTRACT',anchor,mobile,-1170,1960)
    scaled=vec('SCALE',change,amount,-930,1960)
    blend=vec('ADD',mobile,scaled,-685,1950)
    unit=vec('NORMALIZE',blend,(0.,0.,0.),-450,1940)
    # Keep the old unit vector bit-for-bit outside the transition, also on the reference branch.
    gate=node('GeometryNodeSwitch',-190,2050)
    gate.input_type='VECTOR'
    gate.label='Blend exterior direction only under small displacement'
    connect(tree,gate.inputs['Switch'],operation(tree,'GREATER_THAN',amount,0.,-300,2270))
    connect(tree,gate.inputs['False'],mobile)
    connect(tree,gate.inputs['True'],unit)
    connect(tree,target,gate.outputs['Output'])

def build():
    src=root/FIXTURE
    dest=out/FIXTURE
    assert root!=out and not dest.exists() and sha(src)==BASE
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    trial=next(o for o in sc.objects if o.get('component_id')=='A04')
    control=sc.objects[CONTROL]
    assert control.modifiers[1].node_group==trial.modifiers[2].node_group
    assert NAME not in trial.data.attributes
    attach(trial)
    sc['A04 direction experiment']='Isolated trial. Blend only the direction of the first exterior correction. Original guard unchanged.'
    for lib in bpy.data.libraries:
        assert lib.filepath.startswith('//base/')
        assert sha(root/lib.filepath[2:])==sha(out/lib.filepath[2:])
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),relative_remap=False,compress=True)
    print('saved',sha(dest))

if __name__=='__main__':
    build()
