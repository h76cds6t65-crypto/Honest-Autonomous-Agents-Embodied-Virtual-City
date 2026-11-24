"""Rasterize triangular lumens in millimetres in a regular Cartesian inspection grid."""
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
from scipy.ndimage import distance_transform_edt

def surface(vertices,triangles):
    points=vtk.vtkPoints()
    points.SetData(numpy_to_vtk(np.ascontiguousarray(vertices,'f8'),deep=True))
    cells=vtk.vtkCellArray()
    offsets=np.arange(0,3*len(triangles)+1,3,dtype='i8')
    cells.SetData(numpy_to_vtkIdTypeArray(offsets,deep=True),numpy_to_vtkIdTypeArray(np.ascontiguousarray(triangles,'i8').ravel(),deep=True))
    pd=vtk.vtkPolyData();pd.SetPoints(points);pd.SetPolys(cells)
    return pd

def mask(vertices,triangles,origin,shape,h):
    pd=surface(vertices,triangles)
    dims=np.array(shape)[::-1]
    extent=(0,dims[0]-1,0,dims[1]-1,0,dims[2]-1)
    crop=vtk.vtkPolyDataToImageStencil();crop.SetInputData(pd);crop.SetOutputOrigin(*origin);crop.SetOutputSpacing(h,h,h)
    crop.SetOutputWholeExtent(*extent);crop.SetTolerance(1e-7)
    conv=vtk.vtkImageStencilToImage();conv.SetInputConnection(crop.GetOutputPort());conv.SetInsideValue(1);conv.SetOutsideValue(0);conv.SetOutputScalarTypeToUnsignedChar();conv.Update()
    out=vtk_to_numpy(conv.GetOutput().GetPointData().GetScalars()).reshape(shape)
    return out.astype(bool)

def deepest_shared(points,faces,center,half=5.,h=.15):
    """Position registered with the most clearance across all supplied poses, near the chosen landmark."""
    org=np.asarray(center)-half;shape=np.repeat(int(round(2*half/h))+1,3)
    dd=None
    for xyz in points:
        b=mask(xyz,faces,org,shape,h)
        # Treat the boundary of the search window as occupied tissue to avoid artificial clearances.
        b[[0,-1],:,:]=False;b[:,[0,-1],:]=False;b[:,:,[0,-1]]=False
        dist=distance_transform_edt(b)*h
        dd=dist if dd is None else np.minimum(dd,dist)
    idx=np.unravel_index(dd.argmax(),dd.shape)
    return org+np.array(idx)[::-1]*h,float(dd[idx])

def isosurface(scalar,origin,h,level=0.0,reduction=.65):
    image=vtk.vtkImageData();image.SetDimensions(*np.array(scalar.shape)[::-1]);image.SetOrigin(*origin);image.SetSpacing(h,h,h)
    image.GetPointData().SetScalars(numpy_to_vtk(np.ascontiguousarray(scalar,'f4').ravel(),deep=True))
    algo=vtk.vtkFlyingEdges3D();algo.SetInputData(image);algo.SetValue(0,level);algo.ComputeNormalsOff();algo.Update()
    clean=vtk.vtkCleanPolyData();clean.SetInputConnection(algo.GetOutputPort())
    tri=vtk.vtkTriangleFilter();tri.SetInputConnection(clean.GetOutputPort());tri.PassVertsOff();tri.PassLinesOff()
    dec=vtk.vtkDecimatePro();dec.SetInputConnection(tri.GetOutputPort());dec.SetTargetReduction(reduction);dec.PreserveTopologyOn();dec.SplittingOff();dec.BoundaryVertexDeletionOff();dec.Update()
    data=dec.GetOutput()
    return vtk_to_numpy(data.GetPoints().GetData()).copy(),vtk_to_numpy(data.GetPolys().GetConnectivityArray()).reshape(-1,3).copy()
