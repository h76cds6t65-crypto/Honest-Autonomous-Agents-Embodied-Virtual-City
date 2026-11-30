"""Engineering experiments on the actual corneal graph, auditory duct areas and 24 rib shapes."""
import json,sys
from pathlib import Path
import numpy as np
V=Path(__file__).resolve().parents[1]
def gather(cache):
    import bpy
    sys.path.insert(0,str(V/'src'))
    from unit import asset,evaluated,faces
    from fittings import MOUNTS,world
    for side,eye,source,drain in [('L','G02','G12','G14'),('R','G03','G13','G15')]:
        d={};bpy.ops.wm.open_mainfile(filepath=str(asset(eye)),load_ui=False);sc=bpy.context.scene;sc.frame_set(1);o=sc.objects['Cornea'];d['v']=world(evaluated(o),MOUNTS[eye]['rest'])*1000;d['f']=faces(o.data)
        for k,names,idx,tag in [(source,['duct_1','duct_2','duct_3'],-1,'sources'),(drain,['canaliculus_1','canaliculus_2'],0,'drains')]:
            bpy.ops.wm.open_mainfile(filepath=str(asset(k)),load_ui=False);tr=json.loads(bpy.context.scene['v04_traces']);d[tag]=world(np.array([tr[n][idx] for n in names]),MOUNTS[eye]['rest'])*1000
        np.savez(cache/('film_'+side+'.npz'),**d)
def film(cache,side):
    from scipy.spatial import cKDTree
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra
    ar=np.load(cache/('film_'+side+'.npz'));v=ar['v'];f=ar['f'];Y=v[f].mean(1)[:,1];f=f[Y<np.median(Y)];ids,ix=np.unique(f,return_inverse=True);v=v[ids];f=ix.reshape(f.shape)
    area=np.zeros(len(v));a=.5*np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)
    for n in range(3):np.add.at(area,f[:,n],a/3)
    edges,cnt=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0,return_counts=True);rim=np.unique(edges[cnt==1]);tree=cKDTree(v[rim]);src=rim[tree.query(ar['sources'])[1]];sink=np.unique(rim[tree.query(ar['drains'])[1]]);assert np.all(area>0) and len(np.intersect1d(src,sink))==0
    i,j=edges.T;l=np.linalg.norm(v[i]-v[j],axis=1);w=np.sqrt(area[i]*area[j])/np.maximum(l*l,1e-10);degree=np.bincount(np.r_[i,j],np.r_[w,w],len(v));step=.75*min(area/degree)
    net=csr_matrix((np.r_[l,l],(np.r_[i,j],np.r_[j,i])),shape=(len(v),len(v)));dist=dijkstra(net,indices=sink,min_only=True,directed=False);assert np.isfinite(dist).all();next_node=np.arange(len(v))
    for n in range(len(v)):
        adj=net[n].indices
        if dist[n]:
            next_node[n]=adj[np.argmin(np.linalg.norm(v[adj]-v[n],axis=1)+dist[adj])];assert dist[next_node[n]]<dist[n]
    cases={}
    for name,blink,drain,supply in [('no_blink',False,True,1.),('blink',True,True,1.),('drain_blocked',True,False,1.),('dry',True,True,0.)]:
        mass=np.zeros(len(v));evap=discharged=input_v=error=coverage=0.
        for t in range(960):
            dose=supply/240 if t<240 else 0.;np.add.at(mass,src,dose/len(src));input_v+=dose;speed=1. if blink and t%80<27 else .06
            flux=step*speed*w*(mass[i]/area[i]-mass[j]/area[j]);mass+=np.bincount(np.r_[j,i],np.r_[flux,-flux],len(v))
            if blink and 21<=t%80<39:
                swept=mass*.21;mass+=np.bincount(next_node,swept,len(v))-swept
            if drain:
                loss=mass[sink]*.115;mass[sink]-=loss;discharged+=loss.sum()
            vap=mass*.00011;mass-=vap;evap+=vap.sum();error=max(error,abs(input_v-mass.sum()-discharged-evap));assert mass.min()>=-1e-12
            if t==479:coverage=float(area[mass/area>input_v/area.sum()*.02].sum()/area.sum()) if input_v else 0.
        assert error<1e-10;cases[name]=dict(input_uL=round(input_v,8),film_uL=float(mass.sum()),evaporated_uL=evap,drained_uL=discharged,wet_fraction_at_tick480=coverage,max_error_uL=error)
    assert cases['blink']['wet_fraction_at_tick480']>cases['no_blink']['wet_fraction_at_tick480'] and cases['blink']['drained_uL']>.01 and cases['drain_blocked']['drained_uL']==cases['dry']['film_uL']==0
    return dict(corneal_area_mm2=float(area.sum()),nodes=len(v),source_vertices=src.tolist(),punctum_vertices=sink.tolist(),scenarios=cases)
def ear(data,k):
    areas=[data[str(fr)][k]['vent']['midsection_area_mm2'] for fr in (1,13)];C=.032;gain=.028;duration=2.;cases={}
    for name in ['held_narrow','swallow','blocked']:
        for p0 in (-80.,80.):
            p=p0;vent=0.
            for t in np.linspace(0,1,201)[:-1]:
                h=np.sin(np.pi*t)**2 if name=='swallow' else 0.;area=(1-h)*areas[0]+h*areas[1];g=0. if name=='blocked' else gain*area**2
                after=p*np.exp(-g*duration/200/C);vent+=C*(p-after);p=after
            delta=abs(C*p0-C*p-vent);assert delta<1e-11;cases[name+('_positive' if p0>0 else '_negative')]=dict(initial_Pa=p0,final_Pa=p,net_vented_mm3=vent,residual_mm3=delta)
    for s in ['positive','negative']:assert abs(cases['swallow_'+s]['final_Pa'])<abs(cases['held_narrow_'+s]['final_Pa'])<abs(cases['blocked_'+s]['final_Pa'])
    return dict(measured_rest_open_areas_mm2=areas,assumed_compliance_mm3_per_Pa=C,scenarios=cases)
def ribs(cache):
    from scipy.spatial import ConvexHull
    a=np.load(cache/'ribs.npz');rows=json.loads((cache/'H08.json').read_text())['attachments'];rest=[];peak=[];mat={};hinges={};maximum=0.
    for k in a.files:
        if k.startswith('f'):continue
        v=a[k];s=1 if k[0]=='L' else -1;posterior=v[v[:,1]>np.median(v[:,1])];h=np.median(posterior[s*posterior[:,0]<np.quantile(s*posterior[:,0],.07)],axis=0);i=int(k[1:]);x=-np.radians(3.+.07*i);y=-s*np.radians(.8+.14*i)
        rx=np.array([[1,0,0],[0,np.cos(x),-np.sin(x)],[0,np.sin(x),np.cos(x)]]);ry=np.array([[np.cos(y),0,np.sin(y)],[0,1,0],[-np.sin(y),0,np.cos(y)]])
        T=ry@rx;mat[k]=T;hinges[k]=h;p=(v-h)@T.T+h;rest.append(v[ConvexHull(v).vertices]);peak.append(p[ConvexHull(p).vertices]);maximum=max(maximum,np.linalg.norm(p-v,axis=1).max())
    vr=ConvexHull(np.vstack(rest)).volume;vp=ConvexHull(np.vstack(peak)).volume;assert vp>vr;strain={}
    for r in rows:
        u,l=r['upper'],r['lower'];a,b=np.array(r['start']),np.array(r['end']);ap=mat[u]@(a-hinges[u])+hinges[u];bp=mat[l]@(b-hinges[l])+hinges[l];strain.setdefault(r['layer'],[]).append(np.linalg.norm(ap-bp)/np.linalg.norm(a-b)-1)
    return dict(ribs=len(rest),rib_bundles=len(rows),rest_hull_mL=vr/1000,peak_hull_mL=vp/1000,delta_mL=(vp-vr)/1000,max_displacement_mm=maximum,pressure_test_Pa=100,work_J=100*(vp-vr)*1e-9,layer_strain_ranges={k:[min(v),max(v)] for k,v in strain.items()},scope='prescribed small rotations; rib convex hull, not tidal volume')
def run(mode,cache):
    data=json.loads((V/'qa/posed_interfaces.json').read_text())['tissues'];report=dict(tear_film={s:film(cache,s) for s in ('L','R')},middle_ear={k:ear(data,k) for k in ('G18','G19')},thorax=ribs(cache))
    if mode=='repeat':assert report==json.loads((V/'qa/coupling_first.json').read_text())
    (V/'qa'/('coupling_'+mode+'.json')).write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
if __name__=='__main__':
    mode,d=sys.argv[-2:];cache=Path(d)
    if mode=='gather':gather(cache)
    else:run(mode,cache)
