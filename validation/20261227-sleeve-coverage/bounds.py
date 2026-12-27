# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""A local offset proposal and an oriented skin comparison, without model data.
Coordinates and offsets in metres. Input meshes use a common vertex index domain.
"""
from collections import Counter
from math import fsum, isfinite
from struct import pack, unpack

def triple(x):
    if len(x)!=3 or not all(map(isfinite,x)):
        raise ValueError("expected three finite values")
    return tuple(float(y)for y in x)

def local_position(point, previous_proposal, unit_axis, neighbours, cap_mm=.982):
    """Retract along one axis to limit the projected offset relative to all neighbours.
    The caller must independently validate the 3-D limit, clearance, shape and all contacts.
    """
    a,b,d=map(triple,(point,previous_proposal,unit_axis))
    if not 0<cap_mm<1 or abs(fsum(x*x for x in d)-1)>1e-10:
        raise ValueError("invalid cap or axis")
    def project(p,q):
        return 1000*fsum((x-y)*z for x,y,z in zip(triple(q),triple(p),d))
    here=project(a,b)
    need=max([0.]+[here-project(u,v)-cap_mm for u,v in neighbours])
    def single(x):return unpack('<f',pack('<f',x))[0]
    return tuple(single(x-round(need*z*.001*2**22)/2**22) for x,z in zip(b,d))

def rim(faces,n):
    arcs=Counter()
    for f in faces:
        if len(f)!=3 or len(set(f))!=3 or any(type(i) is not int or not 0<=i<n for i in f):
            raise ValueError('bad triangle')
        a,b,c=f
        arcs.update([(a,b),(b,c),(c,a)])
    if not arcs or max(arcs.values())!=1:
        raise ValueError("empty or repeated directed edge")
    return {e for e in arcs if e[::-1] not in arcs}

def signed_change_cm3(x,y,f,h):
    """Signed change for corresponding open patches with the exact same oriented rim.
    A signed sum can cancel and includes multiplicity in regions that self-intersect.
    """
    x,y=list(map(triple,x)),list(map(triple,y))
    f,h=list(f),list(h)
    a=rim(f,len(x))
    if len(x)!=len(y) or a!=rim(h,len(y)) or any(x[i]!=y[i] for e in a for i in e):
        raise ValueError("boundary mismatch")
    center=x[f[0][0]]
    def term(points,tri):
        (p,q,r),(s,t,u),(v,w,z)=[[a-b for a,b in zip(points[i],center)]for i in tri]
        return p*(t*z-u*w)+q*(u*v-s*z)+r*(s*w-t*v)
    return fsum([term(y,k)for k in h]+[-term(x,k)for k in f])*1e6/6
