"""Build a moving pair of nonconvex pleural surfaces around the sampled Q lung segments."""
import sys
from pathlib import Path
import numpy as np
from scipy.ndimage import binary_fill_holes, distance_transform_edt, gaussian_filter
from scipy.spatial import cKDTree
import vtk
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy
from common import MOUNTS, world, inverse

def triangulated(v,f):
    pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(v,deep=True))
    cells=vtk.vtkCellArray();cells.SetData(numpy_to_vtk(np.arange(0,f.size+1,3,dtype=np.int64),deep=True),
                                           numpy_to_vtk(np.ascontiguousarray(f,dtype=np.int64).ravel(),deep=True))
    pd=vtk.vtkPolyData();pd.SetPoints(pts);pd.SetPolys(cells)
    clean=vtk.vtkCleanPolyData();clean.SetInputData(pd);clean.Update()
    fill=vtk.vtkFillHolesFilter();fill.SetInputConnection(clean.GetOutputPort());fill.SetHoleSize(200.);fill.Update()
    return fill.GetOutput()
def mask_from(poly,origin,pitch,dims):
    extent=(0,dims[0]-1,0,dims[1]-1,0,dims[2]-1)
    s=vtk.vtkPolyDataToImageStencil();s.SetInputData(poly);s.SetOutputOrigin(*origin);s.SetOutputSpacing(pitch,pitch,pitch);s.SetOutputWholeExtent(extent)
    im=vtk.vtkImageStencilToImage();im.SetInputConnection(s.GetOutputPort());im.SetInsideValue(1);im.SetOutsideValue(0);im.SetOutputScalarTypeToUnsignedChar();im.Update()
    return vtk_to_numpy(im.GetOutput().GetPointData().GetScalars()).reshape(dims[::-1]).transpose(2,1,0).astype(bool)
def mark_faces(mask,origin,pitch,points,faces):
    triangles=points[faces];lengths=np.linalg.norm(triangles-np.roll(triangles,1,axis=1),axis=2).max(1)
    samples=np.maximum(1,np.ceil(lengths/(pitch*.70)).astype(int))
    for n in np.unique(samples):
        tri=triangles[samples==n];a,b=np.triu_indices(n+1)
        u=a/n;v=(b-a)/n
        xyz=tri[:,0,None]+u[None,:,None]*(tri[:,1,None]-tri[:,0,None])+v[None,:,None]*(tri[:,2,None]-tri[:,0,None])
        ijk=np.rint((xyz.reshape(-1,3)-origin)/pitch).astype(int)
        mask[tuple(ijk.T)]=True
def surface(field,level,pitch,origin,reduction):
    im=vtk.vtkImageData();im.SetDimensions(*field.shape);im.SetOrigin(*origin);im.SetSpacing(pitch,pitch,pitch)
    im.GetPointData().SetScalars(numpy_to_vtk(np.ascontiguousarray(field.transpose(2,1,0),dtype='f4').ravel(),deep=True))
    iso=vtk.vtkFlyingEdges3D();iso.SetInputData(im);iso.SetValue(0,level);iso.Update()
    largest=vtk.vtkPolyDataConnectivityFilter();largest.SetInputConnection(iso.GetOutputPort());largest.SetExtractionModeToLargestRegion()
    simple=vtk.vtkDecimatePro();simple.SetInputConnection(largest.GetOutputPort());simple.SetTargetReduction(reduction);simple.PreserveTopologyOn();simple.SplittingOff();simple.BoundaryVertexDeletionOff()
    clean=vtk.vtkCleanPolyData();clean.SetInputConnection(simple.GetOutputPort());clean.Update();out=clean.GetOutput()
    v=vtk_to_numpy(out.GetPoints().GetData()).astype(float);f=vtk_to_numpy(out.GetPolys().GetConnectivityArray()).reshape(-1,3).copy()
    if np.einsum('ij,ij->i',v[f[:,0]]-v.mean(0),np.cross(v[f[:,1]]-v.mean(0),v[f[:,2]]-v.mean(0))).sum()<0:f=f[:,::-1]
    return v,np.ascontiguousarray(f)
def main(key,input_path,output):
    lung={'A09':'A02','A10':'A03'}[key];data=np.load(input_path)
    def local(v,pose):
        return inverse(world(v,MOUNTS[lung][pose]),MOUNTS[key][pose])*1000
    a=np.vstack([local(data['v'+str(i)],'rest') for i in range(10)])
    b=np.vstack([local(data['p'+str(i)],'rest') for i in range(10)])
    c,d=a.mean(0),b.mean(0);growth=float(np.sum((a-c)*(b-d))/np.sum((a-c)**2))
    shift=d-growth*c
    pitch=.45;points=[];allfaces=[]
    for idx in range(10):
        v=data['v'+str(idx)];peak=data['p'+str(idx)];f=data['f'+str(idx)]
        for pose in ('rest','sit'):
            low=local(v,pose);high=local(peak,pose)
            for phase in (0.,.5,1.):
                points.append(((1-phase)*low+phase*high-phase*shift)/(1+(growth-1)*phase));allfaces.append(f)
    v=np.vstack(points);origin=v.min(0)-6;dims=tuple(np.ceil((v.max(0)+6-origin)/pitch).astype(int)+1)
    mask=np.zeros(dims,dtype=bool)
    for cloud,f in zip(points,allfaces):
        mask|=mask_from(triangulated(cloud,f),origin,pitch,dims)
        mark_faces(mask,origin,pitch,cloud,f)
    # Seal narrow segmentation seams before filling the outer envelope. Use distance in local millimetres.
    closed=distance_transform_edt(distance_transform_edt(~mask)*pitch<1.5)*pitch>1.38
    mask=binary_fill_holes(closed|mask)
    field=gaussian_filter((distance_transform_edt(~mask)-distance_transform_edt(mask))*pitch,.85)
    out={}
    for idx,gap in enumerate([.43,.68 if key=='A10' else 1.00]):
        vv,ff=surface(field,gap,pitch,origin,.60 if key=='A10' else .88)
        out['v'+str(idx)]=vv*.001;out['p'+str(idx)]=(growth*vv+shift)*.001;out['f'+str(idx)]=ff
    np.savez(output,**out)
    print('Pleura',key,'scale',growth,'pitch',pitch,'faces',[len(out['f'+str(i)]) for i in range(2)])
if __name__=='__main__':main(*sys.argv[1:])
