# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Two sensing planes on a local material grid. Independent of the obstacle and contact law."""
from dataclasses import dataclass
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu


@dataclass(frozen=True)
class Packet:
    site: str
    step: int
    strain: np.ndarray


class Gauges:
    """Column means of compression and engineering shear. Sample from displacement only."""
    def __init__(self, pad, n=8):
        self.site = pad.site
        self.n = n
        m = n//2
        if len(pad.x) != (n+1)**2*(m+1):
            raise ValueError('unexpected material lattice')
        cell = pad.t.min(1)
        i,j,z = np.unravel_index(cell, (n+1,n+1,m+1))
        # Highest cell of each material. Surface zone first, deeper zone second.
        keep = (z==m-1)|(z==m//2-1)
        k = ((z[keep]<m//2)*n*n+i[keep]*n+j[keep]).astype(int)
        w = pad.vol[keep]
        vol = np.bincount(k,weights=w,minlength=2*n*n)
        if not (vol>0).all():
            raise ValueError('empty gauge')
        w = w/vol[k]
        g = pad.inv[keep]
        g = np.concatenate((-g.sum(2,keepdims=True),g),axis=2)*w[:,None,None]
        # -du_z/dz and du_x/dz + du_z/dx
        values = np.vstack((-g[:,2],g[:,2],g[:,0]))
        row = np.repeat(np.r_[2*k,2*k+1,2*k+1],4)
        node = 3*pad.t[keep]
        col = np.vstack((node+2,node,node+2)).ravel()
        self.B = coo_matrix((values.ravel(),(row,col)),shape=(4*n*n,pad.x.size)).tocsr()[:,pad.free]

    def sample(self,step,u):
        return Packet(self.site,step,(self.B@u).reshape(2,self.n,self.n,2))


class SpatialCalibration:
    """Precompute free pad response to unit normal and lateral nodal probes.
    No contact flags, traction, movement commands, obstacle map or probe history.
    """
    def __init__(self, pad, gauges, ridge=1.e-3):
        if pad.site!=gauges.site or not np.isfinite(ridge) or ridge<=0:
            raise ValueError('calibration')
        self.site = pad.site
        self.n = gauges.n
        self.hz = pad.hz
        self.beta = pad.s.tau/(pad.s.tau+pad.h)
        self.branch = pad.s.branch
        self.rate = pad.s.viscous_s/pad.h
        self.mm = (pad.x[pad.top,:2]-pad.x[pad.top,:2].mean(axis=0))*1000.
        columns = np.arange(len(pad.top))
        F = np.zeros((len(pad.free),2*len(columns)))
        F[np.searchsorted(pad.free,3*pad.top+2),columns] = -1.e-6
        F[np.searchsorted(pad.free,3*pad.top),len(columns)+columns] = 1.e-6
        B = gauges.B@splu(pad.K).solve(F)
        U,s,V = np.linalg.svd(B,full_matrices=False)
        self.decode = (V.T*(s/(s*s+(s[0]*ridge)**2)))@U.T
        self.shape = (2,self.n,self.n,2)


class Field:
    """Causal quasi-static load proxies from local strain. No inertial correction."""
    def __init__(self,cal):
        self.cal = cal
        self.i = 0
        self.reason = None
        self.last = np.zeros(cal.shape)
        self.z = np.zeros(cal.shape)

    def fail(self,reason):
        if not self.reason:
            self.reason=reason
        return None

    def read(self,packet):
        if self.reason:return None
        c=self.cal
        if type(packet) is not Packet:return self.fail('missing')
        if packet.site!=c.site or type(packet.step)!=int or packet.step!=self.i:
            return self.fail('routing')
        x=packet.strain
        if (type(x) is not np.ndarray or x.dtype.kind!='f' or x.shape!=c.shape
                or not np.isfinite(x).all() or np.max(abs(x))>1.):
            return self.fail('gauges')
        self.i+=1
        self.z=c.beta*self.z+(1.-c.beta)*x
        elastic=x+c.rate*(x-self.last)+c.branch*(x-self.z)
        self.last=x.copy()
        pressure,traction=(c.decode@elastic.ravel()).reshape(2,-1)
        n=float(pressure.sum())
        h=float(traction.sum())
        # Effective participating nodes. Not literal square millimetres.
        positive=np.maximum(0.,pressure)
        mass=float(positive.sum())
        q=positive/max(mass,1e-20)
        centre=q@c.mm
        width=float(q@np.sum((c.mm-centre)**2,axis=1))
        return dict(normal=n,lateral=h,spread=width,centre=centre,
                    participation=float(1./max(1e-20,q@q)) if mass>1e-20 else 0.,
                    distribution=pressure,local=elastic)
