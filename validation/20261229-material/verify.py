# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Check published aggregate evidence only. Private dynamics replay is separate."""
from pathlib import Path
import json,math
def verify(d):
    if not __debug__:raise RuntimeError('enable assertions')
    assert d['fixed189']==189 and d['old']['raw']['wrong']==211
    assert d['old']['corrected']['wrong']==2 and d['old']['slide']==[175,112,131]
    groups=list(d['subgroups'].values())
    assert len(groups)==8 and all(a['runs']==9 for a in groups)
    for g in groups:
        assert g['corrected']['mae_uN']<=g['raw']['mae_uN']/2 and g['corrected']['wrong']<=g['raw']['wrong']
    held=d['held']
    for k in ['contact','points','miss','false','runs']:
        assert sum(a[k]for a in groups)==held[k]
    for k in ['raw','corrected']:
        assert sum(a[k]['wrong']for a in groups)==held[k]['wrong']
        assert math.isclose(sum(a[k]['mae_uN']*a['contact']for a in groups)/held['contact'],held[k]['mae_uN'])
    assert set(d['noise'])=={'1e-08','1e-07','1e-06'}
    assert all(a['runs']==72 and a['corrected']['wrong']<=a['raw']['wrong']for a in d['noise'].values())
    assert d['noise']['1e-06']['miss']==594 and d['detail']['zero']['slide']==[160,0,0]
    assert d['detail']['weak']['slide']==[84,0,76]
    assert d['readout_fix']==4 and len(d['faults'])==4
    for v in d['faults'].values():
        assert v['excess_uN'][0]>v['excess_uN'][1]==0 and v['peak_mm'][0]<v['peak_mm'][1]
    for k in ('pull','reverse'):
        q=d['pairs'][k]
        for key in ('peak_travel_mm','avg_slip_mm'):
            assert q['adaptive'][key]<q['force'][key]<q['cut'][key]
    for k in ('weak','strong','steady'):
        q=d['pairs'][k]
        assert not q['adaptive']['slip_signals']
        for site in ('index','middle'):
            assert q['adaptive'][site]['mae_to_16_uN']<q['cut'][site]['mae_to_16_uN']
    assert all(d['pairs'][k]['force']==d['pairs'][k]['adaptive']for k in ('zero','low'))
    for v in d['space'].values():
        for q in v.values():
            assert q['min_signed_ratio']>0 and q['layer_min_mm']>0 and q['last_contact_s']<q['recovery_confirm_s']<=3
    assert d['zero']==d['garments']=='FAIL' and not d['phase_complete'] and d['free_cup']=='NOT_RUN'
if __name__=='__main__':
    d=json.loads(Path(__file__).with_name('results.json').read_text())
    verify(d)
    from copy import deepcopy
    for path,val in [(('fixed189',),188),(('free_cup',),'PASS'),(('noise','1e-06','miss'),0),
                     (('faults','drop','excess_uN'),[1,1]),(('pairs','reverse','adaptive','peak_travel_mm'),1.)]:
        e=deepcopy(d);q=e
        for k in path[:-1]:q=q[k]
        q[path[-1]]=val
        try:verify(e)
        except AssertionError:continue
        raise RuntimeError('control passed')
    print('PASS_WITH_SCOPE | aggregates, calibrations, intervention, safeguards, five negative controls')
