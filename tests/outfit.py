"""Check clothed body, garment layers, tail opening and wing/hair pairs in four native poses."""
import json,sys
from pathlib import Path
import numpy as np
from meshcheck import Engine,Mesh,controls
cache,lib,out=sys.argv[1:4];cache,out=Path(cache),Path(out)
eng=Engine(lib);controls(eng)
core=['Blouse','Bodice','Corset','Skirt','Apron','Collar','Stockings','Shoe.L','Shoe.R',*[p+'.'+s for p in ('Sleeve_Puff','Sleeve_Bishop','Sleeve_Cuff') for s in 'LR']]
pairs=[('Body',n) for n in core]+[('Apron','Skirt'),('Blouse','Placket'),('Tail','Skirt'),('Tail','Skirt_Ruffles_White'),('Tail','Skirt_Ruffles_Black')]+[(k+'.'+s,'Hair_Back') for k in ('Wing_Bones','Wing_Membrane') for s in 'LR']
result={}
for fr in [1,25,49,73]:
    items={}
    for k in sorted({k for pair in pairs for k in pair}):
        with np.load(cache/'dress'/str(fr)/(k+'.npz')) as a:items[k]=Mesh(eng,a['v'],a['f'])
    result[fr]={x+'/'+y:eng.check(items[x],items[y]) for x,y in pairs}
out.write_text(json.dumps(result,indent=1)+'\n')
