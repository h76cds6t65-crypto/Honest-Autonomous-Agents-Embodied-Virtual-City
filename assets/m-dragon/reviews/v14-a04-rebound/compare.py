"""Audit a saved direction candidate against both original branches. No Blender required."""
import sys, json, csv
from pathlib import Path
import numpy as np
from series import RUN, load, save, sha, length
SAMPLES=(97,108,114,119,120,147,171,195)

def count_pairs(eng,m,ids):
    h=eng.check(m,m,True)
    a,b=np.minimum(h['a'],h['b']),np.maximum(h['a'],h['b'])
    same=ids[a]==ids[b]
    encoded=a.astype('int64')*len(m.f)+b
    assert len(np.unique(encoded))==len(h)
    return {'within':np.sort(encoded[same]),'between':np.sort(encoded[~same])}

def run(root,lab,out):
    sys.path.insert(0,str(root/'tests'))
    from meshcheck import Engine, Mesh, controls, islands
    out.mkdir(parents=True,exist_ok=True)
    eng=Engine(lab/'check.so')
    controls(eng)
    src=lab/'normal'
    trial=lab/'candidate'
    raw=load(trial/'extended.json')
    old=load(root/'a04/results/extended.json')
    assert sha(trial/'Pressure_A04.blend')==raw['input_sha256']
    assert raw['initial_geometry_sha256']==old['initial_geometry_sha256']
    assert [r['frame'] for r in raw['frames']]==RUN
    assert load(src/'replay.json')==old
    original=old['frames']
    candidate=raw['frames']
    assert len(candidate)==len(original)
    for a,b in zip(candidate,original):
        assert {k:v for k,v in a.items() if k!='distributed'}=={k:v for k,v in b.items() if k!='distributed'}
        assert a['distributed']['blocks']==8
    save(out/'direction.json',raw)
    top=np.load(src/'topology.npz')
    rest=top['rest'].astype('d')
    f=top['faces']
    ids0=load(root/'a04/results/recovery.json')['ids']
    report={}
    changes=[]
    for fr in SAMPLES:
        frame=original[fr-97]
        alt=candidate[fr-97]
        ref=np.load(src/f'contact_only_{fr}.npz')['world']
        current=np.load(src/f'distributed_{fr}.npz')['world']
        with np.load(trial/'cache'/f'local_{fr}.npz') as z, np.load(src/f'wall_{fr}.npz') as w:
            assert np.array_equal(z['faces'],f)
            assert np.array_equal(z['wall'],w['v']) and np.array_equal(z['wall_faces'],w['f'])
            assert np.array_equal(z['contact_only'],ref)
            other=z['distributed']
        if fr==97:
            assert np.array_equal(ref,rest) and np.array_equal(ref,current) and np.array_equal(ref,other)
        row={}
        all_sets={}
        for tag,v,r in [('contact_only',ref,frame['contact_only']),('distributed',current,frame['distributed']),('direction',other,alt['distributed'])]:
            m=Mesh(eng,v,f)
            comp,invariants=islands(m)
            assert invariants['islands']==8 and np.isfinite(v).all()
            assert all(r['folds'][k]==value for k,value in invariants.items())
            all_sets[tag]=count_pairs(eng,m,comp)
            diff=length((v.astype('d')-rest)*1000)
            relative=length((v.astype('d')-ref)*1000)
            assert abs(diff.max()-r['peak_mm'])<1e-9
            row[tag]=dict(max_mm=float(diff.max()),peak_vertex=int(diff.argmax()),
                          rms_mm=float(np.sqrt(np.mean(diff**2))),over_0_1=int(sum(diff>.1)),
                          original_21_max_mm=float(diff[ids0].max()),gap_to_control_mm=float(relative.max()))
            for name,items in all_sets[tag].items():
                assert len(items)==r['folds'][name]
                base=all_sets['contact_only'][name]
                add=np.setdiff1d(items,base,assume_unique=True)
                lost=np.setdiff1d(base,items,assume_unique=True)
                row[tag][name]=dict(count=len(items),added=len(add),removed=len(lost))
                if fr==195:
                    for change,delta in [('added',add),('removed',lost)]:
                        for x in delta:
                            i,j=divmod(int(x),len(f))
                            vertices=np.unique(f[[i,j]]).tolist()
                            changes.append(dict(branch=tag,kind=name,change=change,triangles=[i,j],
                                vertices=vertices,includes_tracked=bool(set(ids0)&set(vertices)),
                                max_vertex_gap_mm=float(relative[vertices].max())))
        report[fr]=row
        print(fr,[(tag,d['within']['count'],round(d['max_mm'],7)) for tag,d in row.items()],flush=True)
    phase={}
    for tag,seq in [('distributed',original),('direction',candidate)]:
        a=[r['distributed'] for r in seq]
        assert all(np.isfinite(v['peak_mm']) for v in a)
        phase[tag]=dict(cross_frames=[r['frame'] for r in seq if r['distributed']['cross']],
                        outside_frames=[r['frame'] for r in seq if r['distributed']['outside']],
                        peak_mm=max(v['peak_mm'] for v in a),first_peak_frame=max(RUN,key=lambda i:a[i-97]['peak_mm']),
                        last_over_0_1=max((i for i in RUN if a[i-97]['peak_mm']>.1),default=None),
                        max_after_147_mm=max(v['peak_mm'] for v in a[51:]),
                        rise_162_to_169_mm=a[169-97]['peak_mm']-a[162-97]['peak_mm'])
    save(out/'compare.json',dict(input_original=old['input_sha256'],input_direction=raw['input_sha256'],
         unchanged_control_frames=len(RUN),summary=phase,frames=report,changes_195=changes))

if __name__=='__main__':
    run(*[Path(s).resolve() for s in sys.argv[1:]])
