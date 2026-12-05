"""Write evaluated triangle geometry and material identities, in shared world coordinates."""
import bpy, re, json, sys, numpy as np
from pathlib import Path
model,cache,mode,*frames=sys.argv[sys.argv.index('--')+1:]
cache=Path(cache);model=Path(model).resolve()
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import geo
bare={'Body','Tail',*[f'{p}.{s}' for p in ('Eye','Ear','Horn','Wing_Bones','Wing_Membrane') for s in 'LR']}
walls={'M13 | Inner skin':'Inner','M13 | Outer envelope':'Outer'}
sheets={'M14 | Wing collision sheet.'+s:'Sheet.'+s for s in 'LR'}
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
with bpy.data.libraries.load(str(model),link=False) as(src,dst):
    names=[n for n in src.objects if (re.match(r'M13 [A-HJR]\d\d ',n) if mode=='organs' else n in bare|walls.keys()|sheets.keys() if mode=='surface' else not n.startswith(('M13','M14')))]
    dst.objects=list(names)
for o in list(bpy.data.objects):
    if o.name not in sc.objects:sc.collection.objects.link(o)
sc.render.use_simplify=True;sc.render.simplify_subdivision=2
for fr in map(int,frames):
    sc.frame_set(fr);dg=bpy.context.evaluated_depsgraph_get()
    d=cache/mode/str(fr);d.mkdir(exist_ok=True,parents=True);meta={}
    for name in sorted(names):
        o=bpy.data.objects[name]
        if o.type!='MESH' or (mode=='dress' and o.hide_render):continue
        key=o.get('component_id') or walls.get(name) or sheets.get(name) or name
        v,f,mi=geo(o,dg)
        np.savez(d/(key+'.npz'),v=v,f=f,mi=mi)
        mat=o.evaluated_get(dg).material_slots
        meta[key]={'name':name,'colors':[list(s.material.diffuse_color)[:3] if s.material else [.7]*3 for s in mat], 'materials':[s.name for s in mat]}
    assert mode!='organs' or len(meta)==104
    (d.parent/'objects.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1));print(mode,fr,len(meta),flush=True)
