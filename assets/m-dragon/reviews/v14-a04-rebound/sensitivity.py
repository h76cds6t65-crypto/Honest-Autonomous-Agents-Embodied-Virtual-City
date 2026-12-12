"""Test whether the frame-195 pair changes can be reproduced by copying just their changed vertices.
Offline diagnostics only. No changes to the replay, solver, intersection tolerances or model.
"""
from pathlib import Path
import itertools,sys
import numpy as np
from series import load,save,length,sha
from compare import count_pairs

def main(root,lab,out,mode):
    sys.path.insert(0,str(root/'tests'))
    from meshcheck import Engine,Mesh,islands,controls
    eng=Engine(lab/'check.so')
    controls(eng)
    top=np.load(lab/'normal/topology.npz')
    f=top['faces']
    control=np.load(lab/'normal/contact_only_195.npz')['world']
    if mode=='direction':
        run=load(lab/'candidate/extended.json')
        data=np.load(lab/'candidate/cache/local_195.npz')
        assert np.array_equal(data['contact_only'],control)
        assert np.array_equal(data['faces'],f)
        other=data['distributed']
        assert run['input_sha256']==sha(lab/'candidate/Pressure_A04.blend')
    else:
        assert mode=='distributed'
        run=load(lab/'normal/replay.json')
        assert run==load(root/'a04/results/extended.json')
        other=np.load(lab/'normal/distributed_195.npz')['world']
    assert run['frames'][-1]['frame']==195
    assert control.dtype==other.dtype==np.float32
    def scan(v):
        m=Mesh(eng,v,f)
        comp,inv=islands(m)
        assert inv['islands']==8
        return count_pairs(eng,m,comp)
    ref=scan(control)
    obs=scan(other)
    for tag,pairs in [('contact_only',ref),('distributed',obs)]:
        assert all(len(a)==run['frames'][-1][tag]['folds'][k] for k,a in pairs.items())
    def delta(a,b):
        rows=[]
        for kind in a:
            for sign,src,dst in [('added',b,a),('removed',a,b)]:
                for x in np.setdiff1d(src[kind],dst[kind],assume_unique=True):
                    i,j=divmod(int(x),len(f))
                    rows.append([kind,sign,i,j])
        return rows
    full=delta(ref,obs)
    vertices=np.unique(f[[idx for _,_,i,j in full for idx in (i,j)]]) if full else np.empty(0,dtype=int)
    altered=np.flatnonzero(np.any(control!=other,axis=1))
    ids=np.intersect1d(vertices,altered)
    lines=[]
    for j in ids:
        for k in np.flatnonzero(control[j]!=other[j]):
            a,b=control[j,k],other[j,k]
            gap=float(b)-float(a)
            lines.append(dict(vertex=int(j),axis='xyz'[k],control_m=float(a),other_m=float(b),delta_mm=gap*1000,
                one_float32_step=bool(np.nextafter(a,b,dtype=np.float32)==b)))
    apply=control.copy()
    apply[ids]=other[ids]
    undo=other.copy()
    undo[ids]=control[ids]
    forward=delta(ref,scan(apply))
    backward=delta(ref,scan(undo))
    singles=[]
    if 1<len(ids)<=10:
        for j in ids:
            probe=control.copy()
            probe[j]=other[j]
            singles.append(dict(vertex=int(j),changes=delta(ref,scan(probe))))
    multiple=[]
    if 2<len(ids)<=4:
        for n in range(2,len(ids)):
            for members in itertools.combinations(ids.tolist(),n):
                probe=control.copy()
                probe[list(members)]=other[list(members)]
                multiple.append(dict(vertices=list(members),changes=delta(ref,scan(probe))))
    d=dict(mode=mode,input_sha256=run['input_sha256'],frame=195,
           differing_vertices_overall=len(altered),pair_changes=full,
           all_involved_vertices=vertices.tolist(),changed_involved_vertices=ids.tolist(),
           coordinates=lines,control_with_changes=forward,other_with_changes_undone=backward,
           one_vertex_at_a_time=singles,subsets=multiple,copy_reproduces_full_delta=forward==full,
           undo_restores_control_pairs=not backward,
           note='Only vertices in the symmetric difference were exchanged in memory. Pair comparison uses the original strict scan on all faces. This is not a model repair.')
    save(out/('sensitivity_'+mode+'.json'),d)
    print(mode,len(full),len(vertices),ids.tolist(),len(lines),[v['one_float32_step'] for v in lines],
          forward==full,not backward,[(s['vertex'],len(s['changes'])) for s in singles])

if __name__=='__main__':
    main(*map(lambda s:Path(s).resolve(),sys.argv[1:4]),sys.argv[4])
