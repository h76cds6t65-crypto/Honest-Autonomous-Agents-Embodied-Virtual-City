# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Check aggregate scope and consistency. The paired private traces verify causality."""
from copy import deepcopy
from pathlib import Path
import json

def verify(x):
    def need(ok):
        if not ok:raise ValueError('scope or consistency')
    need(x['phase']==1 and not x['phase_complete'] and x['clothing']=='FAIL')
    need(x['local_transfer']==x['actuator']=='PASS_WITH_SCOPE' and not x['calibrated'])
    need(all(x[k]=='NOT_RUN'for k in ('original_inner_mesh','biological_sensation','full_cup','resident','shear')))
    need(x['hz']==480 and x['signal_threshold']==.00003 and x['depth_mm']==[1,1])
    q=x['isolation']
    need(q['shared_code'] and q['site_count']==2 and q['cross_talk']==q['mismatches']==0 and q['guarded']==4)
    for k in ('a_only','b_only','quiet','both'):need(q[k]>0)
    need(sum(q[k]for k in ('a_only','b_only','quiet','both'))==720)
    for site in ('index','middle'):
        r=x[site]
        n,m,h=r['sustained'];need(n==0<m<h)
        need(0<r['rising'][0]<r['rising'][1] and r['falling']<0)
        need(r['peak_strains'][0]>0 and r['peak_strains'][1]>0)
        need(0<r['closed_peak_N']<r['open_peak_N'] and 0<r['closed_impulse_Ns']<r['open_impulse_Ns'])
        need(0<r['max_stroke_mm'][1]<r['max_stroke_mm'][0]==.05)
        need(0<max(r['trip_s'])<r['last_contact_s'][1]<r['last_contact_s'][0])
        need(max(r['trip_s'])-min(r['trip_s'])<=1/240)
        need(r['min_volume_ratio']>0 and r['max_gradient']<1 and r['rest_mm']<.001)
        need(r['resume']==414 and r['rejected']==8)
        s=r['mesh']
        need(min(s['compliant_area']['supports'])>1)
        need(1<s['compliant_area']['ratio']<min(s['compliant_nodes']['ratio'],s['rigid_nodes']['ratio']))
    need(x['index']['mesh']['rigid_nodes']['supports']==[1,1,1])

if __name__=='__main__':
    a=json.loads(Path(__file__).with_name('results.json').read_text())
    verify(a)
    bad=[('phase_complete',True),('clothing','PASS'),('resident','PASS'),('biological_sensation','PASS'),
         ('original_inner_mesh','PASS'),('full_cup','PASS'),('calibrated',True),('isolation.cross_talk',1),
         ('index.closed_peak_N',1),('index.resume',413),('middle.rising',[1,0]),('middle.sustained',[1,2,3])]
    for key,value in bad:
        x=deepcopy(a)
        node=x
        for k in key.split('.')[:-1]:node=node[k]
        node[key.split('.')[-1]]=value
        try:verify(x)
        except ValueError:continue
        raise RuntimeError('mutation passed '+key)
    print('PASS_WITH_SCOPE | 12 mutations rejected | uncalibrated | phase 1 open')
