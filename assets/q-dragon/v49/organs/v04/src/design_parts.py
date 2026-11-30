"""Generate mounted-millimetre organ walls from the public Q references and explicit design dimensions."""
from pathlib import Path
import sys,json
import numpy as np
from scipy.ndimage import gaussian_filter, distance_transform_edt
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
from vtk.util.numpy_support import numpy_to_vtkIdTypeArray

here=Path(__file__).resolve().parent
names={'G12':('左淚腺','Lacrimal_gland_L'),'G13':('右淚腺','Lacrimal_gland_R'),
       'G14':('左淚囊與淚小管','Lacrimal_sac_L'),'G15':('右淚囊與淚小管','Lacrimal_sac_R'),
       'G16':('左鼻淚管','Nasolacrimal_duct_L'),'G17':('右鼻淚管','Nasolacrimal_duct_R'),
       'G18':('左耳咽管','Auditory_tube_L'),'G19':('右耳咽管','Auditory_tube_R')}

def curve(anchors,n=49):
    p=np.asarray(anchors,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    return PchipInterpolator(s,p)(np.linspace(0,s[-1],n))
def profile(values,n):
    return PchipInterpolator(np.linspace(0,1,len(values)),values)(np.linspace(0,1,n))
def rings(c,rx,ry,sides=40):
    t=np.gradient(c,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]
    b=np.eye(3)[np.argmin(np.abs(t[0]))];angles=np.arange(sides)*2*np.pi/sides
    rr=[]
    for i,(v,d) in enumerate(zip(c,t)):
        b=b-d*(b@d);b/=np.linalg.norm(b);a=np.cross(d,b)
        rr.append(v+b*rx[i]*np.cos(angles[:,None])+a*ry[i]*np.sin(angles[:,None]))
    return np.array(rr)
def wall(c,rx,ry,thick,sides=40):
    n=len(c);rx=np.broadcast_to(rx,n);ry=np.broadcast_to(ry,n)
    outer=rings(c,rx+thick,ry+thick,sides);inner=rings(c,rx,ry,sides)
    i,j=np.meshgrid(np.arange(n-1),np.arange(sides),indexing='ij')
    a=(i*sides+j).ravel();b=(i*sides+(j+1)%sides).ravel()
    f=np.vstack((np.stack([a,b,b+sides],1),np.stack([a,b+sides,a+sides],1)))
    s=n*sides;f=np.vstack((f,f[:,::-1]+s));start=np.arange(sides);nx=(start+1)%sides
    for tip,flip in ((0,False),((n-1)*sides,True)):
        a=start+tip;b=nx+tip
        r=np.vstack((np.stack((a,a+s,b+s),1),np.stack((a,b+s,b),1)))
        f=np.vstack((f,r if not flip else r[:,::-1]))
    return np.vstack((outer.reshape(-1,3),inner.reshape(-1,3))),f
def ellipsoid(center,rad):
    n=28;u=np.arange(n)*2*np.pi/n;l=np.linspace(-np.pi/2,np.pi/2,19)[1:-1]
    v=np.asarray([np.stack((np.cos(p)*np.cos(u),np.cos(p)*np.sin(u),np.full(n,np.sin(p))),axis=1) for p in l])
    ends=len(v)*n;vv=np.vstack((v.reshape(-1,3),[0,0,-1],[0,0,1]))*rad+center
    f=[]
    for i in range(len(l)-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n;f.extend(((a,b,b+n),(a,b+n,a+n)))
    for j in range(n):
        a=j;b=(j+1)%n;f.extend(((ends,b,a),(ends+1,ends-n+a,ends-n+b)))
    return vv,np.asarray(f)
def vtk_surface(field,origin,pitch,reduction=.62):
    im=vtk.vtkImageData();im.SetDimensions(*field.shape);im.SetSpacing(pitch,pitch,pitch);im.SetOrigin(*origin)
    im.GetPointData().SetScalars(numpy_to_vtk(np.ascontiguousarray(field.T,dtype='f4').ravel(),deep=True))
    contour=vtk.vtkFlyingEdges3D();contour.SetInputData(im);contour.SetValue(0, .000437);contour.Update()
    pd=contour.GetOutput()
    if reduction:
        dec=vtk.vtkDecimatePro();dec.SetInputData(pd);dec.SetTargetReduction(reduction);dec.PreserveTopologyOn();dec.SplittingOff();dec.BoundaryVertexDeletionOff();dec.Update();pd=dec.GetOutput()
    v=vtk_to_numpy(pd.GetPoints().GetData()).astype(float);f=vtk_to_numpy(pd.GetPolys().GetConnectivityArray()).reshape(-1,3)
    used,inv=np.unique(f,return_inverse=True);v=v[used];f=inv.reshape(f.shape)
    if np.einsum('ij,ij->i',(v-v.mean(0))[f[:,0]],np.cross((v-v.mean(0))[f[:,1]],(v-v.mean(0))[f[:,2]])).sum()<0:f=f[:,::-1]
    return v,f.copy()
def grid(lo,hi,p):
    origin=np.array(lo,float);axes=[np.arange(a,b+p,p,dtype='f4') for a,b in zip(origin,hi)]
    return origin,np.ix_(*axes)
def mesh_sdf(v,f,origin,axes,p):
    points=vtk.vtkPoints();points.SetData(numpy_to_vtk(np.ascontiguousarray(v),deep=True))
    cells=vtk.vtkCellArray();cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,f.size+1,3,dtype='i8'),deep=True),numpy_to_vtkIdTypeArray(np.ascontiguousarray(f,dtype='i8').ravel(),deep=True))
    pd=vtk.vtkPolyData();pd.SetPoints(points);pd.SetPolys(cells)
    dims=[a.size for a in axes];ext=tuple(q for n in dims for q in (0,n-1))
    stencil=vtk.vtkPolyDataToImageStencil();stencil.SetInputData(pd);stencil.SetOutputSpacing(p,p,p);stencil.SetOutputOrigin(*origin);stencil.SetOutputWholeExtent(ext)
    conv=vtk.vtkImageStencilToImage();conv.SetInputConnection(stencil.GetOutputPort());conv.SetInsideValue(1);conv.SetOutsideValue(0);conv.SetOutputScalarTypeToUnsignedChar();conv.Update()
    mask=vtk_to_numpy(conv.GetOutput().GetPointData().GetScalars()).reshape(dims[::-1]).T.astype(bool)
    return gaussian_filter((distance_transform_edt(~mask)-distance_transform_edt(mask)).astype('f4')*p,.65)
def pipe_field(xyz,points,radius):
    points=np.asarray(points);r=np.broadcast_to(radius,len(points))
    field=np.full(tuple(a.size for a in xyz),1e5,dtype='f4')
    for i,(a,b) in enumerate(zip(points[:-1],points[1:])):
        d=b-a;u=np.clip(sum((coord-c)*t for coord,c,t in zip(xyz,a,d))/(d@d),0,1)
        distance=np.sqrt(sum((coord-c-u*t)**2 for coord,c,t in zip(xyz,a,d)))-r[i]-(r[i+1]-r[i])*u
        np.minimum(field,distance,out=field)
    return field
def smin(a,b,k):
    return np.minimum(a,b)-np.maximum(k-np.abs(a-b),0)**2/(4*k)
def add(k,name,v,f,role,source='Q49 original geometry',peak=None):
    obj.setdefault(k,[]).append(dict(name=name,role=role,source=source))
    data.setdefault(k,{})['v_'+name]=np.asarray(v);data[k]['f_'+name]=np.asarray(f,dtype='i4')
    if peak is not None:data[k]['p_'+name]=peak
def trace(k,name,line):
    traces.setdefault(k,{})[name]=np.asarray(line).round(6).tolist()
def raw(k,n):
    with np.load(native/(k+'.npz')) as d:return d['v_'+n],d['f_'+n],d['p_'+n]
def affine_motion(k,n,v):
    old,_,peak=raw(k,n);fit=np.linalg.lstsq(np.c_[old,np.ones(len(old))],peak,rcond=None)[0]
    return np.c_[v,np.ones(len(v))]@fit

def airway():
    # Stations were measured in the public airway surfaces, in the neutral pose.
    trunk=np.array([[0,4.5,525],[0,4.0,518],[-.25,2.2,507],[-.8,2.4,494],[-.8,3.5,482],[0,6.2,471.8]])
    left=np.array([[0,6.2,471.8],[4.3,6.1,468.5],[9.2,6.8,464.4],[17.2,9.2,455.6],[22.1,11.5,448],[27,13.4,441.4],[29,14.2,438.6]])
    right=np.array([[0,6.2,471.8],[-4.7,6.5,468.8],[-8,6.7,465.5],[-11.3,6.7,461.5],[-13.2,6.7,451.6],[-16.2,11.3,442.8],[-18.4,14.3,434.4],[-19.4,15.0,431.8]])
    org,axes=grid([-25,-6,430],[34,23,525],.36);x,y,z=axes
    inner=outer=None
    for pts,radii in [(trunk,[3.2,3.35,3.4,3.3,3.25,3.15]),(left,[2.85,2.55,2.35,2.14,1.99,1.82,1.78]),(right,[2.95,2.65,2.55,2.47,2.30,2.17,2.00,1.92])]:
        a=pipe_field(axes,pts,np.asarray(radii));b=pipe_field(axes,pts,np.asarray(radii)+.90)
        inner=a if inner is None else smin(inner,a,1.45);outer=b if outer is None else smin(outer,b,1.45)
    body=np.maximum(outer,-inner);join=466.5
    for k,limit in [('A05',np.maximum(join-z,z-521.6)),('A06',np.maximum.reduce(np.broadcast_arrays(z-join,-x,441.6-z))),('A07',np.maximum.reduce(np.broadcast_arrays(z-join,x,434.4-z)))]:
        v,f=vtk_surface(np.maximum(body,limit),org,.36,.54)
        add(k,'Working_airway_wall_'+k,v,f,'airway_wall')
    for key,pts,lo in [('A06',left,441.6),('A07',right,434.4)]:
        c=curve(pts,100);samples=c[(c[:,2]<join+.7)&(c[:,2]>lo-.65)]
        xx=np.interp(join,pts[::-1,2],pts[::-1,0]);yy=np.interp(join,pts[::-1,2],pts[::-1,1])
        seam=np.array([xx,yy,join]);trace(key,'airway',np.vstack((seam,samples, [np.interp(lo,pts[::-1,2],pts[::-1,0]),np.interp(lo,pts[::-1,2],pts[::-1,1]),lo])))
        t=curve(trunk,65);u=c[(c[:,2]>=join)&(c[:,2]<471.8)]
        trace('A05','to_'+key,np.vstack((t[t[:,2]<=521.7],u,seam)))
    return left,right

def pleura(k,side,bronchus):
    surface='Visceral_surface';v,f,_=raw(k,surface)
    p=.46;org,axes=grid(v.min(0)-3,v.max(0)+3,p);s=mesh_sdf(v,f,org,axes,p)
    # Extend the public bronchus path into its hilar entrance without cutting the lateral chest wall.
    path=curve(np.vstack((bronchus,bronchus[-1]+[side*3,1.8,-3.2])),18)
    cutter=pipe_field(axes,path,np.linspace(5.65,4.35,len(path)))
    field=np.maximum.reduce(np.broadcast_arrays(s-1.06,-s+.12,-cutter))
    vv,ff=vtk_surface(field,org,p,.55)
    add(k,'Pleural_sac_with_hilar_reflection',vv,ff,'pleural_wall','Native Q49/HuBMAP lung envelope with independently cut hilar reflection',affine_motion(k,surface,vv))
    trace(k,'bronchial_clearance',path)

def stomach():
    k='D10';name='stomach_FJ2564';v,f,_=raw(k,name);p=.285
    es,_,_=raw('D09','Inner_esophagus_FJ2563');near=es[es[:,2]<np.min(es[:,2])+2.0].mean(0)
    tree=cKDTree(v);target=v[tree.query(near)[1]]
    # Travel from the source oesophageal tip past the gastric cardia into the lumen.
    idir=(v.mean(0)-target);idir/=np.linalg.norm(idir)
    inlet=np.array([near, target, target+idir*4.8])
    joint=json.loads((here.parents[1]/'v02/src/food_junctions.json').read_text())['D10']
    pyl=np.array(joint['s']);axis=np.array(joint['t'])-pyl;axis/=np.linalg.norm(axis)
    outlet=np.array([pyl-4*axis,pyl,pyl+1.8*axis])
    both=np.vstack((v,inlet,outlet));org,axes=grid(both.min(0)-3,both.max(0)+3,p)
    s=mesh_sdf(v,f,org,axes,p);outer=s.copy();inner=s+.78
    for path,rin in [(inlet,1.52),(outlet,.99)]:
        d=path[0]-path[1] if path is inlet else path[-1]-path[-2];d=d/np.linalg.norm(d)
        if path is inlet:
            outerpath=np.vstack((path[0]+d*.28,path));innerpath=np.vstack((path[0]+d*3.5,path))
        else:
            outerpath=np.vstack((path,path[-1]+d*.28));innerpath=np.vstack((path,path[-1]+d*3.5))
        outer=smin(outer,pipe_field(axes,outerpath,rin+.76),.62)
        inner=smin(inner,pipe_field(axes,innerpath,rin),.58)
    vv,ff=vtk_surface(np.maximum(outer,-inner),org,p,.57)
    new=affine_motion(k,name,vv);dist=np.minimum(np.linalg.norm(vv-inlet[0],axis=1),np.linalg.norm(vv-outlet[-1],axis=1))
    weight=np.clip((dist-2)/7,0,1)[:,None]
    add(k,'Gastric_wall_with_cardia_and_pylorus',vv,ff,'gastric_wall','BodyParts3D FJ2564 in native Q mount with original open inlet and outlet',vv+weight*(new-vv))
    trace(k,'cardia',inlet);trace(k,'pylorus',outlet)
    dest=np.array(joint['t']);sleeve=curve([pyl+.60*axis,pyl+3.0*axis,dest-1.0*axis,dest+1.8*axis])
    pv,pf=wall(sleeve,profile([.95,.99,1.00,.92],len(sleeve)),profile([.90,.97,.95,.90],len(sleeve)),.41)
    add(k,'Pyloric_sleeve_to_duodenum',pv,pf,'gastric_wall')
    trace(k,'pyloric_sleeve',sleeve)

def uterus():
    p=.145;org,axes=grid([-14,20,322],[14,37,352],p);x,y,z=axes
    zz=[323,325.4,327.3,330.3,332.9,335.4,339,342,345,347.5,349,350.1,350.75,351.0]
    rx=[2.6,2.7,3.35,3.2,2.92,3.8,6.5,8.8,10.2,10.0,8.35,5.55,2.7,.15]
    ry=[2,2.04,2.5,2.45,2.10,2.48,3.35,3.70,4.00,3.65,2.85,1.95,1.03,.10]
    mid=30.4-np.clip((z-333)/16,0,1)*1.75
    def radial(zs,a,b):
        aa=PchipInterpolator(zs,a)(np.clip(z,zs[0],zs[-1]));bb=PchipInterpolator(zs,b)(np.clip(z,zs[0],zs[-1]))
        return (np.sqrt((x/aa)**2+((y-mid)/bb)**2)-1)*np.minimum(aa,bb)
    outer=np.maximum.reduce(np.broadcast_arrays(radial(zz,rx,ry),325.25-z,z-350.98))
    top=[322,327,330,334,338,341,344.4,345.5,346.5,347.35]
    inner=np.maximum(radial(top,[.89,.93,.84,1.1,2.15,3.3,6.1,6.9,4.2,.18],[.64,.70,.62,.68,.74,.87,.98,.89,.52,.14]),z-347.25)
    for side in [1,-1]:
        path=np.array([[side*3.5,28.85,344.25],[side*7,28.7,345.25],[side*10,28.6,345.75],[side*12.1,28.6,345.95]])
        outer=smin(outer,pipe_field(axes,path,[1.34,1.30,1.23,1.15]),.8)
        end=np.vstack((path,[side*14,28.6,346.1]))
        inner=smin(inner,pipe_field(axes,end,[.72,.68,.64,.61,.60]),.45)
        trace('R05','to_'+('left' if side==1 else 'right'),np.vstack(([0,28.9,344.2],path)))
    fld=np.maximum(outer,-inner);v,f=vtk_surface(fld,org,p,.58)
    add('R05','Uterus_cervix_continuous_tissue',v,f,'pelvic_wall')
    trace('R05','cervical_canal',curve([[0,30.4,324],[0,30.4,333],[0,29.7,339],[0,28.9,344.2]],47))

def pelvis():
    uterus()
    for k,side,suffix in [('R03',1,'L'),('R04',-1,'R')]:
        c=curve([[side*12,28.6,345.9],[side*14,28.5,346.15],[side*17,28.3,347.2],
                 [side*20.5,29.1,349.65],[side*24.0,29.8,351.0],[side*27.7,29.4,350.65],[side*29.05,29.0,350.25]])
        rx=profile([.61,.62,.70,.89,1.02,1.42],len(c));ry=rx*.97
        v,f=wall(c,rx,ry,profile([.54,.55,.56,.52,.43],len(c)))
        add(k,'Uterine_tube_wall_'+suffix,v,f,'pelvic_wall');trace(k,'lumen',c)
        # Separate short fimbrial folds drape around the open infundibulum.
        for j in range(7):
            angle=j*2*np.pi/7
            center=c[-1]+[side*.34,1.55*np.cos(angle),1.55*np.sin(angle)]
            direction=np.array([side*.74,.68*np.cos(angle),.70*np.sin(angle)])
            tangent=direction/np.linalg.norm(direction);perp=np.eye(3)[np.argmin(abs(tangent))];u=np.cross(tangent,perp);u/=np.linalg.norm(u);w=np.cross(tangent,u)
            vs,fs=ellipsoid([0,0,0],[1.25,.23,.13])
            vs=center+vs[:,0,None]*tangent+vs[:,1,None]*u+vs[:,2,None]*w
            add(k,'Fimbrial_fold_'+str(j+1),vs,fs,'pelvic_fold')
    c=curve([[0,30.7,303.25],[-.5,30.15,307.0],[-.3,30.0,314.0],[0,30.32,322.4],[0,30.40,326.4]])
    n=len(c)
    rx=profile([1.06,1.38,1.52,1.82,2.10],n);ry=profile([.72,.82,.89,1.08,1.44],n)
    v,f=wall(c,rx,ry,.48,48)
    # Low undulations on the mucosal surface, smoothly vanishing at both annular joints.
    inner=v[n*48:].reshape(n,48,3);u=np.linspace(0,1,n)
    scale=1-.11*(np.sin(6*np.pi*u)*np.sin(np.pi*u))**2
    inner[:]=c[:,None]+(inner-c[:,None])*scale[:,None,None]
    add('R06','Vaginal_canal_and_folds',v,f,'pelvic_wall');trace('R06','lumen',c)
    for k,side in [('R01',1),('R02',-1)]:
        v,_,_=raw(k,'Ovary_cortex');ctr=(v.min(0)+v.max(0))/2;half=np.ptp(v,axis=0)/2
        for j,(x,y,z,r) in enumerate([(.36,.10,.42,.68),(.48,-.10,-.32,.85),(-.18,.30,.53,.52),(-.53,-.13,-.20,.59),(.10,.46,-.56,.41)]):
            pos=ctr+half*np.array([side*x,y,z]);vv,ff=ellipsoid(pos,np.array([r,.79*r,1.15*r]))
            add(k,'Cortical_follicle_'+str(j+1),vv,ff,'follicle')

def sensory():
    atlas=np.load(here/'lacrimal_atlas.npz')
    for side,g,s,d,e,gfid,sfid,dfid in [(1,'G12','G14','G16','G18','FJ1299','FJ1309','FJ1302'),(-1,'G13','G15','G17','G19','FJ1350','FJ1360','FJ1353')]:
        native_eye,eye_faces,_=raw('G02' if side==1 else 'G03','Sclera')
        center=(native_eye.max(0)+native_eye.min(0))/2
        v=atlas['v_'+gfid].astype(float);f=atlas['f_'+gfid]
        direction=np.array([side*.67,-.29,.69]);direction/=np.linalg.norm(direction)
        pos=center+direction*80.8;vv=pos+(v-(v.max(0)+v.min(0))/2)*[.66,.54,.63]
        add(g,'Lacrimal_gland_'+gfid,vv,f,'lacrimal_gland','BodyParts3D '+gfid+' / CC BY 4.0 / registered to Q sclera')
        tri=vv[f];fc=tri.mean(1);norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-14)
        volume=np.einsum('ij,ij->i',tri[:,0]-vv.mean(0),np.cross(tri[:,1]-vv.mean(0),tri[:,2]-vv.mean(0))).sum()
        norm*=np.sign(volume)
        eye_tri=native_eye[eye_faces];ea=eye_tri[:,1]-eye_tri[:,0];eb=eye_tri[:,2]-eye_tri[:,0]
        for j in range(3):
            # Excretory ducts open near the superolateral ocular surface. Tears cross the ocular surface separately.
            direction=np.array([side*(.55+j*.017),-.56-j*.012,.65-j*.025]);direction/=np.linalg.norm(direction)
            h=np.cross(direction,eb);det=(ea*h).sum(1);valid=np.abs(det)>1e-9
            inv=np.divide(1,det,out=np.zeros_like(det),where=valid);offset=center-eye_tri[:,0]
            u=(offset*h).sum(1)*inv;qv=np.cross(offset,ea);vbar=(qv@direction)*inv;length=(eb*qv).sum(1)*inv
            valid&=(u>=0)&(vbar>=0)&(u+vbar<=1)&(length>0)
            assert valid.any();target=center+direction*(length[valid].min()+.44)
            toward=target-fc;toward/=np.linalg.norm(toward,axis=1)[:,None]
            eligible=np.flatnonzero((norm*toward).sum(1)>.60)
            aim=pos+[(j-1)*side*1.4,-1.6,-(j-1)*1.65]
            idx=eligible[np.argmin(np.linalg.norm(fc[eligible]-aim,axis=1))]
            start=fc[idx]-.42*norm[idx]
            c=curve([start,(start+target)/2+[side*.35,-.9,.5],target],20)
            q,t=wall(c,.19,.16,.10,20);add(g,'Excretory_duct_'+str(j+1),q,t,'tear_duct');trace(g,'duct_'+str(j+1),c)
        # The medial sac and lower nasal duct follow author-defined paths around the oversized Q globes.
        c=curve([[side*12,-82,671.4],[side*11,-79,669.2],[side*9,-73.2,663.6],[side*6.4,-67,658.3]])
        av=atlas['v_'+sfid];ratio=min(1.3,max(.7,np.ptp(av[:,1])/np.ptp(av[:,0])))
        radius=profile([.48,1.0,1.18,.83,.66],len(c))*(.90+.09*ratio)
        canals=[]
        trace(s,'sac',c)
        # Both puncta enter a common canaliculus and the sac. Generate their tissue as one continuous wall.
        for j,h in enumerate([1,-1]):
            cp=curve([[side*17.7,-89,670+h*1.6],[side*16.1,-87,669.9+h*2.1],
                      [side*14,-84.8,670.8+h*.8],[side*12,-82,671.4]],29)
            canals.append(cp)
            trace(s,'canaliculus_'+str(j+1),cp)
        all_pts=np.vstack([c,*canals]);ps=.115
        origin,fieldaxes=grid(all_pts.min(0)-2.1,all_pts.max(0)+2.1,ps)
        endvec=c[-1]-c[-3];endvec/=np.linalg.norm(endvec)
        subs=np.r_[np.arange(0,len(c),4),len(c)-1];subs=np.unique(subs)
        innerfield=pipe_field(fieldaxes,np.vstack((c[subs],c[-1]+2*endvec)),np.r_[radius[subs],radius[-1]])
        outerfield=pipe_field(fieldaxes,c[subs],radius[subs]+.36)
        for cp in canals:
            ext=cp[0]-cp[2];ext/=np.linalg.norm(ext)
            pts=cp[::2]
            innerfield=smin(innerfield,pipe_field(fieldaxes,np.vstack((cp[0]+ext*1.8,pts)),.30),.26)
            outerfield=smin(outerfield,pipe_field(fieldaxes,pts,.55),.35)
        # Flat annular outlet mates with the separately editable nasolacrimal duct.
        plane=sum((a-b)*n for a,b,n in zip(fieldaxes,c[-1],endvec))
        q,t=vtk_surface(np.maximum.reduce(np.broadcast_arrays(outerfield,-innerfield,plane)),origin,ps,.56)
        add(s,'Canaliculi_and_lacrimal_sac_wall',q,t,'tear_sac','Q original branching wall with BodyParts3D '+sfid+' aspect ratio')
        end=np.array([side*7.65,-18.5,634.3 if side==1 else 632.0])
        cp=curve([c[-1],[side*4.18,-57,651.0],[side*3.70,-46,643.5],[side*4.1,-32,637.6],end])
        av=atlas['v_'+dfid];ratio=min(1.3,max(.7,np.ptp(av[:,0])/np.ptp(av[:,1])))
        rx=profile([.66,.69,.80,.67,.73],len(cp));ry=rx*(.74+.15*ratio)
        q,t=wall(cp,rx,ry,.32);add(d,'Nasolacrimal_duct_wall',q,t,'tear_duct','Q original open wall with BodyParts3D '+dfid+' aspect ratio');trace(d,'drain',cp)
        c=curve([[side*123,18.2,667.6],[side*112,28.4,663.1],[side*95,38.5,654.0],
                 [side*70,38.0,644.3],[side*44,29.0,637.6],[side*26,18.2,633.0],[side*15.2,12,630.1]])
        tpar=np.linspace(0,1,len(c));rx=profile([1.08,.87,.62,.57,.83,1.23],len(c));ry=profile([.74,.54,.32,.24,.38,.77],len(c))
        v,f=wall(c,rx,ry,.47);peak,_=wall(c,rx+.31*np.sin(np.pi*tpar)**2,ry+.60*np.sin(np.pi*tpar)**2,.47)
        add(e,'Pharyngotympanic_wall',v,f,'auditory_tube',peak=peak);trace(e,'vent',c)

def design(src,dest):
    global obj,data,traces,native
    obj={};data={};traces={};native=src
    b1,b2=airway();pleura('A09',1,b1);pleura('A10',-1,b2);stomach();pelvis();sensory()
    dest.mkdir(parents=True,exist_ok=True)
    for k,blob in data.items():np.savez_compressed(dest/(k+'.npz'),**blob)
    (dest/'design.json').write_text(json.dumps(dict(objects=obj,traces=traces,names=names),ensure_ascii=False,indent=1))
if __name__=='__main__':design(Path(sys.argv[1]),Path(sys.argv[2]))
