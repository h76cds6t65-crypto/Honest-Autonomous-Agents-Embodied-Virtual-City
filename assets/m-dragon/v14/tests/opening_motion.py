"""Recheck each wing opening against the bare body and both wings throughout the full action."""
from pathlib import Path
import bpy,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import geo
from meshcheck import Engine,Mesh,controls
p,lib,out=sys.argv[sys.argv.index('--')+1:];out=Path(out);out.mkdir(parents=True,exist_ok=True)
engine=Engine(lib);controls(engine);bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
names=['Body','Bodice',*[k+'.'+s for k in ['Wing_Bones','Wing_Membrane'] for s in 'LR']]
with bpy.data.libraries.load(str(Path(p).resolve())) as(src,dst):dst.objects=list(names)
for obj in bpy.data.objects:sc.collection.objects.link(obj)
sc.render.use_simplify=True;sc.render.simplify_subdivision=2
assert bpy.data.objects['Bodice'].modifiers.get('M14 | Open fabric edges')
for fr in range(1,98):
    sc.frame_set(fr);dg=bpy.context.evaluated_depsgraph_get()
    meshes={n:Mesh(engine,*geo(bpy.data.objects[n],dg)[:2]) for n in names}
    hits={k:engine.check(meshes['Bodice'],meshes[k]) for k in names if k!='Bodice'}
    (out/f'{fr:03d}.json').write_text(json.dumps(hits)+'\n');print(fr,hits,flush=True)
