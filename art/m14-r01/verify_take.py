# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Sample all keys and verify representative evaluated endpoints on a new load."""
import bpy as b,sys,hashlib,json,math
from pathlib import Path
s=b.context.scene;D=b.data
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import render,portrait
output=Path(sys.argv[sys.argv.index('--')+1]);assert not D.libraries and not b.context.preferences.filepaths.use_scripts_auto_execute
assert s.render.fps==24 and s.frame_start==1 and s.frame_end==132
a=s.animation_data.action
fc=[f for layer in a.layers for strip in layer.strips for bag in strip.channelbags for f in bag.fcurves]
assert len(fc)==10
curves={f.data_path[2:-2]:f for f in fc}
values=[{k:round(f.evaluate(i),6) for k,f in curves.items()} for i in range(1,133)]
assert not any(values[0].values()) and values[-1]==values[0]
assert all(0<=x<=1 and math.isfinite(x) for row in values for x in row.values())
assert abs(max(r['M14 Blink'] for r in values)-.925)<1e-6
audit={}
for name,fr in [('Blink',16),('Thought',26),('Inquire',47),('Surprise',62),('Smile',88),('Speech',91),('Rest',132),('Rest',1)]:
 s.frame_set(fr);expected=values[fr-1]
 assert all(abs(s[n]-v)<1.e-5 for n,v in expected.items())
 if name!='Rest':
  assert s['M14 '+name]>.01
  obj=D.objects['Body' if name in ('Smile','Speech','Blink') else 'Eyebrows']
  target=next(h for h in obj.data.shape_keys.key_blocks if h.name.startswith(name))
  assert abs(target.value-s['M14 '+name])<1.e-4,(name,target.value)
 audit[fr]=name
assert D.objects['Body'].data.shape_keys.key_blocks[1].value==1
report=dict(blender=b.app.version_string,sha256=hashlib.sha256(Path(D.filepath).read_bytes()).hexdigest(),libraries=len(D.libraries),image_files_unpacked=[i.name for i in D.images if i.source=='FILE' and not i.packed_file],action=a.name,fps=24,frames=132,pose_samples=audit,key_count=sum(len(f.keyframe_points) for f in fc),range_check='all 132 frames, 10 curves, neutral endpoints',values=values)
output.write_text(json.dumps(report,ensure_ascii=False,indent=1)+'\n')
print('PASS',report['sha256'],report['key_count'],flush=True)
if len(sys.argv)>sys.argv.index('--')+2:
 root=Path(sys.argv[-1]);root.mkdir(exist_ok=True)
 render(root/'Back.png',180,0,2.12,(.00826,0,.95),(290,440),4)
 render(root/'Side.png',-45,0,.307,(0,-.006,1.683),(320,352),4)
 render(root/'R01b.png',18,4,.468,(0,.008,1.714),(540,666),9)
 portrait()
 for frame in [16,26,47,62,88,91]:
  s.frame_set(frame)
  render(root/('Take_%03d.png'%frame),10,0,.237,(0,-.042,1.68),(256,270),4)
