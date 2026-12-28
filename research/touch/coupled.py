# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Local two-surface strip. All heights are along one common instrument axis in mm."""
import numpy as np
from pathlib import Path
import hashlib
from pad import fem, digest
from shear import Strip


class Coupled(Strip):
    """Conform bottom to a second measured boundary. No infinite plane fallback."""
    relaxation = .55
    def __init__(self, profile, hz=480, n=8, mu=.45, kt=1.2e7):
        bottom = np.asarray(profile['inner_mm'], float)
        top = np.asarray(profile['outer_mm'], float)
        valid = np.asarray(profile['valid'])
        m = len(top)-1
        if (m < n or m > 64 or m % n or bottom.shape != (m+1,m+1) or top.shape != bottom.shape
                or valid.shape != top.shape or valid.dtype != bool or not valid.all()
                or not np.isfinite(bottom).all() or not np.isfinite(top).all()
                or np.any(top <= bottom)):
            raise ValueError('incomplete or inverted surfaces')
        gap = np.subtract(profile['obstacle_mm'],top)*.001
        if gap.shape != top.shape or not np.isfinite(gap).all() or gap.min()<0:
            raise ValueError('obstacle')
        self.thickness = (top-bottom)*.001
        self.scale = m/64
        # The pinned Pad constructor indexes a 65-square array only at mesh nodes.
        # Map those indices exactly. Replace its temporary contact rule before any tick.
        a = np.rint(np.arange(65)*m/64).astype(int)
        aligned = {k:np.asarray(profile[k])[np.ix_(a,a)].tolist()
                   for k in ('outer_mm','obstacle_mm')}
        super().__init__(dict(profile,**aligned), hz, n, mu, kt)
        self.signature = digest([self.signature,profile,hashlib.sha256(Path(__file__).read_bytes()).hexdigest()])
        # Same triangle maps as AreaPad, on the original 62.5 micrometre lattice.
        a,b = np.indices(top.shape).reshape(2,-1)
        i = np.minimum(a*n//m,n-1)
        j = np.minimum(b*n//m,n-1)
        dx,dy = a*n/m-i,b*n/m-j
        start = i*(n+1)+j
        nodes = np.column_stack((start,start+1,start+n+1,start+n+2))
        w = np.column_stack((1-np.maximum(dx,dy),np.maximum(0.,dy-dx),
                             np.maximum(0.,dx-dy),np.minimum(dx,dy)))
        area = (.004/64)**2*np.where((a==0)|(a==m),.5,1.)*np.where((b==0)|(b==m),.5,1.)
        gap = gap.ravel()
        sel = self.sel = gap<=.00008
        if not sel.any():
            raise ValueError('no near field')
        self.rest = nodes[~sel],w[~sel],gap[~sel]
        H = self.H = np.zeros((sel.sum(),len(self.top)))
        H[np.arange(len(H))[:,None],nodes[sel]] = w[sel]
        self.local_gap = gap[sel]
        self.press_area = area[sel]
        self.soft = 1./(2e7*self.press_area)
        self.shear_soft = 1./(kt*self.press_area)
        self.G = H@self.response[self.q,:]@H.T+np.diag(self.soft)
        self.f,self.p = np.zeros((2,len(H)))
        self.last_mask = self.p>0
        self.last_energy = self.energy()

    def geometry(self, n, s, rollers):
        X,t,top,area = fem.grid(n)
        bottom = X[:,2] == 0.
        self.outer = X[t,2].mean(1) > .01
        x = X*.1
        x[:,:2] *= self.scale
        step = (len(self.thickness)-1)//n
        height = self.thickness[::step,::step].ravel()
        # Retain the old coordinate offset. The two zones share the midpoint interface.
        x[:,2] = (.002 + np.repeat(self.relief, n//2+1)
                  - (1.-X[:,2]/.02)*np.repeat(height, n//2+1))
        def determinants(v):
            return np.linalg.det(v[t[:,1:]]-v[t[:,0,None]])
        if not np.all(determinants(x)*determinants(X)>0):
            raise ValueError('invalid tetrahedron')
        order = np.r_[np.flatnonzero(self.outer),np.flatnonzero(~self.outer)]
        t = t[order]
        self.outer = self.outer[order]
        a = fem.assemble(x,t[self.outer],fem.Specimen(E=8500.,nu=.43,rho=960.))
        b = fem.assemble(x,t[~self.outer],fem.Specimen(E=18000.,nu=.4,rho=1040.))
        return (x,t,top,area*.01*self.scale**2,a[0]+b[0],a[1]+b[1],np.vstack([a[2],b[2]]),
                np.r_[a[3],b[3]],np.flatnonzero(np.repeat(~bottom,3)))
