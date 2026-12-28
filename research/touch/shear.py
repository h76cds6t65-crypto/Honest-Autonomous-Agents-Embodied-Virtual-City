# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""One-axis traction on a fixed relief. Local bench only. No resident or human model."""
import math, hashlib
from pathlib import Path
import numpy as np
from pad import AreaPad, digest

class Strip(AreaPad):
    """Normal platen plus an independently translated friction strip at the same height.
    X is the first grid axis. Stored extension follows stick, and yields in either direction.
    """
    def __init__(self,profile,hz=480,n=8,mu=.45,kt=1.2e7):
        if not math.isfinite(mu) or not 0<=mu<=1 or not math.isfinite(kt) or kt<=0:
            raise ValueError('material')
        super().__init__(profile,hz,n)
        self.mu=mu
        self.signature=digest([self.signature,mu,kt,hashlib.sha256(Path(__file__).read_bytes()).hexdigest()])
        self.tx=np.searchsorted(self.free,3*self.top)
        assert np.array_equal(self.free[self.tx],3*self.top)
        b=np.zeros((len(self.u),len(self.top)))
        b[self.tx,np.arange(len(self.top))]=1.
        self.R=self.lu.solve(b)
        self.shear_soft=1./(kt*self.press_area)
        self.f=np.zeros_like(self.p)
        self.xtravel=0.
        self.fast=self.shear_last=self.deep=0.
        # Volume means of engineering shear, du_x/dz + du_z/dx, for both strata.
        self.xmap=[]
        for mask in (self.outer,~self.outer):
            a=self.inv[mask,0,:]
            c=np.column_stack((-a.sum(1),a))*self.vol[mask,None]/self.vol[mask].sum()
            row=np.zeros(len(self.x))
            np.add.at(row,self.t[mask],c)
            self.xmap.append(row)
        self.xmap=np.array(self.xmap)

    def strain(self,U):
        return -self.carrier@U[:,0]+self.xmap@U[:,2]

    def energy(self):
        v=super().energy()
        return v+.5*float((self.shear_soft*self.f)@self.f) if hasattr(self,'f') else v

    def step(self,*args,**kwargs):
        raise NotImplementedError('use tick to enforce paired commands')

    def tick(self,step,travel_mm,strip_mm=0.):
        if type(step)!=int or step!=self.count:raise ValueError('out of order')
        if any(type(v) not in (int,float,np.float64) or not math.isfinite(v)
               for v in (travel_mm,strip_mm)) or not 0<=travel_mm<=.06 or abs(strip_mm)>.20:
            raise ValueError('stroke')
        d=travel_mm*.001
        x=strip_mm*.001
        delta=x-self.xtravel
        h,s,H=self.h,self.s,self.H
        rhs=self.mass*(self.u/h+self.v)/h+self.weight+self.K@(s.viscous_s/h*self.u+s.branch*self.beta*self.z)
        free=self.lu.solve(rhs)
        p,f=self.p,self.f
        # Backward Euler, simultaneous normal/shear iteration with cross compliance.
        # Store traction (equivalently spring extension), not the absolute belt coordinate.
        relax=getattr(self,"relaxation",1.)
        for it in range(100 if relax==1. else 250):
            u=free-self.response@(H.T@p)+self.R@(H.T@f)
            overlap=H@u[self.q]-self.local_gap+d
            pn=np.maximum(0.,overlap/self.soft)
            dx=delta-H@(u[self.tx]-self.u[self.tx])
            trial=self.shear_soft*self.f+dx
            fn=np.clip(trial/self.shear_soft,-self.mu*pn,self.mu*pn)
            err=float(max(np.max(abs(pn-p)*self.soft),np.max(abs(fn-f)*self.shear_soft)))
            if err<=1.e-14:break
            if relax==1.:p,f=pn,fn
            else:p,f=p+relax*(pn-p),f+relax*(fn-f)
        else:raise RuntimeError('coupled contact did not converge')
        if not np.isfinite(u).all():raise RuntimeError('nonfinite displacement')
        nodes,w,g=self.rest
        if len(g) and np.max((u[self.q][nodes]*w).sum(1)-g+d)>1e-11:
            raise RuntimeError('contact escaped quadrature set')
        # Return-map displacement is mechanical reference data, never a sensor input.
        plastic=trial-self.shear_soft*f
        work=float(p.sum()*(d-self.approach)+f.sum()*delta)
        heat=float(f@plastic)
        cone=float(np.max(np.maximum(abs(f)-self.mu*p,0.)))
        if heat< -1.e-16 or cone>1.e-13:raise RuntimeError('friction bound')
        self.v=(u-self.u)/h
        self.u=u
        self.z=self.beta*self.z+(1-self.beta)*u
        self.p,self.f=p,f
        self.last_mask=p>1.e-10
        E=self.energy()
        excess=E-self.last_energy+heat-work
        if excess>1.e-14:raise RuntimeError(('passivity',step,excess))
        self.history+=work
        self.approach,self.xtravel=d,x
        self.last_energy=E
        U=self.expand(u)
        outer,inner=map(float,self.carrier@U[:,2])
        gx,gi=map(float,self.strain(U))
        slow=-math.expm1(-h/.055)
        fast=-math.expm1(-h/.012)
        self.slow+=slow*(max(0.,inner)-self.slow)
        self.transient+=fast*((outer-self.last_input)/h-self.transient)
        self.fast+=fast*((gx-self.shear_last)/h-self.fast)
        self.deep+=slow*(gi-self.deep)
        self.last_input,self.shear_last=outer,gx
        self.count+=1
        force=float(p.sum())
        fraction=float(p[abs(plastic)>1.e-11].sum()/force) if force>1.e-10 else 0.
        slip=float(p@abs(plastic)/force) if force>1.e-10 else 0.
        return dict(step=step,time_s=self.count*h,site=self.site,legacy_id=self.receptor,
            source='local_strip',signal_kind='strain_proxy',stroke_mm=travel_mm,strip_mm=strip_mm,
            active=bool(self.last_mask.any()),normal_N=force,shear_N=float(f.sum()),
            nominal_area_mm2=float(self.press_area[self.last_mask].sum())*1.e6,
            outer_strain=outer,inner_strain=inner,sustained=self.slow,change_per_s=self.transient,
            gamma_outer=gx,gamma_inner=gi,shear_rate_per_s=self.fast,deep_shear=self.deep,
            slip_load_fraction=fraction,weighted_abs_slip_mm=slip*1000,
            work_J=work,friction_J=heat,energy_J=E,excess_J=excess,
            cone_error_N=cone,solver_error_m=err,iterations=it+1,
            measured_pressure_Pa=None,temperature_K=None,biological_signal=None)

    def snapshot(self):
        z=super().snapshot()['data']
        z['strip']=[self.xtravel,self.fast,self.shear_last,self.deep,self.f.tolist()]
        return dict(data=z,check=digest(z))

    def resume(self,snapshot):
        data=snapshot['data']
        if self.count or snapshot['check']!=digest(data) or self.signature!=data['identity']:
            raise ValueError('strip checkpoint')
        x,rate,last,deep,f=data['strip']
        f=np.array(f)
        if f.shape!=self.f.shape or not np.isfinite(f).all() or np.any(abs(f)>self.mu*np.array(data['vectors']['p'])+1e-13):
            raise ValueError('invalid traction')
        self.f=f
        self.xtravel,self.fast,self.shear_last,self.deep=x,rate,last,deep
        super().resume(snapshot)
