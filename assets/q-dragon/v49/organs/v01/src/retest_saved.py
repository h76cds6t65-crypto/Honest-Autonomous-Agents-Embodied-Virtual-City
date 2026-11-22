"""Verify delivered standalone Blender files and repeat their engineering tests.

blender -b --disable-autoexec --python-exit-code 1 -P src/retest_saved.py -- A01
blender -b --disable-autoexec --python-exit-code 1 -P src/retest_saved.py -- all
"""
from pathlib import Path
import sys, json, math, hashlib
import bpy
import numpy as np
PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE / 'src'))
from heart import run
from benches import run_test

def mesh_volume(v,f):
    v=v.astype('d');v-=v.mean(0);return abs(np.einsum('ij,ij->i',v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]])).sum()/6)

def verify(k,path,expected_ports):
    bpy.ops.wm.open_mainfile(filepath=str(path));sc=bpy.context.scene;assert sc['component_id']==k
    ms=[o for o in sc.objects if o.type=='MESH'];assert ms
    assert sum(o.type=='EMPTY' and 'shared_connection' in o for o in sc.objects)==len(expected_ports)
    assert not list(bpy.data.libraries)
    faces=0;maxerr=0;vox=[];totalverts=0
    for o in ms:
        me=o.data;v=np.empty((len(me.vertices),3),'f');me.vertices.foreach_get('co',v.ravel());f=np.empty((len(me.loops),),'i');me.loops.foreach_get('vertex_index',f);f=f.reshape(-1,3)
        assert np.isfinite(v).all() and len(f)>0 and f.min()>=0 and f.max()<len(v)
        assert np.all(np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)>0)
        faces+=len(f);totalverts+=len(v)
        if o['role']=='lumen':
            edge=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
            assert np.all(np.unique(edge,axis=0,return_counts=True)[1]==2)
            vox.append((o,mesh_volume(v,f)*1e6))
    if k=='A01':
        ref=run();fac=sc['bench_volume_factor'];assert len(vox)==4
        for frame in range(1,26):
            sc.frame_set(frame);phase=(frame-1)/24%1;s=min(ref['samples'],key=lambda sm:abs(sm['phase']-phase))
            for ob,volume0 in vox:
                target=s['V_mL'][ob.name[6:]]*fac
                maxerr=max(maxerr,abs(volume0*np.prod(ob.scale)-target))
            for ob in ms:
                if ob['role']=='leaflet':assert (ob.data.shape_keys.key_blocks['Open'].value>.5)==(s['Q_mL_s'][ob.name.split('_')[1]]>0)
        assert maxerr<.00005,maxerr
    animated=sum(bool((o.animation_data and o.animation_data.action) or (o.data.shape_keys and o.data.shape_keys.animation_data)) for o in ms)
    if k in ('A01','A02','A03','A04','C03','C04','C05','D09','D10','E10','E07'):
        assert animated>0
        if k!='A01':
            ob=next(o for o in ms if o.data.shape_keys); key=ob.data.shape_keys.key_blocks[1];v0=np.empty((len(key.data),3),'f');v1=np.empty_like(v0);key.data.foreach_get('co',v1.ravel());ob.data.shape_keys.key_blocks[0].data.foreach_get('co',v0.ravel());assert np.max(abs(v1-v0))>1e-7
    return dict(animated_meshes=animated,meshes=len(ms),vertices=totalverts,triangles=faces,port_markers=len(expected_ports),reopened_with=bpy.app.version_string,heart_visual_volume_error_mL=maxerr if k=='A01' else None)

def compare(actual, expected, field):
    if isinstance(expected, dict):
        assert actual.keys()==expected.keys(),field
        for k in expected:compare(actual[k],expected[k],field+'.'+k)
    elif isinstance(expected, (tuple,list)):
        assert len(actual)==len(expected),field
        for i,(a,b) in enumerate(zip(actual,expected)):compare(a,b,field+'.'+str(i))
    elif isinstance(expected, (int,float)) and not isinstance(expected,bool):
        assert math.isclose(actual,expected,rel_tol=1e-7,abs_tol=1e-9),(field,actual,expected)
    else:assert actual==expected,(field,actual,expected)

def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['all']
    key=args[0] if args else 'all'
    metadata=json.loads((PACKAGE/'src/component_geometry.json').read_text())
    ports=json.loads((PACKAGE/'src/interfaces.json').read_text())
    evidence=json.loads((PACKAGE/'qa/unit_trials.json').read_text())
    rows=json.loads((PACKAGE/'src/specification.json').read_text())['items']
    if key!='all' and key not in evidence:raise ValueError('Unknown component '+key)
    for row in rows:
        k=row['id']
        if key not in ('all',k):continue
        f=PACKAGE/'models'/row['file'];ev=evidence[k]['retest']
        assert hashlib.sha256(f.read_bytes()).hexdigest()==ev['sha256'],k
        measured=verify(k,f,ports[k])
        for field in ('triangles','meshes','vertices','port_markers','animated_meshes'):
            assert measured[field]==ev['geometry'][field],(k,field,measured[field],ev['geometry'][field])
        for v,tag in [(0,'single'),(1,'retest')]:
            got=run_test(k,metadata[k],ports[k],v)['metrics']
            compare(got,evidence[k][tag]['metrics'],k+'.'+tag)
        print('PASS',k,row['name'],measured['triangles'],flush=True)
if __name__=='__main__':main()
