# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Aggregate checks. Private recordings are required for full model replay."""
from pathlib import Path
from copy import deepcopy
import json,math


def verify(s):
    def need(ok):
        if not ok:raise ValueError('scope or measurement mismatch')
    need(s['status']=='VERIFIED_OFFLINE' and s['local']=='PASS_WITH_SCOPE' and not s['phase_complete'])
    need(s['physiology']==s['resident']==s['active_control']=='NOT_RUN')
    need(s['frictionless']==s['clothing']=='FAIL')
    for k,n in [('history',46),('prior16',16),('new30',30)]:
        r=s[k]
        need(r['trials']==n and r['ticks']==720*n)
        need(sum(r[i]['count']for i in ('slide','coupled','mixed'))==20*n)
        need(sum(v[0] for v in r['matches_by_state'].values())==720*n)
        need(sum(v[0]-v[1] for v in r['matches_by_state'].values())==r['wrong_load'])
        need(0<r['loaded_quiet']['count']<=r['coupled']['count'] and r['coupled']['hits']==r['false_release']==0)
        for j in ('area_mae_mm2','scalar_mae_mm2'):
            need(math.isclose(r[j],sum(r[a][j]*r[a]['active'] for a in ['index','middle'])/r['active']))
    need(s['history']['slide']==dict(count=141,hits=137,prev=47,watch=85))
    need(s['prior16']['slide']==dict(count=51,hits=49,prev=10,watch=29))
    need(s['new30']['wrong_load']==211 and s['firm_index']['HOLD/LIGHT']==189)
    t=s['events']['middle_drag_trace']
    need(t['slide']==dict(count=5,hits=5,prev=0,watch=0) and t['wrong_load']==0)
    need([307,'GAP'] in t['reference'] and [336,'RECONTACT'] in t['events'])
    for f in ('index','middle'):
        for gap,events in [('short',['ONSET','RECONTACT','RELEASE']),('long',['ONSET','RELEASE','ONSET','RELEASE'])]:
            need([e[1]for e in s['events'][f+'_new_'+gap+'_gap']['events']]==events)
        z=s['zero'][f]
        need(z['identical'] and z['slip_mm'][1]-z['slip_mm'][0]>.1)
    q=s['quality']
    for group,counts in [('old',[141,137,137]),('new30',[175,112,131]),('blind12',[48,12,45]),
                         ('frictionless',[40,0,0]),('low',[21,0,19]),('weak4',[36,0,33])]:
        need(q[group]['slide']==counts and q[group]['coupled'][1:]==[0,0])
    need(q['new30']['mixed']==[115,3,3] and q['blind12']['mixed']==[97,2,2])
    need(s['blank_noise']['1e-06']['false']==[1701,0] and s['blank_noise']['1e-06']['missed']==[8,241])
    e=s['bench_max']
    need(e['max_error_m']<=1e-14 and e['max_cone_error_N']<=1e-13 and e['max_energy_excess_J']<=1e-14)


if __name__=='__main__':
    s=json.loads(Path(__file__).with_name('results.json').read_text())
    verify(s)
    for path,x in [('phase_complete',True),('frictionless','PASS'),('resident','PASS'),
                   ('quality/blind12/slide',[48,12,48]),('blank_noise/1e-06/missed',[8,0]),
                   ('zero/middle/identical',False),('new30/wrong_load',0)]:
        bad=deepcopy(s)
        root=bad
        *parts,key=path.split('/')
        for p in parts:root=root[p]
        root[key]=x
        try:verify(bad)
        except ValueError:continue
        raise AssertionError(path)
    print('PASS_WITH_SCOPE | 46 prior, 30 challenge, 12 follow-up, seven negative controls')
