"""Parametric tissue construction in Q-local millimetres. Produce one component per invocation."""
from pathlib import Path
from zipfile import ZipFile
import sys,json
import numpy as np
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V.parent/'v04/src'))
from design_parts import curve,rings,wall,ellipsoid,vtk_surface
from voxel_repair import envelope
IDS='B10 G09 H03 H05 H07 H08'.split()
def unit(x):return x/np.linalg.norm(x)
def solid(c,rx,ry=None,sides=16):
    c=np.array(c);n=len(c);rx=np.broadcast_to(rx,n);ry=rx if ry is None else np.broadcast_to(ry,n)
    v=rings(c,rx,ry,sides).reshape(-1,3);j=np.arange(sides);k=(j+1)%sides
    a=(np.arange(n-1)[:,None]*sides+j).ravel();b=(np.arange(n-1)[:,None]*sides+k).ravel();last=(n-1)*sides
    f=np.vstack([np.c_[a,b,b+sides],np.c_[a,b+sides,a+sides],np.c_[j*0+len(v),k,j],np.c_[j*0+len(v)+1,j+last,k+last]])
    return np.vstack([v,c[0],c[-1]]),f
def merge(pairs):
    v=[];f=[];offset=0
    for a,b in pairs:v.append(a);f.append(b+offset);offset+=len(a)
    return np.vstack(v),np.vstack(f)
class Tissue:
    def __init__(self,k,d):
        self.k=k;self.d=d;self.ar={};self.info=dict(id=k,objects=[],routes={},ports={},attachments=[])
    def add(self,n,mesh,color,layer='working',peak=None,seat=None,source='Q49 original geometry'):
        v,f=mesh;v=np.array(v,float);f=np.array(f,np.int32);p=v-v.mean(0)
        if np.einsum('ij,ij->i',p[f[:,0]],np.cross(p[f[:,1]],p[f[:,2]])).sum()<0:f=f[:,::-1]
        self.ar['v'+n]=v;self.ar['f'+n]=f
        if peak is not None:self.ar['p'+n]=peak(v)
        if seat is not None:self.ar['s'+n]=seat(v)
        self.info['objects'].append(dict(name=n,layer=layer,color=color,source=source))
    def route(self,n,c,owner,r,a,b):self.info['routes'][n]=dict(points=np.round(c,7).tolist(),owner=owner,radius=r,a=a,b=b)
    def save(self):
        np.savez_compressed(self.d/(self.k+'.npz'),**self.ar);(self.d/(self.k+'.json')).write_text(json.dumps(self.info,ensure_ascii=False))
class Field:
    def __init__(self,lo,hi,p):
        self.lo=np.array(lo);self.p=p;self.axes=[np.arange(a,b+p,p,dtype='f4') for a,b in zip(lo,hi)];self.size=tuple(map(len,self.axes))
    def pipes(self,lines,pad):
        out=np.full(self.size,100.,'f4')
        for c,r in lines:
            for a,b in zip(c,c[1:]):
                d=b-a;den=d@d
                if den<1e-12:continue
                low=np.maximum(0,np.floor((np.minimum(a,b)-r-pad-self.lo)/self.p).astype(int));high=np.minimum(self.size,np.ceil((np.maximum(a,b)+r+pad-self.lo)/self.p).astype(int)+1)
                s=tuple(slice(i,j) for i,j in zip(low,high));dd=[x-y for x,y in zip(np.ix_(*[ax[sl] for ax,sl in zip(self.axes,s)]),a)]
                t=np.clip(sum(x*y for x,y in zip(dd,d))/den,0,1);val=np.sqrt(sum((x-t*y)**2 for x,y in zip(dd,d)))-r;np.minimum(out[s],val,out=out[s])
        return out
    def surface(self,s):return vtk_surface(s,self.lo,self.p,.58)
def network(C,name,edges,ends,pitch,thick,color):
    outer=[];inner=[];pts=[]
    for n,a,b,c,r in edges:
        c=np.array(c,float);ci=c.copy();outer.append((c,r+thick))
        for node,i,j in [(a,0,1),(b,-1,-2)]:
            if node in ends:
                ext=c[i]+unit(c[i]-c[j])*(r+thick)*2.1;ci=np.vstack([ext,ci]) if i==0 else np.vstack([ci,ext])
                C.info['ports'][node]=dict(point=c[i].tolist(),outside=ext.tolist(),owner=name)
        inner.append((ci,r));pts.extend(ci);C.route(n,c,name,r,a,b)
    v=np.array(pts);m=max(e[-1] for e in edges)+thick+3*pitch;F=Field(v.min(0)-m,v.max(0)+m,pitch)
    C.add(name,F.surface(np.maximum(F.pipes(outer,thick+3*pitch),-F.pipes(inner,thick+3*pitch))),color)
def bed(C):
    es=[];ys=np.linspace(-1.45,1.45,7)
    for i,y in enumerate(ys):
        t=np.linspace(0,1,33);c=np.c_[-2.13+4.26*t,y+.089*np.sin(2*np.pi*t)*np.sin(np.pi*t),.19*np.sin(2*np.pi*t+i*.68)*np.sin(np.pi*t)]
        es.append(('exchange_'+str(i),'a'+str(i),'v'+str(i),c,.075));C.add('Cuff_'+str(i),wall(c[3:6],.146,.146,.035,20),[.69,.40,.18],'detail')
        if i:
            for x,q,r in [(-2.13,'a',.145),(2.13,'v',.168)]:es.append((q+'_rail_'+str(i),q+str(i-1),q+str(i),np.array([[x,ys[i-1],0],[x,y,0]]),r))
    es.extend([('feed','arteriole','a3',np.array([[-3.12,0,0],[-2.13,0,0]]),.155),('drain','v3','venule',np.array([[2.13,0,0],[3.12,0,0]]),.185)])
    network(C,'Microvessel_wall',es,{'arteriole','venule'},.027,.065,[.61,.15,.17])
def sweat(C):
    skin=json.loads((C.d/'skin.json').read_text());R=skin['rest'];tip=np.array(R['local_mm']);out=unit(np.array(R['outward']));u=unit(np.cross(out,[0,0,1]));v=np.cross(out,u)
    def place(s):return tip+np.outer(s[:,0],u)+np.outer(s[:,1],v)+np.outer(s[:,2],out)
    target=skin['sit'];b=unit(np.array(target['outward']));axis=np.cross(out,b);K=np.cross(np.tile(axis,(3,1)),np.eye(3)).T;rot=np.eye(3)+K+K@K/(1+out@b)
    def pose(v):return (v-tip)@rot.T+np.array(target['local_mm'])
    t=np.linspace(0,1,170);a=2*np.pi*3.25*t;q=np.c_[.54*np.cos(a),.54*np.sin(a),-3.38+1.58*t]
    t=np.linspace(0,1,74);theta=a[-1]+2*np.pi*1.08*t;rad=.54*(1-t)**1.26
    c=place(np.vstack([q,np.c_[rad*np.cos(theta),rad*np.sin(theta),q[-1,2]*(1-t)][1:]]));r=np.r_[np.full(len(q),.087),np.linspace(.087,.06,len(t)-1)]
    s=20;vx,f=wall(c,r,r,.048,s);j=np.arange(s);k=(j+1)%s;nn=len(c)*s;d=unit(c[1]-c[0]);vx[:s]-=d*.045
    f=np.vstack([f[:-4*s],f[-2*s:],np.c_[j*0+len(vx),k,j],np.c_[j*0+len(vx)+1,j+nn,k+nn]])
    C.add('Coil_to_surface_pore',(np.vstack([vx,c[0]-d*.051,c[0]+d*.018]),f),[.57,.25,.28],seat=pose)
    C.route('secretion_to_pore',c[2:],'Coil_to_surface_pore',.060,'fundus','pore');C.info['ports']['pore']=dict(point=tip.tolist(),outside=(tip+.35*out).tolist(),owner='Coil_to_surface_pore')
    C.info['skin']=R;C.info['pore_ring']=vx[(len(c)-1)*s:len(c)*s].tolist()
    coil=c[:len(q)];rr=rings(coil,np.full(len(q),.136),np.full(len(q),.136),24)
    for i in range(3):
        j=(i*8+np.floor(np.linspace(0,15,len(q))).astype(int))%24
        C.add('Myoepithelial_strip_'+str(i+1),solid(rr[np.arange(len(q)),j],.019,sides=8),[.77,.48,.28],'detail',seat=pose)
def lymph(C):
    es=[];hil=np.array([2.,0,0])
    for i,z in enumerate([3.,0.,-3.]):
        a=np.array([-2.7+.045*abs(z),0,z]);st=a+[-1.7,(i-1)*.16,.26*(1-i)]
        es.append(('afferent_'+str(i),'in'+str(i),'s'+str(i),curve([st,(a+st)/2+[0,-.15,0],a],14),.24))
        es.append(('medullary_'+str(i),'s'+str(i),'hilum',curve([a,[-1.6,.15*(-1)**i,z*.83],[-.6,(i-1)*.21,z*.52],[.63,.12*(1-i),z*.28],hil],22),.26))
    for i,z in enumerate([1.5,-1.5]):es.append(('subcapsular_'+str(i),'s'+str(i),'s'+str(i+1),curve([es[2*i][3][-1],[-3.,0,z],es[2*i+2][3][-1]],16),.25))
    es.append(('efferent','hilum','out',curve([hil,[2.85,0,-.08],[4.58,-.25,-.3]],20),.37))
    network(C,'Lymph_sinuses',es,{'in0','in1','in2','out'},.096,.21,[.19,.53,.44])
    F=Field([-5.,-3.,-6.],[5.,3.,6.],.103);X,Y,Z=np.ix_(*F.axes)
    sh=np.sqrt(((X+.72*np.exp(-(Z/1.7)**2))/3.52)**2+(Y/2.23)**2+(Z/5.32)**2)
    holes=F.pipes([(e[3],e[4]+.34) for e in es if e[0].startswith('afferent') or e[0]=='efferent'],.45)
    C.add('Reniform_capsule',F.surface(np.maximum(abs(sh-1)*2.4-.125,-holes)),[.38,.49,.31],'cover')
    for j in range(8):
        a=2*np.pi*j/8
        for s in [-1,1]:
            c=np.array([2.02*np.cos(a)-.28,s*1.19,3.32*np.sin(a)]);ix=str(j+1)+('P' if s>0 else 'A')
            C.add('Follicle_'+ix,ellipsoid(c,[.48,.35,.54]),[.68,.46,.31],'detail');C.add('Germinal_center_'+ix,ellipsoid(c+[0,s*.07,0],[.22,.17,.25]),[.89,.69,.41],'core')
    for i,z in enumerate([-2.2,0,2.2]):
        q=curve([[-1.82,.75,z],[-.65,.65,z*.71],[.55,.62,z*.46],[1.35,.58,z*.3]],17)
        C.add('Medullary_cord_'+str(i+1),solid(q,.2,.16),[.58,.29,.27],'detail')
def marrow(C):
    es=[];zs=np.linspace(-18,18,5)
    for i,z in enumerate(zs):
        t=np.linspace(0,1,29);s=np.sin(np.pi*t);q=np.c_[-2.20+4.4*t,1.15*s*(-1 if i%2 else 1),z+1.7*np.sin(2*np.pi*t)*s]
        es.append(('sinusoid_'+str(i),'a'+str(i),'v'+str(i),q,.43))
        if i:
            for x,p,r in [(-2.2,'a',.49),(2.2,'v',.68)]:es.append((p+'_trunk_'+str(i),p+str(i-1),p+str(i),np.array([[x,0,zs[i-1]],[x,0,z]]),r))
    es.extend([('arterial_in','in','a0',curve([[-2.05,.2,-24.],[-2.1,0,-21.],[-2.2,0,-18.]],14),.50),('venous_out','v4','out',curve([[2.2,0,18.],[2.25,.15,21.],[2.4,.10,24.5]],17),.74)])
    network(C,'Marrow_vascular_wall',es,{'in','out'},.205,.42,[.54,.16,.19])
    for j,z in enumerate(np.linspace(-15,15,6)):
        s=-1 if j%2 else 1;C.add('Haematopoietic_cord_'+str(j+1),ellipsoid([s*.65,s*2.10,z],[1.05,.68,1.95]),[.62,.23,.26],'detail');C.add('Marrow_adipocyte_'+str(j+1),ellipsoid([-s*1.55,-s*2.55,z+1.25],[.63,.57,.77]),[.82,.65,.35],'detail')
    t=np.linspace(0,1,38);columns=[];struts=[]
    for j in range(8):
        a=2*np.pi*j/8+.34*np.sin(2*np.pi*t+.17*j);q=np.c_[4.26*np.cos(a),4.05*np.sin(a),-24+48*t];columns.append(q);struts.append((q,.34))
    for j in range(8):
        for level in range(3,32,7):
            q=columns[j][level];p=columns[(j+1)%8][level+(3 if j%2==0 else -2)];mid=(p+q)/2;mid[:2]*=1.065;struts.append((curve([q,mid,p],9),.30))
    F=Field([-5.4,-5.3,-25.2],[5.4,5.3,25.2],.17);C.add('Connected_trabecular_lattice',F.surface(F.pipes(struts,.66)),[.73,.65,.50],'cover')
def muscle(C):
    def contract(v):
        q=v.copy();z=v[:,2];a=abs(z);q[:,2]=np.sign(z)*np.where(a<=15,.91*a,13.65+(a-15)*(7.35/6));q[:,:2]*=(1+(1/np.sqrt(.91)-1)*np.clip((21-a)/6,0,1))[:,None];return q
    n=57;z=np.linspace(-15,15,n);t=np.linspace(0,1,n);bulk=.30+.70*np.sin(np.pi*t)**.70;zero=np.zeros(n);c=np.c_[zero,zero,z]
    C.add('Epimysial_sleeve',wall(c,2.12*bulk,1.95*bulk,.065,36),[.64,.28,.28],'cover',contract)
    for j in range(7):
        a=2*np.pi*j/6 if j<6 else 0;rr=1.25 if j<6 else 0;x=rr*bulk*np.cos(a+.12*np.sin(2*np.pi*t));y=rr*bulk*np.sin(a+.12*np.sin(2*np.pi*t))*.92;c=np.c_[x,y,z];rad=.48*bulk
        C.add('Perimysial_sleeve_'+str(j+1),wall(c,rad,rad*.91,.031,18),[.69,.32,.30],'detail',contract);fib=[]
        for h in range(5):
            a2=2*np.pi*h/5+.19*np.sin(2*np.pi*t);f=c+np.c_[.25*bulk*np.cos(a2),.22*bulk*np.sin(a2),zero];fib.append(solid(f,.115*bulk,.108*bulk,10))
        C.add('Muscle_fibres_'+str(j+1),merge(fib),[.70,.18,.20],'core',contract)
    for s,nm in [(-1,'inferior'),(1,'superior')]:
        c=np.c_[np.zeros(19),np.zeros(19),np.linspace(15*s,21*s,19)];r=np.linspace(.66,.38,19)
        C.add('Working_tendon_'+nm,solid(c,r,r*.85,20),[.78,.70,.54],'working',contract)
def atlas(zip_path,target):
    def register(v):
        z=v[:,2];zz=np.interp(z,[-100,0,500,700,790,900,1040,1160,1270,1360,1395,1430,1467,1518,1630,1720],[-20,0,140,244,291,331,369,411,461,496,523,567,617,682,907,962])
        sx=np.interp(z,[700,940,1110,1350,1410,1480,1550,1630],[.40,.38,.41,.43,.34,.64,1.12,1.18]);sy=np.interp(z,[700,1100,1350,1400,1480,1540,1630],[.36,.35,.37,.31,.59,.90,1.00])
        mid=np.interp(z,[700,900,1150,1350,1450,1550,1650],[-92,-95,-99,-92,-91,-82,-78]);cy=np.interp(z,[700,960,1300,1450,1550,1650],[14,8,2,9,40,45])
        return np.c_[v[:,0]*sx,(v[:,1]-mid)*sy+cy,zz]-np.array(json.loads((V.parent/'v01/src/origins.json').read_text())['H08'])*1000
    d={}
    with ZipFile(zip_path) as z:
        names={Path(n).stem:n for n in z.namelist() if n.endswith('.obj')}
        for fid in ['FJ1455','FJ1455M','FJ1454','FJ1454M']:
            lines=z.read(names[fid]).splitlines();v=np.array([[float(s) for s in a.split()[1:4]] for a in lines if a.startswith(b'v ')]);f=np.array([[int(s.split(b'/')[0])-1 for s in a.split()[1:]] for a in lines if a.startswith(b'f ')])
            v,f,p=envelope(register(v),f,True,137,.65,0);d['v'+fid]=v;d['f'+fid]=f
    np.savez_compressed(target,**d)
def intercostal(C):
    R=np.load(C.d/'ribs.npz')
    def point(v,y,side,border,depth):
        Y=v[:,1];q=v[np.abs(Y-y)<=max(.85,np.min(abs(Y-y))+.38)];x=q[:,0]*side;q=q[x>=x.max()-3.6];x=q[:,0]*side;t=x.max()-.22 if depth==0 else x.min()+(.35 if depth==2 else 1.);z=np.quantile(q[:,2],.12 if border<0 else .88)
        return q[((q[:,1]-y)**2+.92*(x-t)**2+.82*(q[:,2]-z)**2).argmin()]
    def seat(v):
        def smooth(q,lo,hi):
            t=np.clip((q-lo)/(hi-lo),0,1);return t*t*(3-2*t)
        x,y,z=v.T;region=smooth(abs(x),11,18)*(1-smooth(abs(x),40,51))*smooth(z,-77,-60)*(1-smooth(z,-19,-5))*(1-smooth(y,-27,-14));return v+region[:,None]*[0,2.12,.45]
    with np.load(C.d/'thoracic.npz') as at:
        for fid in ['FJ1455','FJ1455M','FJ1454','FJ1454M']:
            inner=fid.startswith('FJ1455');level='Internal' if inner else 'Innermost';C.add('Atlas_'+level+'_'+fid,(at['v'+fid],at['f'+fid]),[.54,.29,.22] if inner else [.43,.25,.34],'atlas',seat=seat if inner else None,source='BodyParts3D, © The Database Center for Life Science, CC BY 4.0, '+fid+'; Q registration')
    for side,L in [(1,'L'),(-1,'R')]:
        for i in range(1,12):
            u=L+str(i).zfill(2);l=L+str(i+1).zfill(2);a,b=R[u],R[l];lo=max(a[:,1].min(),b[:,1].min());hi=min(a[:,1].max(),b[:,1].max())
            for depth,(layer,col) in enumerate([('External',[.66,.29,.24]),('Internal',[.63,.39,.26]),('Innermost',[.43,.26,.37])]):
                for j,s in enumerate([.29,.46,.63,.78] if depth<2 else ([.425,.605] if 3<=i<=9 else [])):
                    sl=.068 if depth==0 else -.068;p=point(a,lo+(hi-lo)*(s+sl),side,-1,depth);q=point(b,lo+(hi-lo)*(s-sl),side,1,depth);d=q-p;t=np.linspace(0,1,13)
                    o=np.array([side,0.,0.]);o=unit(o-unit(d)*(o@unit(d)));c=p+t[:,None]*d+np.outer(np.sin(np.pi*t),o)*[.44,-.28,-1.05][depth];r=min(.74,.115*np.linalg.norm(d))*(.28+.72*np.sin(np.pi*t)**.75)
                    def peak(v,p=p,d=d,o=o):return v+.18*np.outer(np.sin(np.pi*np.clip((v-p)@d/(d@d),0,1))**2,o)
                    n='%s_%s%02d_%d'%(layer,L,i,j+1);C.add(n,solid(c,r,.54*r,10),col,['working','detail','core'][depth],peak)
                    C.info['attachments'].append(dict(object=n,upper=u,lower=l,start=p.tolist(),end=q.tolist(),gap_mm=float(np.linalg.norm(d)),layer=layer))
if __name__=='__main__':
    if sys.argv[1]=='atlas':atlas(sys.argv[2],sys.argv[3])
    else:
        k=sys.argv[1];C=Tissue(k,Path(sys.argv[2]));dict(zip(IDS,[bed,sweat,lymph,marrow,muscle,intercostal]))[k](C);C.save()
