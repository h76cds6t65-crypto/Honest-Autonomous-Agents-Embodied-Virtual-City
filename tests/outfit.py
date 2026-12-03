from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()/'work/M/src'))
from qa_common import *
pairs=[('Body',k) for k in ['Blouse','Bodice','Corset','Skirt','Apron','Collar','Stockings','Shoe.L','Shoe.R','Sleeve_Puff.L','Sleeve_Puff.R','Sleeve_Bishop.L','Sleeve_Bishop.R','Sleeve_Cuff.L','Sleeve_Cuff.R']]+[('Apron','Skirt'),('Blouse','Placket'),('Tail','Skirt'),('Tail','Skirt_Ruffles_White'),('Tail','Skirt_Ruffles_Black')]+[(k,'Hair_Back') for k in ('Wing_Bones.L','Wing_Bones.R','Wing_Membrane.L','Wing_Membrane.R')]
for lab,p,fs in [('v12b',W/'ref/Dragon_Large_v12b.blend',[1]),('v13',OUT/'Dragon_M_v13.blend',[1,25,49,73])]:
 if lab=='v12b' and not p.exists():continue
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
 names={k for pair in pairs for k in pair}
 with bpy.data.libraries.load(str(p),link=False) as (src,dst):dst.objects=list(names)
 for o in list(bpy.data.objects):sc.collection.objects.link(o)
 sc.render.use_simplify=True;sc.render.simplify_subdivision=2
 for frame in fs:
  sc.frame_set(frame);d={k:geo(bpy.data.objects[k]) for k in names};assert all(len(z[1]) for z in d.values())
  res={a+' / '+b:crosses(d[a],d[b]) for a,b in pairs};(W/'qa'/f'outfit_{lab}_{frame}.json').write_text(json.dumps(res,indent=1));print(lab,frame,{k:v for k,v in res.items() if v},flush=True)
