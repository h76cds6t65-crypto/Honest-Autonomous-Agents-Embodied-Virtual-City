"""Link and reopen the registered organ systems, replay the component inventory or the v04 interface tests."""
from pathlib import Path
import sys,os
import numpy as np,bpy
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'src'))
from unit import reg,asset,file,IDS,write,digest,evaluated,faces,flags
from assembly import mounts,driver
from common import SPEC,PORTS,load
from benches import run_test
from retest_saved import compare
from geometry_checks import self_test
def assemble():
    bpy.context.preferences.filepaths.save_version=0
    for orig in sorted((V.parent/'v04/systems').glob('*.blend')):
        p=V/'systems'/orig.name.replace('_v04','_v05');bpy.ops.wm.open_mainfile(filepath=str(orig),load_ui=False);bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=True)
        sc=bpy.context.scene;ms=mounts(sc)
        for k,m in ms.items():
            if k in IDS:m.instance_collection.library.filepath='//'+os.path.relpath(file(k),p.parent);m['source_model']=file(k).name
        if p.name.startswith('GPT'):driver(ms['H08']).expression=driver(ms['H06']).expression
        for t in bpy.data.texts:
            if t.name in ('開啟與檢視','Q49 器官讀我'):
                t.clear();t.write('Q 型龍娘 v49 器官 v05。整套 104 件。分層顯示、來源、圖錄與測試請見 v05/README.md。')
        sc['organ_assembly']='v05';sc['geometry_revision']='Q49 organs v05';bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=False)
def verify():
    rows={}
    for p in sorted((V/'systems').glob('*.blend')):
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);sc=bpy.context.scene;ms=mounts(sc)
        prefix=p.stem.split('_')[2] if p.stem.startswith('Q_System_') else '';assert set(ms)=={k for k in reg() if k.startswith(prefix)}
        for k,m in ms.items():
            lib=m.instance_collection.library;assert Path(bpy.path.abspath(lib.filepath,library=lib.parent)).resolve()==asset(k).resolve() and any(o.type=='MESH' for o in m.instance_collection.all_objects)
            if k in IDS:assert any(o.get('v05_tissue') for o in m.instance_collection.all_objects)
        for l in bpy.data.libraries:assert l.filepath.startswith('//') and not l.is_missing and Path(bpy.path.abspath(l.filepath,library=l.parent)).is_file()
        rows[p.name]=dict(components=len(ms),ids=sorted(ms),sha256=digest(p))
    assert len(rows)==12;write(V/'qa/systems.json',rows)
def inventory():
    self_test();baseline=load(V.parent/'v04/qa/inventory.json');raw=load(V.parent/'v01/src/component_geometry.json');ref=load(V.parent/'v01/qa/unit_trials.json');rows={}
    for k,r in sorted(reg().items()):
        p=asset(k);bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);sc=bpy.context.scene;sc.frame_set(1);assert sc['component_id']==k and not bpy.data.libraries;sha=digest(p)
        if k not in IDS:assert sha==baseline[k]['sha256']
        checks={}
        for o in sc.objects:
            if o.type!='MESH':continue
            v=evaluated(o);f=faces(o.data);assert len(f) and np.isfinite(v).all();c,_=flags(v,f);assert not any(t for n,t in c.items() if n!='boundary') and (not o.get('v05_tissue') or c['boundary']==0),(k,o.name,c)
            checks[o.name]=dict(triangles=len(f),**c)
        if k in SPEC:
            for i,phase in enumerate(['single','retest']):compare(run_test(k,raw[k],PORTS[k],i)['metrics'],ref[k][phase]['metrics'],k+' '+phase)
        rows[k]=dict(name=r['name'],model=p.relative_to(V.parent).as_posix(),sha256=sha,meshes=checks,original_benches=2 if k in SPEC else 0)
    assert len(rows)==104;write(V/'qa/inventory.json',rows)
def oldfits():
    sys.path.append(str(V.parent/'v03/src'));import body_retest,pose_checks
    body_retest.ROOT=V;body_retest.run();pose_checks.ROOT=V;pose_checks.asset=asset;pose_checks.run()
if __name__=='__main__':
    m=sys.argv[-1]
    if m=='assemble':assemble();verify()
    else:dict(verify=verify,inventory=inventory,oldfits=oldfits)[m]()
