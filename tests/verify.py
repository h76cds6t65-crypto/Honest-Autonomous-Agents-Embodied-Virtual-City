from pathlib import Path
import json
q=Path('work/M/qa')
def read(k):return json.loads((q/(k+'.json')).read_text())
issues=[]
for fr in (1,25,49,73):
 a=read('organs_%03d'%fr)
 assert len(a)==104
 for k,v in a.items():
  if any(v.get(c,0)>0 for c in ('zero_area_triangles','crossing_pairs','outside_islands','max_outward_mm','max_mm')) or not v.get('same_triangles',True):issues.append([fr,k,v])
 d=read('outfit_v13_'+str(fr));assert len(d)==24
 issues.extend([fr,k,n] for k,n in d.items() if n)
p=read('pressure');r=p['frames'];assert [x['frame'] for x in r]==list(range(97,148))
for row in r:
 if row['crossing_pairs'] or row['outside_islands']:issues.append(row)
assert p['fixture']['continuous_with_exterior']
hold=[a for a in r if 108<=a['frame']<=119]
assert min(a['peak_mm'] for a in hold)>1 and r[-1]['peak_mm']<.05 and all(a['free_crosses']>0 for a in r if a['free_crosses'] is not None)
print(json.dumps({'four_pose_component_checks':416,'clothing_pair_checks':96,'pressure_frames':len(r),'exceptions':issues},ensure_ascii=False,indent=1))
if issues:raise SystemExit(1)
