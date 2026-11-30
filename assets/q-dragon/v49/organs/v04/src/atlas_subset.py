"""Extract the six attributed OBJ records used by the tear apparatus."""
from pathlib import Path
import sys
from zipfile import ZipFile
import numpy as np
def prepare(src,dst):
    data={}
    with ZipFile(src) as archive:
        index={Path(p).stem:p for p in archive.namelist() if p.endswith('.obj')}
        for code in ('FJ1299','FJ1350','FJ1309','FJ1360','FJ1302','FJ1353'):
            lines=archive.read(index[code]).splitlines()
            data['v_'+code]=np.array([[float(v) for v in row.split()[1:4]] for row in lines if row.startswith(b'v ')],dtype=np.float32)
            data['f_'+code]=np.array([[int(v.split(b'/')[0])-1 for v in row.split()[1:]] for row in lines if row.startswith(b'f ')],dtype=np.int32)
    target=Path(dst)
    if target.is_file():
        with np.load(target) as before:
            for k,v in data.items():
                assert np.array_equal(before[k],v) or np.allclose(before[k],v,rtol=0,atol=.00005)
                data[k]=before[k]
    np.savez_compressed(target,**data)
if __name__=='__main__':prepare(*sys.argv[1:])
