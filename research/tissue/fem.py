# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Independent passive small-strain tetrahedron fixture. SI units, no character data."""
from itertools import permutations
from dataclasses import dataclass
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
from scipy.linalg import solve, cho_factor, cho_solve

@dataclass(frozen=True)
class Specimen:
    E: float = 12000.0
    nu: float = .42
    rho: float = 1000.0
    branch: float = .55
    tau: float = .09
    viscous_s: float = .002

@dataclass(frozen=True)
class Observation:
    top_u: np.ndarray
    top_v: np.ndarray
    top_z: np.ndarray
    pressure_force: np.ndarray
    previous: np.ndarray
    flat_standard: bool
    h: float


def grid(n):
    if n < 2 or n%2:
        raise ValueError('positive even in-plane count required')
    m=n//2
    ids=np.arange((n+1)**2*(m+1)).reshape(n+1,n+1,m+1)
    x=np.indices(ids.shape).reshape(3,-1).T*(.04/n)
    origin=ids[:-1,:-1,:-1].ravel()
    step=np.array([ids[1,0,0],ids[0,1,0],1])
    t=np.vstack([origin[:,None]+np.r_[0,np.cumsum(p)] for p in permutations(step)])
    top=ids[:,:,-1].ravel()
    # Lump the two actual boundary triangles along the common 00 to 11 diagonal.
    area=np.zeros(ids.shape[:2])
    a=(.04/n)**2/6
    area[:-1,:-1]+=2*a
    area[1:,1:]+=2*a
    area[:-1,1:]+=a
    area[1:,:-1]+=a
    return x,t,top,area.ravel()

def assemble(x,t,s):
    if not (s.E>0 and 0<=s.nu<.5 and s.rho>0 and s.tau>0 and s.branch>=0 and s.viscous_s>=0):
        raise ValueError('invalid material')
    d=x[t[:,1:]]-x[t[:,0,None]]
    inv=np.linalg.inv(d)
    volume=np.abs(np.linalg.det(d))/6
    g=inv.transpose(0,2,1)
    g=np.concatenate((-g.sum(1,keepdims=True),g),axis=1)
    mu=s.E/(2*(1+s.nu))
    lam=s.E*s.nu/((1+s.nu)*(1-2*s.nu))
    kg=lam*np.einsum('eai,ebj->eaibj',g,g)+mu*np.einsum('eaj,ebi->eaibj',g,g)
    kg+=mu*np.einsum('eak,ebk,ij->eaibj',g,g,np.eye(3))
    dofs=(3*t[:,:,None]+np.arange(3)).reshape(-1,12)
    k=sparse.coo_matrix(((volume[:,None]*kg.reshape(-1,144)).ravel(),
             (np.repeat(dofs,12,axis=1).ravel(),np.tile(dofs,(1,12)).ravel())),
             shape=(x.size,x.size)).tocsc()
    mass=np.bincount(t.ravel(),weights=np.repeat(s.rho*volume/4,4),minlength=len(x))
    return k,mass,inv,volume

class Patch:
    """Clamped lower surface. Top contact with a moving platen or a compliant liner."""
    def geometry(self,n,s,rollers):
        x,t,top,area=grid(n)
        K,m,inv,vol=assemble(x,t,s)
        free=np.flatnonzero((x>0).ravel() if rollers else np.repeat(x[:,2]>0,3))
        return x,t,top,area,K,m,inv,vol,free

    def __init__(self,n,h,material=Specimen(),liner=0.,gravity=9.81,rollers=False,cache=True):
        if h<=0 or liner<0:raise ValueError('invalid step or boundary stiffness')
        s=material
        x,t,top,area,K,m,inv,vol,self.free=self.geometry(n,s,rollers)
        self.offset=x[top,2]-x[top,2].max()
        self.x,self.t,self.top,self.area=x,t,top,area
        self.vol,self.inv,self.full_mass,self.full_K=vol,inv,m,K
        # The convex parameter box uses the same vertex labels even for the curved arm.
        reference=grid(n)[0]
        self.param_inv=np.linalg.inv(reference[t[:,1:]]-reference[t[:,0,None]])
        self.interior=np.setdiff1d(np.arange(len(x)),top)
        self.h,self.s,self.gravity=h,s,gravity
        self.memo={} if cache else None
        self.rollers=rollers
        self.K=k=K[self.free,:][:,self.free].tocsc()
        self.mass=mass=np.repeat(m,3)[self.free]
        self.q=q=np.searchsorted(self.free,3*top+2)
        if not np.array_equal(self.free[q],3*top+2):raise ValueError('pinned contact')
        self.beta=beta=s.tau/(s.tau+h)
        self.lu=splu(sparse.diags(mass/h**2,format='csc')+(1+s.viscous_s/h+s.branch*beta)*k)
        self.soft=np.zeros(len(q)) if not liner else 1/(liner*area)
        B=np.zeros((len(mass),len(q)))
        B[q,np.arange(len(q))]=1
        self.response=self.lu.solve(B)
        self.G=self.response[q,:]+np.diag(self.soft)
        g=np.zeros_like(x)
        g[:,2]=-gravity
        self.weight=mass*g.ravel()[self.free]
        self.u0=splu(k).solve(self.weight)
        self.reset()

    def reset(self):
        self.u=self.u0.copy()
        self.z=self.u.copy()
        self.v=np.zeros_like(self.u)
        self.p=np.zeros(len(self.q))
        self.last_mask=self.p>0
        self.nn_status='off'
        self.substeps=0

    def expand(self,u):
        v=np.zeros(self.x.shape,dtype=float,order='C')
        v.ravel()[self.free]=u
        return v

    def injectivity_bound(self,u):
        y=self.x+self.expand(u)
        edge=y[self.t[:,1:]]-y[self.t[:,0,None]]
        perturb=self.param_inv@edge-np.eye(3)
        return float(np.sqrt(np.einsum('ijk,ijk->i',perturb,perturb).max()))

    def deformation(self):
        y=self.x+self.expand(self.u)
        return self.inv@(y[self.t[:,1:]]-y[self.t[:,0,None]])

    def energy(self):
        # Relative to static gravity equilibrium, add stored liner energy.
        a=self.u-self.u0
        b=self.u-self.z
        return .5*float((self.mass*self.v)@self.v + a@(self.K@a)
                  + self.s.branch*b@(self.K@b) + (self.soft*self.p)@self.p)

    def solve_faces(self,mask,d):
        p=np.zeros_like(d)
        if np.any(mask):
            if self.memo is None:
                p[mask]=solve(self.G[np.ix_(mask,mask)],d[mask],assume_a='pos',check_finite=False)
            else:
                key=mask.tobytes()
                if key not in self.memo:
                    if len(self.memo)>=32:self.memo.pop(next(iter(self.memo)))
                    self.memo[key]=cho_factor(self.G[np.ix_(mask,mask)],check_finite=False)
                p[mask]=cho_solve(self.memo[key],d[mask],check_finite=False)
        return p

    def valid(self,p,d):
        r=self.G@p-d
        return (np.all(np.isfinite(p)) and p.min()>=-1.e-10 and
                r.min()>=-1.e-11 and np.max(abs(p*r))<=1.e-12)

    def contact(self,d,start):
        mask=start.copy()
        for it in range(2*len(d)+4):
            p=self.solve_faces(mask,d)
            self.substeps+=1
            if self.valid(p,d):return np.maximum(0.,p)
            if np.any(p< -1.e-10):
                mask[p< -1.e-10]=False
            else:
                mask[(self.G@p-d)<-1.e-11]=True
        raise RuntimeError('contact failed to converge')

    def step(self,plate,acceleration=None,predictor=None):
        """Single backward Euler step. Prediction proposes active faces only."""
        h,s=self.h,self.s
        if not np.isfinite(plate) or plate < -.0015:raise ValueError('invalid plate')
        force=self.weight.copy()
        if acceleration is not None:
            field=np.broadcast_to(acceleration,self.x.shape)
            if not np.isfinite(field).all() or np.max(abs(field))>40:raise ValueError('invalid acceleration')
            force+=self.mass*field.ravel()[self.free]
        rhs=self.mass*(self.u/h+self.v)/h + force
        rhs+=self.K@(s.viscous_s/h*self.u+s.branch*self.beta*self.z)
        free=self.lu.solve(rhs)
        q=self.q
        d=free[q]+self.offset-plate
        self.substeps=0
        self.nn_status='off'
        p=None
        if predictor is not None:
            try:
                packet=Observation(self.u[q],self.v[q],self.z[q],self.p.copy(),
                    self.last_mask.copy(),type(self) is Patch and self.s==Specimen()
                    and not self.rollers and not self.soft.any() and self.gravity==9.81
                    and acceleration is None,h)
                proposed=np.asarray(predictor(packet,plate,d.copy()))
                if proposed.shape!=d.shape or proposed.dtype!=np.bool_:
                    raise ValueError('bad prediction')
                trial=self.solve_faces(proposed,d)
                self.substeps+=1
                if not self.valid(trial,d):raise ValueError('infeasible')
                p=np.maximum(0.,trial)
                self.nn_status='accepted'
            except Exception as err:
                # No external predictor can write the displacement or contact solution via its inputs.
                self.nn_status='fallback_'+str(err)[:24]
        if p is None:
            p=self.contact(d,self.last_mask)
        u=free-self.response@p
        if (not np.isfinite(u).all() or not self.valid(p,d)
                or np.max(u[q]+self.offset-plate-self.soft*p)>1.1e-11):
            raise RuntimeError('physical postcondition')
        self.v=(u-self.u)/h
        self.u=u
        self.z=self.beta*self.z+(1-self.beta)*u
        self.last_mask=p>1.e-10
        self.p=p

    def sensors(self,plate):
        p=self.p
        F=self.deformation()
        J=np.linalg.det(F)
        eps=.5*(F+F.transpose(0,2,1))-np.eye(3)
        dv=self.u-self.u0
        surf=self.top
        y=self.x[surf]+self.expand(self.u)[surf]
        load=float(p.sum())
        return dict(max_displacement_mm=float(np.max(np.linalg.norm(self.expand(dv),axis=1))*1000),
             mean_z_mm=float(np.average(dv[self.q],weights=self.area)*1000),
             total_normal_N=load,mean_nominal_Pa=load/self.area.sum(),peak_nodal_Pa=float(np.max(p/self.area)),
             contact_center_mm=(p@y*1000/load).tolist() if load>1e-10 else None,
             liner_deflection_mm=float(np.max(self.soft*p)*1000),
             penetration_mm=max(0.,float(np.max(self.u[self.q]+self.offset-plate-self.soft*p)*1000)),
             volume_change_fraction=float(np.average(J,weights=self.vol)-1),
             minimum_J=float(J.min()),maximum_J=float(J.max()),
             max_strain_norm=float(np.max(np.linalg.norm(eps,axis=(1,2)))),
             max_speed_mm_s=float(np.max(np.linalg.norm(self.expand(self.v),axis=1))*1000),
             energy_J=self.energy())
