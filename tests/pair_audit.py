"""Count transverse face pairs on every unordered organ pair of a pose; closed-contact counts are kept."""
from pathlib import Path
import itertools, json, sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from meshcheck import Engine,Mesh,controls,islands
cache,lib,output,frame=sys.argv[1:]
cache=Path(cache);out=Path(output);fr=int(frame)
e=Engine(lib);controls(e)
organ_dir=cache/'organs'/frame
org={}
for p in sorted(organ_dir.glob('*.npz')):
    with np.load(p) as z:org[p.stem]=Mesh(e,z['v'],z['f'])
assert len(org)==104
body=org['G08']
bounds={k:(m.v.min(0),m.v.max(0)) for k,m in org.items()}
positive={}
for a,b in itertools.combinations(org,2):
    alo,ahi=bounds[a];blo,bhi=bounds[b]
    if np.any(alo>bhi) or np.any(blo>ahi):continue
    count=e.check(org[a],org[b])
    if count:positive[a+'/'+b]=int(count)
h=e.check(body,body,True)
face_island,body_topology=islands(body)
main=np.bincount(face_island).argmax()
live=body_topology
live['body_self']=len(h)
live['main_skin_self']=int(np.count_nonzero((face_island[h['a']]==main)&(face_island[h['b']]==main)))
live['nail_related']=len(h)-live['main_skin_self']
v=body.v.astype('d');f=body.f;av=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
live['zero_area']=int(np.count_nonzero((av==0).all(1)))
z=org['R05'];_,uterus=islands(z);uterus.update(triangles=len(z.f),self_pairs=e.check(z,z))
pairs=['A05/A06','A05/A07','C01/C03','C02/C04','C03/C05','C04/C05','C05/C06','D09/D10','D10/E01','E01/E02','E02/E03','E03/E04','E06/E07','E07/E08','E10/E12','E11/E13','R03/R05','R04/R05','R05/R06']
interfaces={}
for pair in pairs:
    a,b=pair.split('/')
    da=cKDTree(org[a].v).query(org[b].v,workers=1)[0]
    interfaces[pair]=float(1000*da.min())
data=dict(frame=fr,parts=len(org),pair_tests=len(org)*(len(org)-1)//2,pairs_with_crossing=len(positive),crossing_pairs=positive,
          bare_body=live,uterus=uterus,minimum_vertex_gap_mm=interfaces)
out.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')
print(fr,len(positive),live['body_self'],{s:positive.get(s,0) for s in ['A04/E09','A04/C01','A04/C02','A05/D09','D09/E09','D10/E09']},flush=True)
