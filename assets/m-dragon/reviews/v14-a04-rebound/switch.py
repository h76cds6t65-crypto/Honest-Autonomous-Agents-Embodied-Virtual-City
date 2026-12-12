"""Locate competing projections and decompose the observed increase in the norm.
Fit face IDs geometrically. Blender reports the nearest position, not a face ID here.
"""
from pathlib import Path
import sys
import numpy as np
from series import load,save,select,length

def plane(query,t):
    a,b,c=t
    u=b-a
    v=c-a
    n=np.cross(u,v)
    n=n/length(n)
    q=query-n*np.dot(query-a,n)
    uv=np.linalg.lstsq(np.stack([u,v],axis=1),q-a,rcond=None)[0]
    assert min(uv)>=-1e-5 and uv.sum()<=1.00001,uv
    return q,float(length(q-query))

def fit(point,w):
    a,b,c=w.transpose(1,0,2)
    # Exclude nonlocal boxes first, then rank by perpendicular projection error.
    ids=np.where(((point>=w.min(axis=1)-.002)&(point<=w.max(axis=1)+.002)).all(axis=1))[0]
    valid=[]
    for key in ids:
        try:
            q,_=plane(point,w[key])
        except AssertionError:
            continue
        valid.append((float(length(q-point)),int(key)))
    assert len(valid)>0
    gap,index=min(valid)
    assert gap<.001
    return index

def main(lab,out):
    src=lab/'normal'
    with np.load(src/'wall_97.npz') as z:
        mesh=z['v'][z['f']].astype('d')*1000
    audit=load(src/'audit.json')['frames']
    assert all(r['wall']==audit[0]['wall'] for r in audit if r['frame']>=147)
    series={fr:{k:v[0] for k,v in select(src,fr,[4758]).items()} for fr in [97,*range(147,178)]}
    faces=[fit(series[k]['closest'],mesh) for k in [97,147]]
    assert len(set(faces))==2
    records={}
    for fr,d in series.items():
        alt=[plane(d['pre'],mesh[key]) for key in faces]
        errors=[float(length(d['closest']-q)) for q,gap in alt]
        m=int(np.argmin(errors))
        assert errors[m]<.001 and errors[1-m]>1.
        records[fr]=dict(fitted_face=faces[m],fit_error_mm=errors[m],other_error_mm=errors[1-m],
                         projected_distances_mm=[gap for q,gap in alt],
                         query_shift_from_start_mm=float(length(d['pre']-series[97]['pre'])),
                         projected_separation_mm=float(length(alt[0][0]-alt[1][0])),
                         peak_vertex=audit[fr-97]['distributed']['peak_vertex'],
                         displacement_mm=float(length(d['world']-series[97]['world'])))
    a,b=series[162],series[169]
    x,y=[item['world']-series[97]['world'] for item in [a,b]]
    axis=(y+x)/(length(y)+length(x))
    # Dot((y+x)/(|y|+|x|), y-x) equals |y| - |x|. Attribute the signed change
    # to the additive offsets of the same vertex; do not sum their magnitudes.
    project=lambda k: float(np.dot(axis,b[k]-a[k]))
    terms={'before_contact_mm':project('pre'),
           'half_history_mm':.5*project('history'),
           'half_extra_normal_mm':.5*(project('recovered')-project('history')),
           'half_final_guard_mm':.5*project('guard'),
           'neighbor_share_mm':project('shared')-.5*project('raw')}
    change=float(length(y)-length(x))
    residual=change-sum(terms.values())
    assert abs(residual)<.0003
    switches=[fr for fr in range(148,178) if records[fr]['fitted_face']!=records[fr-1]['fitted_face']]
    stats=dict(vertex=4758,fitted_faces=faces,branch_change_frames=switches,frames=records,
               increase_162_169_mm=change,terms=terms,rounding_residual_mm=residual,
               note='World mm. Plane fit to exported float32 wall, not an internal Blender triangle ID. Signed contributions at 4758 use the same two endpoint vectors.')
    save(out/'switch.json',stats)
    print('Fitted',faces,'changes',switches,'norm rise',change,'terms',terms,'rounding',residual)

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
