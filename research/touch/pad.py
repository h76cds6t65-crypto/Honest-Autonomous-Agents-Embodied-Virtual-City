# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Small, local two-layer contact experiment. No resident runtime or biological fit."""
import sys, hashlib, json, math
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tissue'))
import fem

FEM_SHA='91f9a2c40de997dbe55c8ee9dd415e1f9b8e6b3ebd5aae1c3aa492b7c1c70e6d'
if hashlib.sha256(Path(fem.__file__).read_bytes()).hexdigest()!=FEM_SHA:
    raise RuntimeError('expected pinned tissue/fem.py')

def digest(o):
    return hashlib.sha256(json.dumps(o,sort_keys=True,allow_nan=False).encode()).hexdigest()

class Pad(fem.Patch):
    """4 mm square, 1 mm outer and 1 mm inner proxy along a fixed local axis.
    Contact imposes nodal heights along this axis only, no sliding or shear.
    """
    def __init__(self,profile,hz=480,n=8):
        if type(hz)!=int or hz<120 or hz%60 or n not in (4,8,16):
            raise ValueError('sampling')
        self.site=profile['site']
        self.receptor=profile['receptor']
        if not self.site or type(self.receptor)!=int:raise ValueError('address')
        self.hz=hz
        self.signature=digest([profile,hz,n,FEM_SHA,hashlib.sha256(Path(__file__).read_bytes()).hexdigest()])
        def field(key):
            q=np.asarray(profile[key],float)
            if q.shape!=(65,65)or not np.isfinite(q).all():raise ValueError(key)
            return q[::64//n,::64//n].ravel()*.001
        self.relief=field('outer_mm')
        self.gaps=field('obstacle_mm')-self.relief
        if min(self.gaps)<0:raise ValueError('initial penetration')
        super().__init__(n,1/hz,gravity=0.)
        self.offset=-self.gaps
        # Concentrations resolved in material coordinates. Both strata share interface nodes.
        self.maps=[]
        for mask in [self.outer,~self.outer]:
            idx=self.t[mask]
            row=np.zeros(len(self.x))
            a=self.inv[mask,2,:]
            coeff=np.column_stack((-a.sum(1),a))*self.vol[mask,None]/self.vol[mask].sum()
            np.add.at(row,idx,-coeff)
            self.maps.append(row)
        self.carrier=np.array(self.maps)
        self.count=0
        self.press_area=self.area
        self.slow=self.transient=self.last_input=self.approach=0.
        self.history=0.
        self.last_energy=self.energy()

    def geometry(self,n,s,rollers):
        X,t,top,area=fem.grid(n)
        bottom=X[:,2]==0.
        self.outer=X[t,2].mean(1)>.01
        # Elevate every column by the measured skin relief, preserving vertical thickness.
        x=X*.1
        x[:,2]+=np.repeat(self.relief,n//2+1)
        order=np.r_[np.flatnonzero(self.outer),np.flatnonzero(~self.outer)]
        t=t[order]
        self.outer=self.outer[order]
        a=fem.assemble(x,t[self.outer],fem.Specimen(E=8500.,nu=.43,rho=960.))
        b=fem.assemble(x,t[~self.outer],fem.Specimen(E=18000.,nu=.4,rho=1040.))
        return x,t,top,area*.01,a[0]+b[0],a[1]+b[1],np.vstack([a[2],b[2]]),np.r_[a[3],b[3]],np.flatnonzero(np.repeat(~bottom,3))

    def reset(self):
        if hasattr(self,'count'):
            raise RuntimeError('create a fresh pad to clear both the mechanical and sensory state')
        super().reset()

    def tick(self,step,travel_mm):
        if type(step)!=int or step!=self.count:raise ValueError('order')
        if type(travel_mm) not in (int,float,np.float64) or not math.isfinite(travel_mm) or not 0<=travel_mm<=.15:raise ValueError('stroke')
        d=travel_mm*.001
        self.step(-d)
        u=self.expand(self.u)[:,2]
        outer,inner=(float(q) for q in self.carrier@u)
        # Keep raw signed strains. The paired signals are engineering filters.
        current=max(0.,inner)
        self.slow+=-math.expm1(-self.h/.055)*(current-self.slow)
        self.transient+=-math.expm1(-self.h/.012)*((outer-self.last_input)/self.h-self.transient)
        self.last_input=outer
        force=float(self.p.sum())
        balance=self.energy()
        supplied=force*(d-self.approach)
        excess=balance-self.last_energy-supplied
        if excess>1e-10:raise ValueError(('energy',step,excess))
        self.last_energy=balance
        self.history+=supplied
        self.approach=d
        self.count+=1
        ids=self.p>1e-10
        active=bool(ids.any())
        return dict(step=step,time_s=self.count*self.h,site=self.site,legacy_id=self.receptor,
                    stroke_mm=travel_mm,active=active,normal_N=force,
                    peak_nodal_Pa=float(np.max(self.p/self.press_area)),
                    support_samples=int(ids.sum()),nominal_area_mm2=float(self.press_area[ids].sum())*1e6,outer_strain=outer,inner_strain=inner,
                    sustained=self.slow,change_per_s=self.transient,
                    energy_J=balance,excess_J=excess,penetration_mm=self.violation(u[self.top],d),
                    biological_signal=None,measured_pressure_Pa=None,temperature_K=None)

    def violation(self,u,d):return max(0.,float((u-self.gaps+d).max()))*1e3

    def snapshot(self):
        names=('u','z','v','p','last_mask')
        data=dict(identity=self.signature,vectors={k:getattr(self,k).tolist()for k in names},
                  scalars=[self.count,self.slow,self.transient,self.last_input,self.approach,self.history,self.last_energy])
        return dict(data=data,check=digest(data))

    def resume(self,snapshot):
        data=snapshot['data']
        if snapshot['check']!=digest(data) or self.signature!=data['identity'] or self.count:
            raise ValueError('checkpoint')
        (self.count,self.slow,self.transient,self.last_input,self.approach,self.history,self.last_energy)=data['scalars']
        for name in ('u','z','v','p','last_mask'):
            v=np.array(data['vectors'][name])
            if v.shape!=getattr(self,name).shape or v.dtype!=getattr(self,name).dtype:raise ValueError('size')
            setattr(self,name,v)
        if abs(self.energy()-self.last_energy)>1.e-14:raise ValueError('stored energy')

class Stop:
    """Separate bench actuator. It receives only ordered addressed filtered samples."""
    def __init__(self,site,threshold=.00003):
        if not site or not math.isfinite(threshold) or threshold<=0:raise ValueError('stop configuration')
        self.site=site
        self.threshold=threshold
        self.next=0
        self.trip=None
    def observe(self,site,step,signal):
        if site!=self.site or step!=self.next or not math.isfinite(signal) or signal<0:
            raise ValueError('invalid sample')
        if self.trip is None and signal>=self.threshold:self.trip=step
        self.next+=1

class AreaPad(Pad):
    """Frictionless local vertical contact with a finite surface compliance.
    Projected trapezoid quadrature maps through piecewise-linear triangle shapes.
    Inactive samples are checked a posteriori at every step, never silently dropped.
    """
    def __init__(self,profile,hz=480,n=8,resolution=64,stiffness=2.e7):
        if resolution not in (4,8,16,32,64) or not math.isfinite(stiffness) or stiffness<=0:
            raise ValueError('boundary')
        super().__init__(profile,hz,n)
        self.signature=digest([self.signature,resolution,stiffness,'area'])
        m=resolution
        gap=np.subtract(profile['obstacle_mm'],profile['outer_mm'])[::64//m,::64//m].ravel()*.001
        if gap.min()<0:raise ValueError('initial penetration')
        a,b=np.indices((m+1,m+1)).reshape(2,-1)
        # 00 -> 11 diagonal. Triangle interpolation and transpose conserve virtual work.
        i=np.minimum(a*n//m,n-1);j=np.minimum(b*n//m,n-1)
        dx=a*n/m-i;dy=b*n/m-j
        start=i*(n+1)+j
        vertices=np.column_stack((start,start+1,start+n+1,start+n+2))
        weights=np.column_stack((1.-np.maximum(dx,dy),np.maximum(0.,dy-dx),np.maximum(0.,dx-dy),np.minimum(dx,dy)))
        area=(.004/m)**2*np.where((a==0)|(a==m),.5,1.)*np.where((b==0)|(b==m),.5,1.)
        self.sel=gap<=.00008
        if not np.any(self.sel):self.sel[np.argmin(gap)]=True
        self.rest=(vertices[~self.sel],weights[~self.sel],gap[~self.sel])
        H=np.zeros((self.sel.sum(),len(self.top)))
        H[np.arange(len(H))[:,None],vertices[self.sel]]=weights[self.sel]
        assert np.max(abs(H.sum(1)-1))<1e-12
        self.H=H
        self.press_area=area[self.sel]
        self.soft=1/(stiffness*self.press_area)
        self.local_gap=gap[self.sel]
        self.G=H@self.G@H.T+np.diag(self.soft)
        self.p=np.zeros(len(H));self.last_mask=self.p>0

    def step(self,plate):
        if not np.isfinite(plate) or plate<-.00006:raise ValueError('area stroke')
        # Same implicit update as tissue/fem.py. Only the contact operator changes.
        h,s=self.h,self.s
        rhs=self.mass*(self.u/h+self.v)/h+self.weight+self.K@(s.viscous_s/h*self.u+s.branch*self.beta*self.z)
        free=self.lu.solve(rhs)
        d=self.H@free[self.q]-self.local_gap-plate
        self.substeps=0
        p=self.contact(d,self.last_mask)
        u=free-self.response@(self.H.T@p)
        if not self.valid(p,d) or not np.isfinite(u).all():raise RuntimeError('complementarity')
        nodes,w,g=self.rest
        if len(g) and np.max((u[self.q][nodes]*w).sum(1)-g-plate)>1e-11:
            raise RuntimeError('contact escaped quadrature set')
        self.v=(u-self.u)/h
        self.u=u
        self.z=self.beta*self.z+(1-self.beta)*u
        self.p=p
        self.last_mask=p>1.e-10

    def violation(self,u,d):
        return max(0.,float((self.H@u-self.local_gap+d-self.soft*self.p).max()))*1000

    def sensors(self,plate):
        raise NotImplementedError('use tick for the surface integration rule')
