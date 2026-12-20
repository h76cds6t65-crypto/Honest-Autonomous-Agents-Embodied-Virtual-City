# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Keep pointwise force discrepancies. Measure impulse error on a shared time axis as well."""
import numpy as np
from pathlib import Path
import sys
from experiment import Patch, plate, save, require

def metrics(rate,liner):
    p=Patch(4,1/rate,liner=liner)
    vals=[]
    for i in range(1,rate+1):
        p.step(plate(i/rate))
        vals.append(p.p.sum())
    f=np.array(vals)
    require((f>=0).all() and f.max()>0,'force sign')
    return f

def study(output):
    out={}
    for stiffness in [0.,1.75e6]:
        ref=3840
        modes={}
        fine=metrics(ref,stiffness)
        for rate in [120,240,480,960,1920]:
            coarse=metrics(rate,stiffness)
            block=fine.reshape(-1,ref//rate)
            point=abs(coarse-block[:,-1])
            # Every force comes from the impulse over the preceding time step.
            window=abs(coarse.reshape(120,-1).mean(1)-fine.reshape(120,-1).mean(1))
            impulse=abs(np.cumsum(coarse-block.mean(1))/rate)
            modes[rate]=dict(max_point_force_difference_N=point.max(),time_at_max_s=(int(np.argmax(point))+1)/rate,
                max_force_difference_common_120Hz_bins_N=window.max(),
                max_cumulative_impulse_difference_Ns=impulse.max(),total_impulse_Ns=np.sum(coarse)/rate)
        out['plate' if not stiffness else 'liner']=dict(rate_reference=ref,liner_N_per_m3=stiffness,trials=modes,
            monotone_pointwise=bool(np.all(np.diff([r['max_point_force_difference_N'] for r in modes.values()])<=0)),
            monotone_impulse=bool(np.all(np.diff([r['max_cumulative_impulse_difference_Ns'] for r in modes.values()])<=0)))
    save(output/'impact.json',out)
    for k,v in out.items():
        print(k, [(round(r['max_point_force_difference_N'],6),round(r['max_force_difference_common_120Hz_bins_N'],6),round(r['max_cumulative_impulse_difference_Ns'],8)) for r in v['trials'].values()])

if __name__=='__main__':study(Path(sys.argv[1]))
