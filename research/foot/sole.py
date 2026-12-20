# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Synthetic quasi-static sole, SI. Independent of Humanoit display displacement."""
import json,resource,sys,time
from pathlib import Path
import numpy as np

def check(ok,label):
    if not ok: raise ValueError(label)

class Foundation:
    def __init__(self,r):
        self.v=v=np.array(r['vertices']).reshape(-1,3)
        tri=np.array(r['triangles']).reshape(-1,3)
        a,b,c=v[tri].transpose(1,0,2)
        projected=np.maximum(0.,-np.cross(b-a,c-a)[:,1])/2
        self.area=np.bincount(tri.ravel(),np.repeat(projected/3.,3),minlength=len(v))
        x,y,z=v.T
        self.reg=np.select([z<.019,z<.074,z<.146],[0,1,2],3)
        self.thickness=np.array([.018,.012,.014,.009])[self.reg]
        # Synthetic tangent moduli, Pa. No subject-specific calibration.
        self.k=self.area*np.array([500000.,400000.,560000.,410000.])[self.reg]/self.thickness
        self.mode=np.exp(-((z-.048)/.041)**2)
        self.arch=126000. # N/m
    def solve(self,P=320.,x0=.1,z0=.048,liner=False,mound=False,start=None):
        x,y,z=self.v.T
        ground=.002*np.exp(-((x-.088)/.022)**2-((z-.103)/.017)**2) if mound else np.zeros_like(x)
        h=y-ground
        k=self.k
        if liner:k=k/(1+k/np.maximum(1e-12,self.area*50e6))
        D=np.array([np.ones(len(x)),(x-x0)/.1,(z-z0)/.1,self.mode]).T
        check(np.isfinite([P,x0,z0]).all() and P>0 and .055<x0<.145 and -.04<z0<.17,'domain')
        load=np.array([P,0.,0.,P])
        extra=np.diag([0.,0.,0.,self.arch])
        q=np.array([.004,0.,0.,.002]) if start is None else start.copy()
        def potential(q):
            g=np.maximum(0,D@q-h)
            return .5*((k*g)@g+q@extra@q)-load@q
        for it in range(1,36):
            gap=D@q-h
            f=k*np.maximum(0,gap)
            res=D.T@f+extra@q-load
            if np.linalg.norm(res,np.inf)<1e-8:break
            step=np.linalg.solve(D.T@((k*(gap>0))[:,None]*D)+extra,res)
            for j in range(22):
                trial=q-step*(.5**j)
                if potential(trial)<=potential(q)-1e-4*.5**j*(res@step)+1e-14:break
            else:raise ValueError('line search')
            q=trial
        else:raise ValueError('residual')
        active=f>0
        pad=f/np.maximum(1e-12,self.k)
        ins=f/np.maximum(1e-12,self.area*50e6) if liner else np.zeros_like(f)
        clearance=h-D@q+pad+ins
        cop=np.array([f@x,f@z])/f.sum()
        peak_ratio=np.max(pad/self.thickness)
        check(abs(f.sum()-P)<1e-6 and np.linalg.norm(cop-[x0,z0])<1e-9,'balance')
        check(clearance.min()>-1e-10 and abs(f@clearance)<1e-9,'complementarity')
        check(0<=peak_ratio<.60 and 0<=q[3]<.008,'outside synthetic small travel envelope')
        info=dict(load_N=P,target_xz_m=[x0,z0],reaction_N=float(f.sum()),cop_m=cop.tolist(),iterations=it,
          force_error_N=float(abs(f.sum()-P)),cop_error_m=float(np.linalg.norm(cop-[x0,z0])),
          min_gap_m=float(clearance.min()),max_compression_mm=float(1000*pad.max()),fraction=float(peak_ratio),
          sag_mm=float(q[3]*1000),liner_mm=float(1000*ins.max()),area_m2=float(self.area[active].sum()),
          peak_nodal_Pa=float(np.max(f[active]/self.area[active])),region_N=dict(zip(['heel','arch','ball','toes'],
          np.bincount(self.reg,weights=f,minlength=4).tolist())))
        return info,q,f

def shear(sole,f):
    idx=f>0
    k=sole.area[idx]*15e6
    cap=.45*f[idx]
    stretch=np.zeros_like(cap)
    trace=[]
    x=0.
    for mm in [0,.1,.25,1,2,4,8,8,4,0,-4,0]:
        dx=mm*.001-x
        x+=dx
        trial=stretch+dx
        force=np.clip(k*trial,-cap,cap)
        new=force/k
        slip=trial-new
        work=force.sum()*dx
        dissipated=force@slip
        numerical=.5*k@((new-stretch)**2)
        stored=.5*k@(new**2-stretch**2)
        residual=work-stored-dissipated-numerical
        check(abs(residual)<1e-12 and dissipated>=-1e-12 and np.all(abs(force)<=cap+1e-12),'slip budget')
        trace.append(dict(x_mm=mm,shear_N=float(force.sum()),max_increment_mm=float(1000*np.max(abs(slip))),
                      heat_J=float(dissipated),discretization_J=float(numerical),energy_residual_J=float(residual)))
        stretch=new
    check(abs(trace[6]['shear_N']-144)<1e-6 and trace[7]['max_increment_mm']<1e-9,'stick and slide')
    return trace

def study(ref):
    sole=Foundation(ref)
    cases={'stand':{},'lighter':dict(P=160.),'heavier':dict(P=480.),'heel_bias':dict(P=260.,z0=-.004),
           'forefoot_bias':dict(z0=.098),'lateral':dict(x0=.109),'mound':dict(mound=True),'liner':dict(liner=True)}
    trials={n:sole.solve(**p)[0] for n,p in cases.items()}
    check(trials['lighter']['max_compression_mm']<trials['stand']['max_compression_mm']<trials['heavier']['max_compression_mm'],'load slope')
    q=None
    cold=warm=0
    rows=[]
    drift=0.
    for z0 in np.linspace(-.004,.098,43):
        a,_,f=sole.solve(z0=float(z0))
        b,q,g=sole.solve(z0=float(z0),start=q)
        cold+=a['iterations']
        warm+=b['iterations']
        drift=max(drift,float(np.max(abs(f-g))))
        rows.append(b)
    check(drift<1e-6 and warm<cold,'continuation')
    check(rows[0]['region_N']['heel']>rows[-1]['region_N']['heel'],'load transfer')
    return dict(cases=trials,transfer=rows,cold_iterations=cold,warm_iterations=warm,
                force_drift_N=drift,friction=shear(sole,sole.solve()[2]),calibrated=False)
if __name__=='__main__':
    folder=Path(sys.argv[1])
    start=time.perf_counter()
    result=study(json.loads((folder/'ref.json').read_bytes()))
    cost=dict(study_ms=(time.perf_counter()-start)*1000,process_peak_RSS_KiB_linux=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    print(result['cases']['stand'],result['cold_iterations'],result['warm_iterations'],cost)
    for name,data in [('sole',result),('sole-cost',cost)]:
        (folder/(name+'.json')).write_text(json.dumps(data,sort_keys=True,allow_nan=False)+'\n')
