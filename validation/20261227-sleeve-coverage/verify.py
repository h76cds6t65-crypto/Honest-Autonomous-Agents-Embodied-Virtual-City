# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Recompute public aggregates and exercise the two numerical primitives."""
import json,hashlib,copy,math
from pathlib import Path
from bounds import local_position,signed_change_cm3

def verify(d):
    assert __debug__ and d['phase']==1
    st=d['status']
    assert st['garment']=='FAIL' and st['correction']=='PASS_WITH_SCOPE'
    assert not any(st[k]for k in ('adopted','full_continuous_contact','agent_started'))
    grid=d['integer'];rows=grid['frame_totals']
    assert [r[0]for r in rows]==[i for start in [1,61,121] for i in range(start,start+49)]
    assert all(len(r)==9 and all(type(n)is int for n in r) and min(r[:8])>=0 for r in rows)
    assert len(set(grid['old_frames']))==36 and set(grid['old_frames'])<set(r[0] for r in rows)
    assert grid['new_pairs']==sum(grid['new_segments'])==111 and grid['original_pairs']==147
    assert grid['counts_verified']==44*111 and grid['gap_checks']==8*111
    assert grid['mesh_pairs']==9*111 and sum(grid['relabel'].values())==34
    assert grid['unchanged_meshes']+34==999 and grid['strip_regression']
    assert (grid['versions']['original_frames'],grid['versions']['original_mismatches'])==(68,98)
    assert grid['versions']['changed_skin_face_hashes']==[108,109]
    def check(subset,record,k):
        assert record['totals']==[sum(x[n] for x in subset) for n in [k,k+1]]
        assert record['positive']==[sum(x[n]>0 for x in subset) for n in [k,k+1]]
    for name,k,size in [('body',1,8),('self',3,8),('between',5,28)]:
        m=grid['metrics'][name];check(rows,m,k)
        assert m['net_up']==[r[0]for r in rows if r[k+1]>r[k]]
        assert len(m['by_metric'])==size
        assert m['any_metric_up']==sorted({n for v in m['by_metric'].values()for n in v['increase']})
        assert m['totals']==[sum(v['totals'][j]for v in m['by_metric'].values())for j in (0,1)]
        for j,c in enumerate(('lace','finger','desk')):
            check(rows[49*j:49*(j+1)],grid['clips'][c][name],k)
    assert grid['metrics']['body']['totals']==[14038,836]
    assert grid['metrics']['body']['positive']==[89,22]
    assert grid['metrics']['self']['net_up']==[61,62,105,151,160]
    assert len(grid['metrics']['between']['net_up'])==29
    assert grid['metrics']['between']['any_metric_up']==[r[0]for r in rows if r[8]>0]
    assert sum(r[8] for r in rows)==11191-12708
    assert grid['alerts']==[dict(frame=r[0],cross=r[2],gap=r[7]) for r in rows if r[2] or r[7]]
    assert [r[0]for r in rows if r[7] and not r[2]]==[27,46]
    window=d['window'];frames=window['frames'];pairs=window['intervals']
    assert window['distinct_positions']==20 and window['passes']==2
    assert [r['frame']for r in frames]==[91,91.25,91.5,91.75,92]
    assert [r['changed']for r in frames]==[0,21,0,19,0]
    assert all(r['captures']==3 and r['same_44'] and r['gap_unresolved']==r['self_pair_changes']==0
               and r['self_puff']>0 and r['bow_puff']==64 and r['body_puff']==[6,0,0] for r in frames)
    assert [i['nearest_before']['over_1mm'] for i in pairs]==[19,20,17,17]
    for p,l,r in zip(pairs,frames[:-1],frames[1:],strict=True):
        assert [p['start'],p['end']]==[l['frame'],r['frame']]
        assert p['exact_stars']==p['nearest_before']['over_1mm']
        for k in ('nearest','tracked'):
            assert p[k+'_before']['pairs']==p[k+'_after']['pairs']>0
            assert p[k+'_after']['over_1mm']==0 and 0<p[k+'_after']['max_mm']<=1
        assert p['union']>=p['stable']>0 and min(p['omitted'])>0 and p['unresolved_union']==[0,0,0]
    assert len(window['trials'])==24
    for t,n in [(91.25,21),(91.75,19)]:
        choices=[r for r in window['trials']if r['frame']==t]
        assert len(choices)==12 and min(x['changed']for x in choices if x['passed'])==n
        for x in choices:
            assert x['passed']==(sum(x[j] for j in ('self_pairs','other_pairs','gap','hits','shape','motion_excess'))==0)
        assert any(r['passed'] and r['mode']=='local' and r['changed']==n for r in choices)
    assert any(r['self_pairs']>0 and r['motion_excess']==0 and not r['passed'] for r in window['trials'])
    guard=d['screen']; sides=guard['sides']
    assert len(sides)==30 and guard['passes']==2 and guard['controls_per_pass']==86 and guard['clearance_mm']==.1
    assert guard['extra_radii_mm']==[0,.025,.05,.1,.25,.5,1,2]
    assert sum(s['faces'] for s in sides)==guard['endpoint_appearances']==296375
    for i,s in enumerate(sides):
        assert s['side']==i%2 and s['ticks']==sides[i//2*2]['ticks']
        if i and not i%2:assert sides[i-1]['ticks'][1]==s['ticks'][0]
        assert 9534<=s['faces']<=10139
        for k in ['raw','corrected']:assert len(s[k])==8 and s[k]==sorted(s[k]) and 0<=s[k][0]<=s[k][-1]<=s['faces']
    assert all([sum(a[k][j] for a in sides) for j in range(8)]==guard['totals'][k] for k in ['raw','corrected'])
    assert guard['totals']==dict(raw=[0,0,0,0,0,0,9,2891],corrected=[0,0,0,0,0,3,9,3503])
    assert guard['disk']['shared_with_first']==[5,0,0] and guard['disk']['corrected']['hull']['unresolved']==0
    assert [guard['patch'][n]['corrected']['unresolved'] for n in ('1','2','wide')]==[4,4,22]
    assert [q['frame'] for q in d['skin']]==[90,107,108,109,125]
    assert [q['changed_face_slots'] for q in d['skin']]==[0,0,2,2,0]
    assert all(q['origin_error_cm3']<1e-5 and q['skin_self_all_and_local'][1][0]>0 for q in d['skin'])

def controls(d):
    z=(0,0,0);x=(1,0,0);y=(0,1,0);h=(0,0,1)
    assert math.isclose(local_position(z,(.002,0,0),x,[(z,z)])[0],.000982,abs_tol=1.3e-7)
    v=[z,x,y,h];u=[z,x,y,(0,0,2)]
    f=[(0,1,3),(1,2,3),(2,0,3)]
    assert math.isclose(signed_change_cm3(v,u,f,f),1e6/6)
    assert math.isclose(signed_change_cm3(u,v,f,f),-1e6/6)
    for args in [(v,u,f,f[:-1]),(v,[x,x,y,h],f,f),(v,u,f,f+f),(v,u,f,[a[::-1]for a in f])]:
        try:signed_change_cm3(*args)
        except ValueError:continue
        raise AssertionError('boundary control')
    for path,wrong in [(('status','garment'),'PASS'),(('integer','frame_totals',0,0),2),
        (('screen','totals','corrected',5),0),(('window','intervals',0,'nearest_after','over_1mm'),1),
        (('integer','metrics','self','net_up'),[]),(('window','frames',1,'same_44'),False)]:
        bad=copy.deepcopy(d);obj=bad
        for key in path[:-1]:obj=obj[key]
        obj[path[-1]]=wrong
        try:verify(bad)
        except AssertionError:continue
        raise AssertionError(path)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    p=Path(__file__).with_name('results.json').read_bytes()
    assert hashlib.sha256(p).hexdigest()=='42b77aa1be41a605174abc5f99e360a5cb204f22df72bf6430f5e72d0d18dd01'
    d=json.loads(p);verify(d);controls(d)
    print('PASS_WITH_SCOPE: 147 rows, 111 paired additions, window controls, 10 rejections. Garment FAIL.')
