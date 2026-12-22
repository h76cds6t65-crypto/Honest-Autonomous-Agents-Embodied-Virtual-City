# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Verify the published, aggregate evidence. The private replay additionally reconstructs surfaces."""
import json,copy
from pathlib import Path
def check(q):
 assert __debug__ and q['evidence']=='VERIFIED_OFFLINE' and q['acceptance']=='FAIL' and q['promotion'] is False
 d=q['baseline'];assert (d['initial'],d['reopen'],d['matching_pairs'])==(147,147,147*44)
 assert d['raw_mesh_diff']==d['oriented_equivalent_archived']+d['unresolved_legacy_pairs']==98 and d['unresolved_legacy_frames']==43
 c=q['coverage'];a,b=map(set,[c['previous'],c['added']]);assert not a&b and len(a)==23 and len(b)==13
 assert len(a|b)==c['all_44']==36 and c['remaining']==111 and c['initial_pairs_added']==0
 assert b<=set(q['r05_reopen']['frames']) and set(c['rechecked_old'])<=a
 for name,n in [('r05_reopen',14),('ablation_reopen',3)]:
  r=q[name];assert len(set(r['frames']))==n and r['counts']==n*44 and not r['unresolved']
  assert r['raw_equal']+len(r['mapped'])==n*9 and all(t['vertices']>0 and t['triangles']>0 for t in r['mapped'])
 rows=q['window'];assert [t['frame'] for t in rows]==list(range(85,96))
 assert [sum(t['body'][i] for t in rows) for i in range(3)]==[224,224,0]
 assert [sum(t['bow'][i] for t in rows) for i in range(3)]==[832,932,713]
 assert sum(t['added'] for t in rows)==295 and sum(t['removed'] for t in rows)==514
 for t in rows:
  assert t['bow'][1]-t['removed']+t['added']==t['bow'][2] and t['self']>0 and t['body'][2]==t['unresolved_0_1']==0
  assert t['unchanged_self_pairs'] and not t['extra_other_interactions'] and t['area_change']<=.15 and t['max_edge_mm']<=.5
 assert rows[5]['degenerate']==4 and rows[5]['bow']==[71,84,64]
 assert [t['start'] for t in q['motion']]==list(range(85,95)) and q['motion'][5]['over_1mm']==1864
 ramp=q['ramp'];assert ramp['paired_pass'] and not ramp['adopted'] and ramp['before']==q['motion'][:3]
 assert [t['over_1mm'] for t in ramp['after']]==[0,348,446]
 assert all(t['local_pass'] and t['fresh']['local_pass'] and t['same_face_sets'] for t in ramp['trials'])
 su=q['support'];assert [sum(t['over_1mm'] for t in su[k]) for k in ('before','after')]==[7246,188]
 assert [a['violations'] for a in q['frill']]==[18,29,38]
 assert all(t['count_filter'] and not t['pair_filter'] and not t['remaining_violations'] for t in q['frill'])
 assert q['static_sample']['mesh_instances_checked']==18
if __name__=='__main__':
 q=json.loads(Path(__file__).with_name('results.json').read_text());check(q)
 for key in ['coverage','window','ramp','baseline','frill','acceptance']:
  bad=copy.deepcopy(q)
  if key=='coverage':bad[key]['added'][0]=90
  if key=='window':bad[key][5]['added']+=1
  if key=='ramp':bad[key]['after'][1]['over_1mm']=0
  if key=='baseline':bad[key]['unresolved_legacy_pairs']=0
  if key=='frill':bad[key][1]['pair_filter']=True
  if key=='acceptance':bad[key]='PASS'
  try:check(bad)
  except AssertionError:continue
  raise AssertionError('negative accepted '+key)
 print('PASS | aggregate consistency and 6 negative controls. Garment acceptance FAIL.')
