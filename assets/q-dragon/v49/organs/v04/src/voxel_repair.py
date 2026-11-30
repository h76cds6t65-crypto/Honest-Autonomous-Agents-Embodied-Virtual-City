"""Fallback for unresolved folded tissue. Retain all surface components and source apertures."""
import sys
from pathlib import Path
import numpy as np
import vtk
from scipy.ndimage import binary_fill_holes, gaussian_filter, distance_transform_edt
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy

def envelope(v, f, closed, resolution, reduction, detail_mode=0):
    pitch = float(np.ptp(v, axis=0).max() / resolution)
    origin = v.min(0) - 5 * pitch
    size = np.ceil((v.max(0) - origin) / pitch).astype(int) + 6
    mask = np.zeros(tuple(size), dtype=bool)
    tri = v[f]
    longest = np.linalg.norm(tri - np.roll(tri, 1, axis=1), axis=2).max(1)
    divisions = np.maximum(1, np.ceil(longest / (.48 * pitch)).astype(int))
    for n in np.unique(divisions):
        indices = np.flatnonzero(divisions == n)
        i, j = np.triu_indices(n + 1)
        u, w = i / n, (j - i) / n
        for part in np.array_split(indices, max(1, (len(indices)*len(i)+149999)//150000)):
            t = tri[part]
            xyz = t[:, 0, None] + u[None, :, None]*(t[:, 1, None]-t[:, 0, None]) + w[None, :, None]*(t[:, 2, None]-t[:, 0, None])
            idx = np.rint((xyz.reshape(-1,3)-origin)/pitch).astype(int)
            mask[tuple(idx.T)] = True
    if closed:
        mask = binary_fill_holes(mask)
    level=.25631 if detail_mode==2 else .36237
    field = gaussian_filter(mask.astype(np.float32), .63)
    if detail_mode==1:
        field=gaussian_filter((distance_transform_edt(mask)-distance_transform_edt(~mask)).astype('f4'),.52)
        level=-.5719
    im = vtk.vtkImageData()
    im.SetDimensions(*size); im.SetOrigin(*origin); im.SetSpacing(pitch,pitch,pitch)
    im.GetPointData().SetScalars(numpy_to_vtk(np.ascontiguousarray(field.T).ravel(),deep=True))
    iso = vtk.vtkFlyingEdges3D(); iso.SetInputData(im); iso.SetValue(0, level); iso.Update()
    output = iso.GetOutput()
    if reduction:
        dec = vtk.vtkDecimatePro(); dec.SetInputData(output); dec.SetTargetReduction(reduction)
        dec.PreserveTopologyOn(); dec.SplittingOff(); dec.BoundaryVertexDeletionOff(); dec.Update()
        output = dec.GetOutput()
    pts = vtk_to_numpy(output.GetPoints().GetData()).astype(float)
    idx = vtk_to_numpy(output.GetPolys().GetConnectivityArray()).reshape(-1,3).copy()
    return pts, idx, pitch

if __name__ == '__main__':
    src=np.load(sys.argv[1])
    v,f,p=envelope(src['v'],src['f'],bool(src['closed']),int(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]))
    np.savez(sys.argv[2],v=v,f=f,pitch=p)
