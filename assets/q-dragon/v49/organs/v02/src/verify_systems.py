"""Read back every library in each native assembly, then measure the original skin and revised live contacts."""
from pathlib import Path
import sys
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import PACKAGE,BASE,SPEC,ORDER,MOUNTS,model,digest,write,evaluated,faces,join_parts
from assemblies import asset
from rig_poses import POSES,OUTER,skin_data,set_pose
from fit_check import Mesh,enclosed_samples,selected

def paths(sc):
    mounts={o['organ_id']:o for o in sc.objects if 'organ_id' in o}
    for k,ob in mounts.items():
        lib=ob.instance_collection.library
        assert lib.filepath.startswith('//') and not lib.is_missing and Path(bpy.path.abspath(lib.filepath)).resolve()==asset(k).resolve(),(k,lib.filepath)
        assert ob['source_model']==asset(k).name and any(x.type=='MESH' for x in ob.instance_collection.all_objects)
    return mounts
def routes(sc,mounts):
    dist=[]
    for o in sc.objects:
        if o.type!='CURVE' or 'channel' not in o:continue
        _,a,b=o.name.split('_');pts=o.data.splines[0].bezier_points
        for k,bp in [(a,pts[0]),(b,pts[-1])]:
            pin=next(x for x in mounts[k].instance_collection.all_objects if x.get('shared_connection')==o.name)
            dist.append(((mounts[k].matrix_world@pin.location)-(o.matrix_world@bp.co)).length*1000)
    assert max(dist,default=0)<.002, max(dist,default=0)
    return len(dist)//2,max(dist,default=0)
def live(sc,mounts):
    rig=sc.objects['RIG Dragon Q']
    # Only the saved exterior collections are hidden during the contact benchmark.
    # Keep the rig, mounted instances, library animation and scene clock in the dependency graph.
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.name not in ('80_RIG','Q49 · 96 independent organ components'):lc.exclude=True
    needed=['A01','A02','A03','A09','A10','C05','E03','D10','E09']
    obs={};fs={}
    for k in needed:
        for layer in (['Visceral_surface','Parietal_surface'] if k in ('A09','A10') else ['']):
            pair=(k,layer)
            obs[pair]=[x for x in mounts[k].instance_collection.all_objects if x.type=='MESH' and selected(k,x,layer)]
            if k in ('A02','A03'):assert len(obs[pair])==10
            assert obs[pair],pair
            fs[pair]=[faces(x.data) for x in obs[pair]]
    out={};amp={};rest=None
    for pose,cfg in POSES.items():
        sc.frame_set(1);set_pose(rig,cfg);rows=[]
        errs=[np.max(np.abs(np.array(mounts[k].matrix_world)-MOUNTS[k][pose])) for k in needed]
        assert max(errs)<5e-6,(pose,max(errs))
        for fr in np.arange(1,25.1,.5):
            sc.frame_set(int(fr),subframe=float(fr%1));meshes={}
            for pair,objects in obs.items():
                k,_=pair
                v,f=join_parts([(evaluated(o),t) for o,t in zip(objects,fs[pair])])
                meshes[pair]=Mesh(v,f,np.array(mounts[k].matrix_world))
            row={'frame':float(fr)}
            for lung,pleura in [('A02','A09'),('A03','A10')]:
                air=meshes[lung,''];heart=meshes['A01','']
                inn=meshes[pleura,'Visceral_surface'];outer=meshes[pleura,'Parietal_surface']
                u,du=enclosed_samples(inn,air.v[::max(1,len(air.v)//650)])
                v,dv=enclosed_samples(outer,inn.v[::max(1,len(inn.v)//650)])
                row[pleura]={'proper_crossings':[air.count(inn),air.count(outer),inn.count(outer),heart.count(air),heart.count(inn),heart.count(outer)],
                        'outside_samples':[u,v],'sampled_clearances_mm':[du,dv]}
            row['bladder_ileum']=meshes['C05',''].count(meshes['E03',''])
            row['stomach_liver']=meshes['D10',''].count(meshes['E09',''])
            rows.append(row)
            if fr==1:rest={k:meshes[k].v.copy() for k in [('A09','Visceral_surface'),('A10','Visceral_surface'),('D10',''),('C05','')]}
            if fr==13:amp[pose]={k[0]:float(np.linalg.norm(meshes[k].v-v,axis=1).max()*1000) for k,v in rest.items()}
        out[pose]=rows;print('LIVE',pose,max(errs),amp[pose],flush=True)
    dest=PACKAGE/'qa'/'live_contacts.json';write(dest,{'poses':out,'peak_displacements_mm':amp,'pleural_order':['lung_inner','lung_outer','inner_outer','heart_lung','heart_inner','heart_outer']})
    assert all(min(m.values())>.1 for m in amp.values()),amp
    assert all(not any([r['bladder_ileum'],r['stomach_liver'],*r['A09']['proper_crossings'],*r['A10']['proper_crossings'],*r['A09']['outside_samples'],*r['A10']['outside_samples']]) for logs in out.values() for r in logs)
def run(original):
    folder=PACKAGE/'systems';audit={};full=next(folder.glob('GPT*.blend'));files=sorted(folder.glob('*.blend'),key=lambda f:f==full);assert len(files)==12
    for path in files:
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
        sc=bpy.context.scene;m=paths(sc);prefix=path.stem.split('_')[2] if path.stem.startswith('Q_System_') else ''
        assert set(m)=={k for k in SPEC if k.startswith(prefix)}
        n,err=routes(sc,m);audit[path.name]=dict(components=len(m),routes=n,endpoint_max_mm=err,sha256=digest(path),
            fps=sc.render.fps/sc.render.fps_base,frame_range=[sc.frame_start,sc.frame_end])
        for lib in bpy.data.libraries:assert not lib.is_missing and Path(bpy.path.abspath(lib.filepath,library=lib.parent)).is_file(),(path,lib.filepath)
    m=paths(sc);assert len(sc.objects)==776 and sc.objects['RIG Dragon Q'].library is None
    comparison={};records={};anchor={}
    for ob in m.values():ob.hide_viewport=False
    for pose,geom in skin_data(sc):
        records[pose]=geom
        if pose in POSES:
            anchor[pose]=max(float(np.linalg.norm(np.array(ob.matrix_world)[:3,3]-np.array(MOUNTS[k][pose])[:3,3])*1000) for k,ob in m.items())
    assert max(anchor.values())<.002,anchor
    bpy.ops.wm.open_mainfile(filepath=str(original),load_ui=False)
    for pose,base in skin_data(bpy.context.scene):
        values={}
        for k in OUTER:
            assert np.array_equal(base['f'+k],records[pose]['f'+k])
            values[k]=float(np.linalg.norm(base['v'+k]-records[pose]['v'+k],axis=1).max()*1000)
        comparison[pose]=values
    write(PACKAGE/'qa'/'assemblies.json',dict(systems=audit,original_comparison=original.name,source_sha256=digest(original),body_head_eyes_max_mm=comparison,anchor_max_mm=anchor))
    assert all(max(vals.values())<.001 for vals in comparison.values()),comparison
    bpy.ops.wm.open_mainfile(filepath=str(full),load_ui=False);sc=bpy.context.scene;live(sc,paths(sc))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    run(Path(args[0]).resolve() if args else next((BASE/'systems').glob('GPT*.blend')))
