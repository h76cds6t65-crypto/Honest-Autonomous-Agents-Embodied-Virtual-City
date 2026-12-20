# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Run with single-thread BLAS and a fresh output directory."""
import csv, json, hashlib, platform, sys, resource
from pathlib import Path
from dataclasses import asdict
import scipy
import numpy as np
from fem import Patch, Specimen
from time import perf_counter

def require(ok,msg):
    if not ok:raise AssertionError(msg)

def save(file,obj):
    Path(file).write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n')

def smooth(x):
    a=min(max(x,0.),1.)
    return a*a*(3-2*a)

def plate(t,depth=.0008,rate=.10,hold=.50,release=.08):
    scale=smooth((t-.10)/rate)-smooth((t-.10-rate-hold)/release)
    return .00035-(depth+.00035)*scale

def run_trace(m,duration=2.,command=plate,drive=None,predictor=None,detail=True):
    m.reset()
    h=m.h
    metrics=[]
    signature=hashlib.sha256()
    work=0.
    largest_excess=0.
    prev_E=m.energy()
    prev_plate=command(0.)
    measures=[]
    times=[]
    top_mean=[]
    iters=0
    max_bound=m.injectivity_bound(m.u)
    internal_clearance=np.inf
    for i in range(1,round(duration/h)+1):
        t=i*h
        y=command(t)
        f=drive(t,m) if drive else None
        prev_u=m.u
        tic=perf_counter()
        m.step(y,f,predictor)
        times.append((perf_counter()-tic)*1000)
        iters+=m.substeps
        max_bound=max(max_bound,m.injectivity_bound(m.u))
        internal_z=(m.x+m.expand(m.u))[m.interior,2].max()
        internal_clearance=min(internal_clearance,y+m.x[m.top,2].max()-internal_z)
        # A moving contact can do at most -p.d(plane) of external work.
        inc=-m.p.sum()*(y-prev_plate)
        if f is not None:
            inc+=(m.mass*np.broadcast_to(f,m.x.shape).ravel()[m.free])@(m.u-prev_u)
        work+=inc
        prev_plate=y
        e=m.energy()
        largest_excess=max(largest_excess,e-prev_E-inc)
        prev_E=e
        if detail:
            r=m.sensors(y)
            metrics.append(dict(t_s=t,plate_mm=y*1000,work_J=work,**r))
        top_mean.append(np.average(m.u[m.q]-m.u0[m.q],weights=m.area)*1000)
        measures.append((m.p.sum(),e, np.max(m.u[m.q]+m.offset-y-m.soft*m.p)))
        for a in [m.u,m.v,m.z,m.p]:
            signature.update(a.astype('<f8',copy=False).tobytes())
    M=np.array(measures)
    require(largest_excess<1e-10,'energy increased beyond boundary work')
    require(M[:,2].max()<=1.1e-11,'penetration')
    require(max_bound<1. and internal_clearance>0,'geometric sweep certificate failed')
    res=dict(injectivity_F_bound=max_bound,non_top_plane_clearance_mm=1000*internal_clearance,
         steps=len(times),tetrahedra=len(m.t),free_dofs=len(m.free),dt_s=h,
         max_unaccounted_energy_gain_J=float(largest_excess),work_J=float(work),
         final_energy_J=float(M[-1,1]),peak_energy_J=float(M[:,1].max()),
         max_penetration_mm=max(float(M[:,2].max()*1000),0.),max_force_N=float(M[:,0].max()),
         final_mean_z_mm=float(top_mean[-1]),minimum_mean_z_mm=float(min(top_mean)),
         physical_state_sha256=signature.hexdigest(),linear_active_solves=iters)
    if detail:
        res.update(max_displacement_mm=max(r['max_displacement_mm'] for r in metrics),
             max_speed_mm_s=max(r['max_speed_mm_s'] for r in metrics),
             minimum_J=min(r['minimum_J'] for r in metrics),maximum_J=max(r['maximum_J'] for r in metrics),
             max_abs_volume_change_fraction=max(abs(r['volume_change_fraction']) for r in metrics),
             max_strain_norm=max(r['max_strain_norm'] for r in metrics),
             max_liner_deflection_mm=max(r['liner_deflection_mm'] for r in metrics))
        require(res['minimum_J']>0 and res['max_abs_volume_change_fraction']<.05,'shape')
        require(res['max_strain_norm']<.12,'strain outside fixture test envelope')
    timings=dict(mean_step_ms=float(np.mean(times)),p95_step_ms=float(np.percentile(times,95)),total_step_ms=float(sum(times)))
    return res,metrics,np.column_stack([top_mean,M[:,:2]]),timings

def compression_check():
    # nu=0 gives an exact uniaxial quasistatic patch test with normal rollers.
    m=Patch(4,1/240,Specimen(nu=0.,branch=0.),gravity=0.,rollers=True)
    require(abs(m.vol.sum()-.04**2*.02)<1e-16 and abs(m.full_mass.sum()-.032)<1e-12,'assembled volume or mass')
    require(abs(m.area.sum()-.04**2)<1e-14,'area')
    require(np.array_equal(m.expand(np.arange(len(m.free))).ravel()[m.free],np.arange(len(m.free))),'scatter')
    for i in range(480):m.step(-.0006*smooth((i+1)/60))
    r=m.sensors(-.0006)
    exact=-.03*m.x[:,2]
    err=np.max(abs(m.expand(m.u)[:,2]-exact))
    require(err<1e-12,'linear displacement')
    require(abs(r['total_normal_N']-.576)<1e-9,'uniaxial load')
    require(abs(r['volume_change_fraction']+.03)<1e-10,'relative volume')
    require(abs(r['max_strain_norm']-.03)<1e-10,'strain')
    return dict(max_nodal_error_mm=err*1000,expected_N=.576,measured_N=r['total_normal_N'],
                expected_volume_change_fraction=-.03,measured_volume_change_fraction=r['volume_change_fraction'])

def base_motion(name):
    # Test inputs only. Accelerations are effective loads in the local specimen frame.
    def drive(t,m):
        a=0.
        if name in ('walk','run'):
            freq,peak=(1.8,1.3) if name=='walk' else (3.1,4.2)
            a=peak*np.sin(t*freq*2*np.pi)*smooth(t/.13)*smooth((1.4-t)/.13)
            return np.array([.22*a,0.,a])
        if name=='jump':
            if .1<t<.3:a=-6.
            if .3<=t<.6:a=9.81
            if .6<=t<.7:a=-(.3*9.81-.2*6.)/.1
        if name=='stop':
            return np.array([12.0*float(.30<=t<.38),0.,0.])
        if name=='rotate':
            # Prescribed in-plane inertial field, no large-rotation constitutive claim.
            omega=3*np.sin(np.pi*t)**2 if t<1 else 0.
            alpha=3*np.pi*np.sin(2*np.pi*t) if t<1 else 0.
            x=m.x-np.array([-.18,.02,0.])
            return omega**2*x*[1.,1.,0.]-np.cross([0.,0.,alpha],x)
        if name=='bend':
            theta=.60*(smooth((t-.1)/.35)-smooth((t-.8)/.35))
            return 9.81*np.array([np.sin(theta),0.,1.-np.cos(theta)])
        return np.array([0.,0.,a])
    return drive

def target_metrics(rows):
    def at(t):return rows[round(t/rows[0]['t_s'])-1]
    a,b=at(.20),at(.70)
    require(a['total_normal_N']>b['total_normal_N']>0,'hold relaxation')
    require(abs(a['mean_z_mm']-b['mean_z_mm'])<1e-7,'hold depth')
    end=max(i for i,r in enumerate(rows) if r['total_normal_N']>1e-9)
    tail=rows[end+1:]
    require(max(np.diff([x['energy_J'] for x in tail]))<1.e-12,'free energy growth')
    require(rows[-1]['max_displacement_mm']<.001,'residual')
    settle=max(i for i,r in enumerate(rows) if r['max_displacement_mm']>.01 or r['max_speed_mm_s']>.10)+1
    require(settle<len(rows),'not settled')
    return dict(start_hold_N=a['total_normal_N'],end_hold_N=b['total_normal_N'],
       force_relaxation_fraction=1-b['total_normal_N']/a['total_normal_N'],
       mean_hold_z_mm=b['mean_z_mm'],last_contact_s=rows[end]['t_s'],first_free_s=tail[0]['t_s'],
       settled_from_release_s=rows[settle]['t_s']-.70,first_free_energy_J=tail[0]['energy_J'],
       free_energy_max_increase_J=max(0.,float(max(np.diff([x['energy_J'] for x in tail])))),
       peak_rebound_above_equilibrium_mm=max(0.,max(r['mean_z_mm'] for r in tail)),
       residual_mm=rows[-1]['max_displacement_mm'],peak_nodal_Pa=max(r['peak_nodal_Pa'] for r in rows),
       nominal_start_hold_Pa=a['mean_nominal_Pa'],nominal_end_hold_Pa=b['mean_nominal_Pa'])

def produce(out):
    out.mkdir(parents=True,exist_ok=True)
    info=dict(material=asdict(Specimen()),sample_size_m=[.04,.04,.02],scope='Synthetic clamped specimen in SI units',static= compression_check())
    perf={}
    traces={}
    for n,rate in [(4,120),(4,240),(4,480),(4,960),(6,240),(8,240),(12,240)]:
        k=f'n{n}_hz{rate}'
        print(k,flush=True)
        m=Patch(n,1/rate)
        res,rows,L,perf[k]=run_trace(m)
        traces[n,rate]=L
        info[k]=dict(**res,**target_metrics(rows))
        if (n,rate)==(4,240):
            with (out/'trace.csv').open('w',newline='') as stream:
                writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)
            rep,_,_,_=run_trace(m)
            require(res==rep,'replay')
            info['identical_replay']=True
            info['trace_sha256']=hashlib.sha256((out/'trace.csv').read_bytes()).hexdigest()
            save(out/'checkpoint.json',info)
    for (n,hz),L in traces.items():
        if n==4:
            T=traces[4,960][960//hz-1::960//hz]
            info[f'n{n}_hz{hz}']['time_reference_960Hz']=dict(zip(['max_mean_z_error_mm','max_force_error_N'],abs(T-L).max(0)[:2].tolist()))
        if hz==240:
            T=traces[12,240]
            info[f'n{n}_hz{hz}']['mesh_reference_n12']=dict(zip(['max_mean_z_error_mm','max_force_error_N'],abs(T-L).max(0)[:2].tolist()))
    info['loads']={}
    for name in ['rest','walk','run','jump','stop','rotate','bend','liner']:
        test=Patch(4,1/240,liner=1.75e6 if name=='liner' else 0.)
        r,_,_,perf[name]=run_trace(test,command=plate if name=='liner' else lambda t:.003,drive=base_motion(name))
        info['loads'][name]=r
        print(name,r['max_displacement_mm'],flush=True)
    require(info['loads']['rest']['max_displacement_mm']<1e-8,'stationary')
    require(info['loads']['liner']['max_liner_deflection_mm']>0,'liner did not engage')
    r,_,_,perf['long']=run_trace(Patch(4,1/240),duration=60.,detail=False)
    info['long']=r
    require(abs(r['final_mean_z_mm'])<1e-8 and r['final_energy_J']<1e-15,'long drift')
    save(out/'physics.json',info)
    perf.update(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
        peak_process_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,gpu='NOT_RUN')
    save(out/'cpu.json',perf)
    print(info['n4_hz240'])
if __name__=='__main__':
    produce(Path(sys.argv[1]))
