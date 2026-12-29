# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Standard library verification. Numerical plants and private inputs are not bundled."""
import json,sys,tempfile,math
from pathlib import Path
from dataclasses import replace
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parents[1]/'research'/s)for s in ('experience','senses')]
from bridge import Archive,Conflict
from practice import MODES,score
from access import ingest,assign,transfer_test
from reuse import probe
from ledger import digest
from delay import Delay
from streams import Identity

def reject(fn,*args):
    try:fn(*args)
    except (ValueError,Conflict):return
    raise AssertionError('should reject')

def local():
    with tempfile.TemporaryDirectory()as tmp:
        a=Archive(Path(tmp)/'a','a')
        b=Archive(Path(tmp)/'b','b')
        samples=[dict(valid=True,trial=str(j),index=dict(mm=d,uN=d*300),
                  middle=dict(mm=d,uN=d*500))for j,d in enumerate([.01,.02,.03,.04,.05])]
        for r in samples:
            assert ingest(a,('a',),True,r)=='recorded'
            assert ingest(b,('a',),True,r)=='no_input'
            assert ingest(b,('b',),False,r)=='ignored'
            assert ingest(b,('b',),True,dict(r,valid=False))=='invalid'
        assert len(a.rows())==5 and not b.rows()
        reject(Archive,Path(tmp)/'a','b')
        reject(ingest,a,('a',),True,dict(samples[0],index=dict(mm=.01,uN=7.)))
        reject(assign,a,'b',.06,True)
        assert not assign(a,'a',.06,False)
        assert assign(a,'a',.06,True)['per_mille']==625
        assert assign(b,'b',.06,True)['per_mille']==500
    ident=Identity('trial','a','S','body','v1')
    d=Delay(ident,120,'skin','heat','J','test',3)
    d.sample(0,0.);d.sample(0,4.,1)
    for i in range(3):assert d.read(i)==[]
    assert [x['value']for x in d.read(3)]==[0.,4.]
    reject(d.sample,0,9.)
    d.sample(4,1.)
    for i in range(4,7):assert not d.read(i)
    assert d.read(7,lambda o:replace(o,status='LOST'))[0]['value']is None

def check(d):
    w=d['projection']
    empty=[0]*4;seen=[2,1,1,0]
    assert len(w)==8 and len(set(v['physics_sha256']for v in w.values()))==1
    for k in ['visible','swap','none','ignored','unrelated','commit','before','after']:
        assert w[k]['commits']==1
        expected=(empty,seen) if k=='swap' else (empty,empty)if k in ('none','ignored') else (
            [2,0,0,0] if k=='unrelated' else seen,empty)
        assert w[k]['counts']==dict(zip(('A','B'),expected))
    hand=d['hand']
    for k in ['normal','conflict','future','repeat','loss300']:
        y=hand[k];q=y['first'];n=300 if k=='loss300'else 264
        assert y['commands_matched']==864 and y['inner_lag_steps']==4
        assert q['step']==n==q['apply']-1 and 0 in y['admitted']
        assert (n in y['admitted'])==(k=='normal')
        assert q['action']==('BOOST' if k=='normal' else 'RETREAT')
        assert all((b>a)==(k=='normal')for a,b in zip(q['body_before_uN'],q['next_measured_uN']))
    assert hand['normal']['first']['body_before_uN']==hand['conflict']['first']['body_before_uN']
    s=d['thermal']
    assert s['dpb_same_source_rows']==722 and s['lag_ticks']==3
    assert s['delay_checks']==[[140,'missing'],[142,'stale'],[144,'routing_or_units']]
    for name in ('bdf','bdf_refined'):
        y=s['solvers'][name]
        assert y['records']==5293 and y['final_absolute_J']-y['final_control_J']==y['final_excess_J']
        assert 0<y['final_excess_J']<y['jump_J'] and math.isclose(y['jump_J'],.00448)
        assert 1-y['final_excess_J']/y['jump_J']==y['fraction_decayed']
    rows=[]
    for k in ('held','transfer'):
        y=d['press'][k]
        for mode in MODES:
            assert sorted(t['total_mm']for t in y['trials'] if t['mode']==mode)==[.054,.064,.071]
        assert all(t['peak_final48_uN']==0 for t in y['trials'])
        assert dict(trials=y['trials'],**score(y['trials']))==y and y['performance']=='PASS_WITH_SCOPE'
        rows.append([t for t in y['trials'] if t['mode']=='history'])
        assert [abs(t['actual_uN'][0]-t['actual_uN'][1]) for t in rows[-1]]==d['imbalance_per_trial_uN'][k]
    assert len(d['release'])==5 and all(r['first_change']>227 and r['new_uN']==0<r['original_uN']for r in d['release'])
    assert d['reuse']==probe(rows[0])
    link=d['link'];trial=link['unique'];a=link['assignments']
    assert transfer_test(*rows)==link['transfer_probe']
    good=a['A_only']['A'];blank=a['A_only']['B']
    assert good==a['B_only']['B'] and blank==a['B_only']['A']
    assert good['events']==5 and blank['events']==0
    assert all(v==blank for k in ['miss','neither']for v in a[k].values())
    assert len(trial)==6 and link['result']=='PASS_WITH_SCOPE'
    for n,depth in enumerate((.058,.069)):
        for key,mode in [(good['plans'][n],'history'),(blank['plans'][n],'none'),(link['fixed'][n],'fixed')]:
            q=trial[key]
            assert q['total_mm']==depth and q['mode']==mode
            assert digest({k:q[k] for k in ('total_mm','mode','per_mille','forecast_uN')})==key
            assert q['gap_uN']==abs(q['actual_uN'][0]-q['actual_uN'][1])
        assert trial[good['plans'][n]]['gap_uN']<trial[blank['plans'][n]]['gap_uN']
    assert d['slide07']=='FAIL' and not d['deployed'] and d['M_65D']=='UNCONNECTED'
if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    local()
    check(json.loads((here/'results.json').read_bytes()))
    print('PASS_WITH_SCOPE | synthetic gates, readout, prompts, published comparisons')
