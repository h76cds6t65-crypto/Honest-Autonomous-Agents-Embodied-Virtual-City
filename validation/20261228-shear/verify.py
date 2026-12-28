# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Audit the aggregate, not a substitute for the private replay."""
from copy import deepcopy
from pathlib import Path
import json,math

def verify(x):
    def need(flag):
        if not flag:raise ValueError('scope or evidence mismatch')
    need(x['engineering']=='PASS_WITH_SCOPE' and x['evidence']=='VERIFIED_OFFLINE')
    need(x['actual_inner_attachment']=='BLOCKED' and x['clothing']=='FAIL' and not x['phase_complete'])
    need(not x['calibrated'] and x['resident']==x['free_cup']=='NOT_RUN')
    t=x['trials']
    need(len(t)==24 and x['sample_total']==sum(v['samples'] for v in t.values())==17640)
    need(all(v['samples']==v['hz']*3//2 and v['slide_windows']+v['coupled_windows']+v['mixed_windows']==20 for v in t.values()))
    need(all(not t[k]['events']for k in ['still','air','quiet_middle','passive','smooth','single_live','small']))
    need(t['air']['peak_normal_N']==t['quiet_middle']['peak_normal_N']==0)
    need(t['smooth']['friction_J']==t['smooth']['peak_abs_shear_N']==0)
    need(t['smooth']['unknown']==t['passive']['unknown']==20)
    need(t['drag']==t['cut'] and t['drag']['missed_windows']==t['drag']['spurious_windows']==0)
    need(t['drag']['slide_windows']==7 and t['drag']['mixed_windows']==4)
    for k,sign in [('drag',1),('reverse',-1),('middle',1),('shifted',-1),('slow',1),('dual',1)]:
        evt,=t[k]['events']
        need(evt['direction']==sign and .45<evt['on_s']<evt['returned_s']<=.95)
    need(t['shifted']['events'][0]['on_s']>t['drag']['events'][0]['on_s'])
    for k,a,b in [('feedback','feedback','cut'),('noisy_feedback','dual_live','dual_cut')]:
        res=x[k]
        need(res['trigger_sample']+1==res['first_changed_sample'] and res['trigger_s']==res['trigger_sample']/480)
        need(res['trigger_s']==t[a]['events'][0]['on_s'] and 0<t[a]['friction_J']<t[b]['friction_J'])
        need(0<res['slip_reduction']<1 and math.isclose(res['slip_reduction'],1-t[a]['weighted_abs_slip_mm']/t[b]['weighted_abs_slip_mm']))
    need(x['passive_rate']==dict(flagged=0,sliding_windows=7))
    need(x['fault']==dict(guarded_unknown=5,raw_false_windows=4))
    a=x['selective_replay']
    need(a['late_outer_false_before']==5 and a['late_outer_false_after']==0 and a['data_guard_replayed_only'])
    need(a['caught']==a['data_faults']==42 and a['max_delay_ms']<=25)
    need(not any(a['silent_channels'].values()) and a['invert_deep']==[dict(r,direction=-r['direction'])for r in t['drag']['events']])
    m=x['mechanics']
    need(m['cone_error_N']<1e-13 and m['max_excess_J']<=1e-14 and m['min_dissipation_J']>=-1e-16)
    need(m['max_fixed_point_error_m']<=1e-14 and m['min_determinant']>0 and m['normal_regression_N']<1e-10)
    need(x['restarted_steps']==419 and x['replayed_site_pairs']==720 and x['scan']['middle_under_nail']==29)
    q=x['noise_offline']
    for level in q.values():
        for name,l in level.items():
            need(len(l)==2 and all(0<=v['correct']<=100 and 0<=v['abstained']<=100 for v in l))
            if name in ('small','still'):need(all(v['false_alarm']==0 for v in l))
    need([a['correct']for a in q['2e-06']['drag']]==[23,99])
    need(q['5e-06']['drag'][1]['correct']==57)

if __name__=='__main__':
    original=json.loads(Path(__file__).with_name('results.json').read_bytes())
    verify(original)
    bad={'phase_complete':True,'clothing':'PASS','calibrated':True,'actual_inner_attachment':'PASS',
         'feedback.first_changed_sample':288,'trials.reverse.events':[],
         'mechanics.min_determinant':-1,'trials.still.events':[1],
         'noisy_feedback.slip_reduction':1,'selective_replay.late_outer_false_before':0,
         'passive_rate.flagged':7,'fault.raw_false_windows':0,'free_cup':'PASS','restarted_steps':0}
    for path,value in bad.items():
        y=deepcopy(original)
        obj=y
        *keys,last=path.split('.')
        for key in keys:obj=obj[key]
        obj[last]=value
        try:verify(y)
        except ValueError:continue
        raise RuntimeError(path)
    print('PASS_WITH_SCOPE | aggregate and',len(bad),'negative checks | limited to local bench')
