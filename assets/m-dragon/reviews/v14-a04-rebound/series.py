"""Reduce a complete, continuously evaluated replay. Output lengths and points in world mm."""
from pathlib import Path
import csv, hashlib, json, sys
import numpy as np

RUN=list(range(97,196))
KEYS=['contact_only','distributed']
SAMPLES=[97,108,114,119,120,133,*range(138,181),195]
# Keep the same points in each frame. 43786 is the late reference maximum.
def load(p):
    return json.loads(p.read_text())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):
    dest=p.with_suffix('.tmp')
    dest.write_text(json.dumps(d,indent=1,allow_nan=False)+'\n')
    dest.replace(p)
def length(v):
    return np.linalg.norm(v,axis=-1)
def select(folder,fr,ids):
    with np.load(folder/f'distributed_{fr}.npz') as f:
        matrix=f['matrix']
        assert np.array_equal(matrix[:3,:3],matrix[0,0]*np.eye(3)) and not matrix[:3,3].any()
        s=1000*matrix[0,0]
        d={k:f[k][ids].astype('d')*s for k in ['pre','closest','closest2','goal','history',
                        'recovered','guard','raw','shared','co','signed','signed2','grid','grid2']}
        d['world']=f['world'][ids].astype('d')*1000
        assert all(np.isfinite(x).all() for x in d.values())
        assert np.max(length(d['co']-d['pre']-d['shared']))<.0002
        assert np.max(length(d['raw']-d['recovered']-d['guard']))<.00001
        return d
def ingest(root,lab,out):
    orig=load(root/'a04/results/extended.json')
    r=load(root/'a04/results/recovery.json')
    hashes={}
    for name in ['normal','parked']:
        path=lab/name
        row=load(path/'replay.json')
        detail=load(path/'audit.json')
        assert row['input_sha256']==orig['input_sha256']==sha(root/'Pressure_A04.blend')
        assert row['initial_geometry_sha256']==orig['initial_geometry_sha256']
        assert detail['mode']==name
        assert [x['frame'] for x in row['frames']]==[x['frame'] for x in detail['frames']]==RUN
        hashes[name]=detail['frames']
        if name=='normal':
            assert row==orig
        else:
            parked=row['frames']
            for item in parked:
                assert item['probe_y_min_mm']==orig['frames'][0]['probe_y_min_mm']
        save(out/(name+'_audit.json'),detail)
        if name=='parked':
            save(out/'parked.json',row)
    for key in ('wall','probe'):
        assert all(q[key]==hashes['normal'][0][key] for q in hashes['parked'])
    ref=hashes['normal'][0]
    stable={key:max(q['frame'] for q in hashes['normal'] if q[key]!=ref[key])+1 for key in ('wall','probe')}
    stat=dict(input_sha256=orig['input_sha256'],sequence_sha256=sha(root/'a04/results/extended.json'),
              replayed_equal=99,constant_from=stable,
              parked_max_mm={k:max(row[k]['peak_mm'] for row in parked) for k in KEYS})
    top=np.load(lab/'normal/topology.npz')
    ids0=r['ids']
    maxima={fr:hashes['normal'][fr-97]['distributed']['peak_vertex'] for fr in RUN}
    ids=np.array(sorted(set(ids0)|{43786}|{maxima[f] for f in range(159,178)}),dtype=int)
    assert len(ids0)==21
    # Test the contact displacement averaging from the actual edges, not just by scalar peak.
    faces=top['faces']
    near=[]
    for i in ids:
        nbr=np.unique(faces[(faces==i).any(axis=1)])
        near.append(nbr[nbr!=i])
    source=lab/'normal'
    base=select(source,97,ids)
    prev=None
    outrows=[]
    max_history_error=max_share_error=0.
    for fr in SAMPLES:
        a=select(source,fr,ids)
        with np.load(source/f'distributed_{fr}.npz') as trial:
            world=trial['world']
            refrow=hashes['normal'][fr-97]['distributed']
            assert hashlib.sha256(world.tobytes()).hexdigest()==refrow['vertex_sha256']
            diff=length((world.astype('d')-top['rest'])*1000)
            assert int(np.argmax(diff))==maxima[fr]
            assert abs(diff.max()-orig['frames'][fr-97]['distributed']['peak_mm'])<1e-10
            if fr in (147,171,195):
                assert np.allclose(diff[ids0],r['frames'][str(fr)]['tracked_mm'],rtol=0,atol=1e-10)
            raw=trial['raw'].astype('d')*trial['matrix'][0,0]*1000
            share=.5*(a['raw']+np.array([np.mean(raw[j],axis=0) for j in near]))
            max_share_error=max(max_share_error,float(length(a['shared']-share).max()))
        step=prev is not None and fr==prevfr+1
        if step:
            decay=np.exp(-1/(24*.16))
            v=prev['history']*decay
            m=length(a['goal'])
            unit=a['goal']/np.maximum(1e-25,m[:,None])
            expected=v+unit*np.maximum(0.,m-(v*unit).sum(axis=1))[:,None]
            max_history_error=max(max_history_error,float(length(expected-a['history']).max()))
        for j,i in enumerate(ids):
            line=dict(frame=fr,vertex=int(i),tracked_147=int(i in ids0),frame_max=int(i==maxima[fr]))
            for k in ['pre','closest','closest2','goal','history','recovered','guard','raw','shared','world']:
                for dim,v in zip('xyz',a[k][j]):
                    line[k+'_'+dim]=float(v)
                line[k+'_from97']=float(length(a[k][j]-base[k][j]))
                if k in ['pre','closest','goal','world']:
                    line[k+'_step']=float(length(a[k][j]-prev[k][j])) if step else None
            for k in ['signed','signed2','grid','grid2']:
                line[k]=float(a[k][j])
            outrows.append(line)
        prevfr,prev=fr,a
    assert max_history_error<.0001 and max_share_error<.0001,(max_history_error,max_share_error)
    stat.update(fixed_ids=ids.tolist(),frames=SAMPLES,tracked_147=ids0,averaging_error_mm=max_share_error,
                history_error_mm=max_history_error,number_of_rows=len(outrows))
    with (out/'points.csv').open('w',newline='') as stream:
        wr=csv.DictWriter(stream,fieldnames=outrows[0].keys(),lineterminator='\n')
        wr.writeheader()
        for row in outrows:
            wr.writerow({k:(f'{v:.10f}' if isinstance(v,float) else v) for k,v in row.items()})
    stat['points_sha256']=sha(out/'points.csv')
    save(out/'series.json',stat)
    print('samples',len(outrows),'max reconstruction errors (mm)',max_history_error,max_share_error)
    return outrows

if __name__=='__main__':
    root,lab,out=[Path(s).resolve() for s in sys.argv[1:]]
    out.mkdir(exist_ok=True,parents=True)
    ingest(root,lab,out)
