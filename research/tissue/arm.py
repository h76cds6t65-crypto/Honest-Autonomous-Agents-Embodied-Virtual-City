# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Synthetic adult-scale upper-arm sector on a prescribed core. No resident geometry."""
import sys
from pathlib import Path
from dataclasses import replace
import numpy as np
from fem import Patch,grid,assemble,Specimen
from experiment import run_trace,base_motion,plate,require,save

class ArmSector(Patch):
    def geometry(self,n,s,rollers):
        if rollers or n%4:raise ValueError('requires clamped core and an even radial layer count')
        x,t,top,_=grid(n)
        free=np.flatnonzero(np.repeat(x[:,2]>0,3))
        inside=x[t,2].mean(axis=1)<.01
        # Radius 30 to 50 mm, axial extent 40 mm, arc 0.8 rad.
        phi=(x[:,0]-.02)/.05
        radius=x[:,2]+.03
        x=np.column_stack([radius*np.sin(phi),x[:,1]-.02,radius*np.cos(phi)])
        inner=replace(s,E=18000.,nu=.40,rho=1040.)
        outer=replace(s,E=8500.,nu=.43,rho=960.)
        self.layers=[inner,outer]
        ti,to=t[inside],t[~inside]
        K,m,inv,vol=assemble(x,ti,inner)
        k,b,j,w=assemble(x,to,outer)
        projected=np.diff(x[top,0].reshape(n+1,n+1)[:,0])*.04/n/6
        area=np.zeros((n+1,n+1))
        for dx,dy,weight in [(0,0,2),(1,1,2),(0,1,1),(1,0,1)]:
            area[dx:dx+n,dy:dy+n]+=weight*projected[:,None]
        return x,np.vstack([ti,to]),top,area.ravel(),K+k,m+b,np.vstack([inv,j]),np.r_[vol,w],free

def run(out):
    d={}
    for liner in (0.,1.75e6):
        m=ArmSector(8,1/240,liner=liner)
        res,rows,_,_=run_trace(m,command=lambda t:plate(t,depth=.00045))
        a=rows[47]
        require(a['total_normal_N']>rows[167]['total_normal_N']>0,'arm relaxation')
        require(rows[-1]['max_displacement_mm']<.001,'arm residual')
        require(np.all(m.expand(m.u)[np.arange(len(m.x))%5==0]==0),'attachment')
        res.update(sample_at_hold=a,residual_mm=rows[-1]['max_displacement_mm'],
            end_hold_N=rows[167]['total_normal_N'],layers=[vars(s) for s in m.layers])
        d['liner' if liner else 'platen']=res
    for name in ['walk','run','jump','stop','rotate','bend']:
        m=ArmSector(4,1/240)
        r,_,_,_=run_trace(m,command=lambda t:.003,drive=base_motion(name))
        d[name]=r
    save(out/'arm.json',d)
    print('pressure',d['platen']['sample_at_hold']['total_normal_N'],d['platen']['end_hold_N'])
if __name__=='__main__':run(Path(sys.argv[1]))
