# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Check the aggregate without redistributing model or sensor samples."""
import json,math
from pathlib import Path
def verify(a):
    def need(test):
        if not test:raise ValueError('evidence or scope mismatch')
    need(a['evidence']=='VERIFIED_OFFLINE' and a['local_pairing']==a['closed_loop']=='PASS_WITH_SCOPE')
    need(a['clothing']==a['all_pressure_slip']==a['full_pad']=='FAIL' and a['phase_complete'] is False)
    need(all(a[k]=='NOT_RUN' for k in ['free_cup','resident','physiology','full_body']))
    need(a['controls_unchanged']==35 and a['frames']==[1,25,51,78,131])
    t=a['trials']
    need(len(t)==73 and a['steps']==sum(r['samples']for r in t.values())==53880)
    for r in t.values():
        need(r['clear_end'] and r['false_release']==0 and r['max_energy_excess_J']<=1e-14
             and r['max_error_m']<=1e-14 and r['max_cone_error_N']<1e-13)
        need(0<=r['advisory_hit']<=r['slide_windows']<=20 and 0<=r['hit']<=r['slide_windows'])
        need(all(math.isfinite(v)for v in r.values() if type(v)==float))
    need(sum(x['false_release'] for x in a['before'].values())==4)
    for site,hits,near in [('index',2807,81),('middle',3228,353)]:
        g=a['geometry'][site]
        need(g['valid']==hits<g['total']==4225 and g['near_depth_mm']['count']==g['near']==near)
        need(g['min_normal_dot']>0 and g['near_depth_mm']['min']>0)
        rows={k[len(site)+1:]:v for k,v in t.items() if k.startswith(site+'_')}
        for mode in ['press_off','drag_off','fast_off','slow_off','extra_leave_back','extra_leave_still']:
            r=rows[mode]
            need(.5<r['first_inactive_after_load']<r['first_release']<=.95 and r['release_no_force']>0)
        need(sum(r['first_release'] is not None for r in rows.values())==6)
        for fault in ['drop','freeze','probe','route']:
            key=site+'_'+fault
            safety=a['safety'][key]
            cut,live=rows[fault+'_cut'],rows[fault+'_live']
            need(live['brake_reason']=='FAULT' and live['fault']==cut['fault'] and cut['brake_s'] is None)
            need(.525<=live['brake_s']<safety['first_changed_s']<safety['stopped_s']<=.575)
            need(live['slip_mm']<cut['slip_mm'] and live['end_mm']<cut['end_mm']==.14)
        need(rows['drop_live_retry']['brake_reason']=='SLIDE' and rows['drop_live_retry']['brake_s']==.625)
        need(rows['live']['slip_mm']<rows['drag_steady']['slip_mm'])
        need(rows['constant']['normal_700_uN']>rows['drag_steady']['normal_700_uN'])
        need(rows['drag_down']['normal_700_uN']<rows['drag_steady']['normal_700_uN']<rows['drag_up']['normal_700_uN'])
    extra=[v for k,v in t.items()if '_extra_' in k]
    need(len(extra)==16 and [sum(v[k]for v in extra) for k in
         ['slide_windows','hit','advisory_hit','advisory_spurious']]==[51,10,29,0])
    need(t['middle_drag_trace']['advisory_hit']==0<t['middle_drag_trace']['slide_windows'])
    need(t['middle_drag_up']['hit']==0<t['middle_drag_up']['advisory_hit'])
    need(t['index_half_rate']['first_slide']==t['index_fine']['first_slide']==t['index_twice_rate']['first_slide']==.625)
if __name__=='__main__':
    a=json.loads(Path(__file__).with_name('results.json').read_text())
    verify(a)
    from copy import deepcopy
    for path,value in [(('phase_complete',),True),(('trials','index_drop_live','end_mm'),.14),
                       (('trials','index_drag_light','false_release'),1),(('geometry','middle','near'),4225)]:
        bad=deepcopy(a)
        z=bad
        for k in path[:-1]:z=z[k]
        z[path[-1]]=value
        try:verify(bad)
        except ValueError:continue
        raise AssertionError(path)
    print('PASS_WITH_SCOPE | local pairing, eight brakes, 12 releases, slide misses retained, four negative controls')
