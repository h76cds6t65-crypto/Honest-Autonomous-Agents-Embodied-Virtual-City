# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Fixed synthetic press. Track peak and impulse separately across time grids."""
from pathlib import Path
import sys
import numpy as np
from experiment import Patch,plate,save,require

HZ=7680
RATES=(120,240,480,960,1920)
def predict_start(test):
    surface=float((test.u0[test.q]+test.offset).max())
    lo,hi=.1,.2
    require(plate(lo)>surface>plate(hi),'no onset')
    for i in range(48):
        t=(lo+hi)*.5
        if plate(t)>surface:lo=t
        else:hi=t
    return hi

def trajectory(hz,liner,local):
    coarse=Patch(4,1/hz,liner=liner)
    fine=Patch(4,1/HZ,liner=liner) if local else coarse
    begin=predict_start(coarse)
    # Round outwards to common 120 Hz bin boundaries. No fitting to measured force.
    i0=int(begin*120)*(hz//120)
    i1=i0+2*(hz//120)
    stride=HZ//hz
    impulses=[]
    forces=[]
    prev=coarse
    for i in range(hz):
        model=fine if local and i0<=i<i1 else coarse
        if model is not prev:
            for field in ('u','v','z','p','last_mask'):
                setattr(model,field,getattr(prev,field).copy())
            require(abs(prev.energy()-model.energy())<1e-12,'energy discontinuity')
            prev=model
        n=stride if model is fine and local else 1
        block=0.
        for j in range(1,n+1):
            model.step(plate((i*n+j)/(hz*n)))
            block+=float(model.p.sum())/(hz*n)
        impulses.append(block)
        forces.append(float(model.p.sum()))
    return np.array(impulses),np.array(forces),begin

def study(folder):
    out={}
    for name,liner in [('plate',0.),('liner',1.75e6)]:
        refs={r:trajectory(r,liner,False) for r in (HZ,2*HZ)}
        start=refs[HZ][2]
        rows=[]
        for hz in RATES:
            row={'Hz':hz}
            for label,mode in [('uniform',False),('refined',True)]:
                impulses,forces,_=trajectory(hz,liner,mode)
                row[label]={}
                for refhz,(ref,force,_) in refs.items():
                    ratio=refhz//hz
                    baseline=ref.reshape(hz,ratio).sum(axis=1)
                    row[label][str(refhz)]=dict(max_cumulative_error_Ns=float(abs(np.cumsum(impulses-baseline)).max()),
                        max_bin_impulse_error_Ns=float(abs((impulses-baseline).reshape(-1,hz//120).sum(axis=1)).max()),
                        max_point_error_N=float(abs(forces-force[ratio-1::ratio]).max()),
                        solves=hz+int(mode)*2*((HZ-hz)//120))
            rows.append(row)
        metrics={}
        for r in map(str,refs):
            metrics[r]=dict(improved_impulse=sum(z['refined'][r]['max_cumulative_error_Ns']<z['uniform'][r]['max_cumulative_error_Ns'] for z in rows),
                pointwise_monotone=bool(np.all(np.diff([z['refined'][r]['max_point_error_N'] for z in rows])<=0)))
        out[name]=dict(onset_s=start,local_Hz=HZ,rows=rows,comparison=metrics)
        print(name,start,metrics,[round(z['refined']['15360']['max_point_error_N'],6) for z in rows])
    save(folder/'onset.json',out)
if __name__=='__main__':study(Path(sys.argv[1]))
