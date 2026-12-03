from pathlib import Path
import bpy,json,hashlib
w=Path('work/M');p=Path('outputs/dragon-m13/Dragon_M_v13.blend').resolve()
with bpy.data.libraries.load(str(p),link=False) as (fr,to):
 to.images=list(fr.images);to.objects=['M13_Rig'];to.collections=['M13 | 104 organs']
r=to.objects[0];c=to.collections[0];rr=[]
for im in to.images:
 if im.source!='FILE':continue
 a=hashlib.sha256(im.packed_file.data).hexdigest();b=hashlib.sha256((w/'ref/textures'/im.name).read_bytes()).hexdigest();assert a==b;rr.append([im.name,im.packed_file.size,a])
q=dict(bones=len(r.data.bones),component_ids=len({o['component_id'] for o in c.all_objects if o.get('component_id')}),organ_collection_render_hidden=c.hide_render,packed_textures=rr);assert q['component_ids']==104 and q['bones']==30 and q['organ_collection_render_hidden'];(w/'qa/inventory.json').write_text(json.dumps(q));print(q)
