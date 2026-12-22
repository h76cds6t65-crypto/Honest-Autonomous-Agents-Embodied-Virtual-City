# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Check internal consistency of this published evidence. No claim of geometric replay."""
import json,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
def verify():
 a=json.loads((here/'reopen.json').read_text())
 q=json.loads((here/'stage.json').read_text())
 assert hashlib.sha256((here/'reopen.json').read_bytes()).hexdigest()==q['receipt_sha256']
 assert a['sha256']==q['R01'] and a['libraries']==0 and not a['images_external']
 assert a['bones']==30 and a['body_control_vertices']==68500 and a['protected_vertices']==53529
 assert len(a['properties'])==11 and all(a['properties'].values())
 assert a['max_AB_mm']>0
 for c in list(a['cage'].values())+a['blink_sweep_A']:
  assert c['head_self']==a['basis_head_crossings']+c['added']-c['removed']
 assert all(c['protected_max_mm']==0 for c in a['cage'].values())
 sweep={row['value']:row['head_self'] for row in a['blink_sweep_A']}
 assert len(sweep)==13 and sweep[0]==a['cage']['A']['head_self'] and sweep[.925]==1334 and sweep[1]==1468
 rows=q['sleeve']['rows'];assert len(rows)==6 and {r['frame'] for r in rows}=={90,107,108,109,131,160}
 assert all(r['count_matches']==44 for r in rows)
 assert sum(r['count_matches'] for r in rows)==264
 assert q['sleeve']['unique_coverage']==23 and q['sleeve']['unique_coverage']+q['sleeve']['remaining']==147
 assert sorted(r['frame'] for r in rows if r['regression'])==[90,131,160]
 assert sum(t['tests'] for t in q['sleeve']['trials'])==48
 assert sum(len(t['flipped_when_counts_ok']) for t in q['sleeve']['trials'])==8
 assert not q['approved'] and not q['physics_replaced']
 assert q['take']['frames']==132 and q['take']['fps']==24
 b=json.loads((here/'blink.json').read_text())
 assert b['R01c']==q['R01c'] and b['R01b']==q['R01b'] and not b['approval']
 r=b['active']
 assert len(r)==len(set(v[0] for v in r))==19 and all(0<v[0]<=132 and v[1]>0 and v[2]>v[3] and v[8]==0 for v in r)
 assert sum(v[5]>v[4] for v in r)==15 and sum(v[7]>v[6] for v in r)==6
 assert [v[2:8]for v in r if v[0]==16]==[[3687,1042,889,216,75,0]]
 fr=q['sleeve']['frill_vs_pre']
 assert [row['tri_violations'] for row in fr]==[18,29,38]
 assert [round(row['quad_side_max_ratio'],3) for row in fr]==[1.035,1.108,1.164]
 print('PASS | R01c blink regressions, skin/frill separation')
 print('PASS | receipts, protected region, crossing identities, blink sweep, sleeve and take counts')
if __name__=='__main__':verify()
