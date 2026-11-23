"""Repair only the original FJ2405 right portal vein using a closed occupancy envelope."""
import sys
from pathlib import Path
import numpy as np
if __name__=='__main__' and '--' in sys.argv:
    import bpy
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from common import BASE,SPEC,evaluated,faces
    bpy.ops.wm.open_mainfile(filepath=str(BASE/'models'/SPEC['B11']['file']),load_ui=False)
    ob=bpy.context.scene.objects['right portal vein_FJ2405']
    np.savez(sys.argv[-1],v=evaluated(ob),f=faces(ob.data))
elif __name__=='__main__':
    from scipy.ndimage import gaussian_filter, binary_fill_holes,distance_transform_edt
    from pleura_surface import triangulated, mask_from,mark_faces,surface
    src=np.load(sys.argv[1]);v=src['v']*1000;f=src['f'];pitch=np.max(np.ptp(v,axis=0))/230
    origin=v.min(0)-pitch*7;dims=tuple(np.ceil((v.max(0)+pitch*7-origin)/pitch).astype(int)+1)
    mask=mask_from(triangulated(v,f),origin,pitch,dims);mark_faces(mask,origin,pitch,v,f)
    closed=distance_transform_edt(distance_transform_edt(~mask)<2.2)>2.05
    mask=binary_fill_holes(mask|closed)
    field=gaussian_filter(distance_transform_edt(~mask)-distance_transform_edt(mask),1.05)
    vv,ff=surface(field,0.05,pitch,origin,.57);np.savez(sys.argv[2],v=vv*.001,f=ff)
