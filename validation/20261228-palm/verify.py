# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Audit published scalars only. The private Blender runs are separate."""
import json,math
from pathlib import Path
from copy import deepcopy
def require(ok):
    if not ok: raise ValueError('measurement or scope mismatch')
def check(d):
    rows=d['rows']
    require(d['tolerance_mm']==.01 and d['rate_hz']==30 and d['paired_frames']==49)
    require([r[0]for r in rows]==list(range(1,50)))
    for i,palm,digit,area,y,inside in rows:
        require(all(map(math.isfinite,[palm,digit,area])) and palm>=0 and inside==0 and digit>.01)
        if 11<=i<=39:
            require(0<=palm<=.01 and 2.510<area<2.512)
            u=max(0,min(1,(i-18)/14))
            require(y is not None and abs(y-40*u*u*(3-2*u))<.002)
        else:
            require(palm>.01 and y is None and area==0)
    require(all(rows[i][1]>rows[i+1][1] for i in range(10)))
    require(all(rows[i][1]<rows[i+1][1] for i in range(38,48)))
    require([k[0] for k in d['loose_frill_controls']]==[1,11,25,39,49])
    require(all(k[1]>0 for k in d['loose_frill_controls']))
    require([k[0] for k in d['v06_control_frame_digit_mm'] if 0<=k[1]<=.01]==[131,145,159])
    a,b=d['frame25_free_then_gather']
    require(a['scene_meshes']==b['scene_meshes']==82 and a['desk_tri']==d['loose_frill_controls'][2][1]==1229 and b['desk_tri']==0)
    require(a['skin']==b['skin']==212 and b['self_pairs']-a['self_pairs']==482)
    require(b['between']-a['between']==26 and b['bishop_self']-a['bishop_self']==927)
    require(d['clothing']=='FAIL' and d['scope']=='PASS_WITH_SCOPE' and d['adopted'] is False)
    require(d['force']==d['full_continuous_contact']=='NOT_RUN')
if __name__=='__main__':
    d=json.loads(Path(__file__).with_name('results.json').read_text(encoding='utf-8'))
    check(d)
    for i in range(8):
        x=deepcopy(d)
        if i==0:x['rows'].pop()
        if i==1:x['rows'][24][3]=0
        if i==2:x['rows'][28][1]=-.0001
        if i==3:x['rows'][29][4]+=1
        if i==4:x['rows'][7][5]=1
        if i==5:x['clothing']='PASS'
        if i==6:x['rows'][31][2]=.001
        if i==7:x['adopted']=True
        try:check(x)
        except (ValueError,TypeError):continue
        raise AssertionError(i)
    print('PASS_WITH_SCOPE | 49 scalar rows, 8 negative controls | clothing FAIL')
