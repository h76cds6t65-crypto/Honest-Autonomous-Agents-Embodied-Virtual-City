from pathlib import Path
import sys,json
import bpy
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'src'),str(root.parent/'v02/src'),str(root.parent/'v01/src')]
from common import SPEC,PORTS,meshpoints,faces,evaluated,load,write,digest
from mesh_repair import repair,flags,broken
from benches import run_test
from retest_saved import compare
ORDER='A01 A02 A03 A04 A06 A07 B07 F01 G01 G07 G08 H06 H08 H09'.split()
previous=load(root.parent/'v03/qa/inventory_repeat.json')
def old(k):return root.parent/previous[k]['model']
def model(k):return root/'models'/SPEC[k]['file'].replace('_v01','_v04')
def unit(k,full=False):
    bpy.ops.wm.open_mainfile(filepath=str(model(k)),load_ui=False)
    sc=bpy.context.scene; assert sc['component_id']==k and not bpy.data.libraries
    sc.frame_set(1);ports={o['shared_connection'] for o in sc.objects if o.get('shared_connection')}
    assert ports=={p['edge'] for p in PORTS[k]}
    checks={};live=[]
    for ob in sc.objects:
        if ob.type!='MESH':continue
        counts,_=flags(evaluated(ob),faces(ob.data));assert not broken(counts),(k,ob.name,counts)
        if ob.data.shape_keys and ob.data.shape_keys.animation_data:live.append(ob)
        checks[ob.name]=counts
    frames={}
    if full and live:
        for frame in range(1,26):
            sc.frame_set(frame);fails={}
            for ob in live:
                counts,_=flags(evaluated(ob),faces(ob.data))
                if broken(counts):fails[ob.name]=counts
            frames[str(frame)]=fails
    geometry=load(root.parent/'v01/src/component_geometry.json')
    baselines=load(root.parent/'v01/qa/unit_trials.json')
    for i,phase in enumerate(['single','retest']):
        actual=run_test(k,geometry[k],PORTS[k],i)['metrics']
        compare(actual,baselines[k][phase]['metrics'],k+' '+phase)
    return dict(sha256=digest(model(k)),rest=checks,animated_objects=len(live),animated_failures=frames,ports=len(ports),native_benchmarks=2)
def build(k):
    bpy.ops.wm.open_mainfile(filepath=str(old(k)),load_ui=False)
    sc=bpy.context.scene;sc.frame_set(1);bpy.context.preferences.filepaths.save_version=0
    edits={}
    for ob in list(sc.objects):
        if ob.type!='MESH':continue
        orig,_=flags(evaluated(ob),faces(ob.data))
        if broken(orig):
            print('REPAIR',k,ob.name,flush=True);edits[ob.name]=repair(ob);print('RESULT',k,ob.name,edits[ob.name]['result_metrics'],flush=True)
    sc['geometry_revision']='v04';assert edits
    bpy.ops.wm.save_as_mainfile(filepath=str(model(k)),compress=True)
    write(root/'qa'/('repair_'+k+'.json'),dict(source_sha256=digest(old(k)),objects=edits,first_reopen=unit(k)))
    print('UNIT PASS',k,flush=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    for k in args[1:] or ORDER:
        if args[0]=='build':build(k)
        if args[0]=='repeat':
            write(root/'qa'/('repeat_'+k+'.json'),unit(k,True));print('REPEAT',k,flush=True)
