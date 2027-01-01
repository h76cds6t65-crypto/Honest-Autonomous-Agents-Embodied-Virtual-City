# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Finite, single-threaded tests at the existing day boundaries. No resident loop."""
from copy import deepcopy
import json
from unittest.mock import patch
from ledger import canonical,digest,Conflict
import joined,day
import link_study as link
import continuity_lab as ctl


def plan(log,i=None):
    rows=log['M'][0]
    if i is None:
        return rows,day.RUN
    fixed={b['seed']:b for b in log['adapted']}
    return (rows[:96]+fixed[i]['rows'] if i in fixed else rows),day.RUN+'/control/'+str(i)


def tick(x,row,case,pay,pads,side):
    # Do not let a different/private/dream trace create a new diagnostic read.
    old=x['episode']
    if row['t']>=96 and old and not x['checked'] and not ctl.usable(x,side.get('seal'),link.BOOK,row['t']):
        case='no_recall'
        side['miss']='discarded source'
    rec=link.cycle(x,row,case,pay,pads)
    if not old and x['episode']:
        side['seal']=ctl.remember(x,link.BOOK)
    return rec


def save(x,side):
    raw=canonical([x,side])
    return dict(snapshot=raw,tip=digest(raw))


def load(data):
    if digest(data['snapshot'])!=data['tip']:raise Conflict('corrupt checkpoint')
    x,side=json.loads(data['snapshot'])
    if x['scene']['steps']!=len(x['ledger']):raise Conflict('window mismatch')
    return x,side


def run(model,log,folder,pads,fixture='base',case='connected',i=None):
    rows,seed=plan(log,i)
    x=link.cold_start(seed)
    side={}
    folder.mkdir(parents=True)
    bank=joined.Balance(model,folder)
    original=link.scoped
    def select(history,book,surface,form):
        if fixture=='unidentified':
            return []    # no current surface attestation, no read of the actual coupling
        if fixture=='different_form':
            return original(history,book,surface,'S')
        return original(history,book,surface,form)
    with patch.object(link,'scoped',select):
        for row in rows:
            t=row['t']
            if t==96:
                ep=x['episode']
                if fixture=='bad_trace': ep['trace']+=1
                if fixture=='false_target': ep['target']+=10
                if fixture=='dream': ep['origin']='dream'
                if fixture=='cross_run': side['seal']['raw']['run']='other'
                if fixture=='lost_note': side.pop('seal')
            if t==101 and fixture in ('stop','other_stop','stale_stop'):
                n=x['scene']['inner']['A']
                ok=ctl.stop(x,'B' if fixture=='other_stop' else 'A',
                            n['tracks']['other']['version']-int(fixture=='stale_stop'),t)
                assert ok==(fixture=='stop')
            tick(x,row,case,bank,pads,side)
            if t==99 and fixture=='restart':
                snap=save(x,side)
                (folder/'wake.json').write_text(canonical(snap))
                try:load(dict(snap,snapshot=snap['snapshot']+' '))
                except Conflict:pass
                else:raise AssertionError('corruption accepted')
                # Restore from the earlier state and retry the paid window against the same databases.
                bank.finish()
                bank=joined.Balance(model,folder)
                x,side=load(before)
                tick(x,row,case,bank,pads,side)
                assert save(x,side)==json.loads((folder/'wake.json').read_text())
            if t==98 and fixture=='restart':before=save(x,side)
    assert link.scoped is original
    return dict(records=x['ledger'],summary=joined.stats(x),balance=bank.finish(),
                origin=side,final=digest(x),witness=x['heard'],history=x['history'])


def test(model,log,folder,pads):
    data={}
    old=log['arms']
    def add(name,case='connected',fixture='base',i=None,match=True):
        result=run(model,log,folder/name,pads,fixture,case,i)
        if match and i is None:
            for k in ('records','summary','balance','witness'):assert result[k]==old[case][k],(name,k)
        data[name]=result
        return result
    base=add('intact')
    assert base['summary']['mm']==275 and base['summary']['motions']==[36,103]
    for name in ('bad_trace','false_target','dream','cross_run','lost_note'):
        bad=add(name,fixture=name,match=False)
        assert bad['summary']['mm']==261 and bad['balance']['paid']==1
        assert not bad['summary']['next_offer'] and bad['origin']['miss']=='discarded source'
    for c in ('new_surface','unsafe_transfer','no_history'):add(c,c)
    for k,c in [('unknown_change','unsafe_transfer'),('unknown_stable','connected'),('other_form','connected')]:
        a=add(k,c,'different_form' if k=='other_form' else 'unidentified',match=False)
        assert a['history'][0]==base['history'][0] and len(a['history'])==2
    mm=lambda n:data[n]['summary']['mm']
    assert mm('new_surface')==mm('unknown_change')==274 and mm('unsafe_transfer')==286
    assert mm('unknown_stable')==mm('no_history')==mm('other_form')!=275
    for k in ('no_new_goal','refuse'):add(k,k)
    assert add('withdraw_commitment',fixture='stop',match=False)['summary']['motions']==[36]
    for k in ('other_stop','stale_stop'):add(k,fixture=k)
    sleeper=add('shifted',i=8)
    reference=next(g for g in log['adapted'] if g['seed']==8)
    assert all(sleeper[k]==reference[k] for k in ('summary','balance'))
    for a in [base,sleeper]:
        assert any(r['phase']=='asleep' for r in a['records'])
        assert not any(r['moved'] or r['read'] for r in a['records'] if r['phase']!='awake')
        assert all(not (r['sleep'] or {}).get('world_fact') for r in a['records'])
    for k in ('observer_leaves','late_withdraw','no_view','no_authority','touch_loss300',
              'touch_conflict','touch_repeat','touch_future','no_contact','no_power','no_balance','revoked_epoch'):
        a=add(k,k)
        assert a['summary']['motions']==[36]
    restart=add('restart',fixture='restart')
    assert restart==base
    return data,{k:dict(mm=v['summary']['mm'],motions=v['summary']['motions'],
                 paid=v['balance']['paid'],held=v['balance']['held'],
                 work_mJ=v['summary']['work_mJ'],accepted=v['summary']['accepted'],
                 dreams=v['summary']['dreams']) for k,v in data.items()}

