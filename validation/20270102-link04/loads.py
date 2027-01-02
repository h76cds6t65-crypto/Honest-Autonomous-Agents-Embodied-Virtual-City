# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Same finite task under alternative voluntary effort envelopes. Not an ATP manipulation."""
from copy import deepcopy
from unittest.mock import patch
import windows as w
import seams,metabolic
from effort_lab import estimate
from ledger import digest


def limit(allowance):
    def hook(x,s,f,state,meter):
        if s['steps']>=96 and f['offer'] is not None:
            charge=next(iter(meter.charges.values()))
            prior=x['history'][0]
            take=estimate(x['seed'],x['past'],prior['sample'],charge,s['steps'],f['offer'],
                          allowance,granted=f['access'] and f['permit'] and state['receipt'] is not None)
            state['decisions'].append(dict(t=s['steps'],asked=f['offer'],limit_mJ=allowance,**take))
            return dict(f,offer=take['proposal'])
        return f
    return hook


def run(m,db,path,log,pads,archive):
    cache={}
    actual=metabolic.h.period
    def shared(model,form,port,body,room,row):
        # Reuse only exactly identical ODE initial and boundary states, including identity.
        key=digest([form,vars(port[0]),body,room,row])
        if key not in cache:
            pair=actual(model,form,port,body,room,row)
            cache[key]=deepcopy((pair,room))
        value,after=deepcopy(cache[key])
        room.clear()
        room.update(after)
        return value
    full={}
    metrics={}
    cases=[('baseline','new',None),('full','new',80),('short','new',48),('pause','new',36),
           ('surface','new',48),('withdraw','conflict',80),('withdraw_after','new_commit',80),
           ('busy','busy',None),('cal_same','new',48),('cal_changed','new',48),
           ('cal_mismatch','new',48),('cal_withdraw','conflict',48)]
    with patch.object(metabolic.h,'period',shared):
        for name,mode,cap in cases:
            folder=path/name
            rows,seed=w.core.plan(log,0)
            meter=metabolic.Meter(m,rows,seed)
            ck=seams.Check(folder,99,True)
            case='unsafe_transfer' if name in ('surface','cal_changed','cal_mismatch') else 'connected'
            pick=limit(cap) if cap is not None else None
            if name.startswith('cal_'):pick=coupon(950 if name=='cal_changed' else 550)
            a=w.one(db,folder,log,pads,0,99,mode,checkpoint=ck,meter=meter,case=case,
                    intervene=pick)
            detail,stats=meter.result(a)
            if name=='busy':
                before=archive['new_slot']
                for k in ('summary','records','balance'):assert before['trial'][k]==a[k]
                assert detail['charges']==before['charges'] and detail['records']==before['records']
            if name=='baseline':
                assert not any(r['moved'] or r['read'] for r in a['records'] if r['phase']!='awake')
                assert all((r['sleep'] or {}).get('world_fact') is not True for r in a['records'])
                assert any((r['sleep'] or {}).get('recalled') for r in a['records'])
            else:assert detail['records'][:63]==full['baseline']['records'][:63]
            decisions=a['state']['decisions']
            post=list(detail['charges'].values())[1:]
            debit=sum(-c['delta_mJ']['ATP_J'] for c in post)
            detail['cuts']=ck.trace
            full[name]=detail
            mm=a['summary']['mm']
            metrics[name]=dict(external_test_mJ=a['state'].get('coupon',{}).get('work_mJ',0),windows=len(a['records']),cuts=len(ck.trace),
              choice=decisions[0]['action'] if decisions else None,
              original=decisions[0]['asked'] if decisions else None,
              proposed=decisions[0]['proposal'] if decisions else None,
              second_debit_mJ=debit,cap_mJ=cap,inside=abs(mm-a['summary']['goal'])<=4,
              mm=mm,actions=stats['actions'],paid=stats['paid'],balance=stats['total_delta_mJ'],
              max_residual=stats['max_residual'],dpb_changed_next=stats['next_DPB_changed'])
    a,b,c,d,g=[metrics[k] for k in ('baseline','full','short','pause','surface')]
    assert a['second_debit_mJ']==b['second_debit_mJ']==56 and a['mm']==b['mm']==275
    assert c['choice']=='shorter' and c['inside'] and 0<c['second_debit_mJ']<=48
    assert d['choice']=='defer' and d['mm']==261 and not d['second_debit_mJ']
    assert g['second_debit_mJ']>48 and not g['inside']
    assert metrics['withdraw']['choice'] is None and metrics['withdraw']['second_debit_mJ']==0
    assert metrics['withdraw_after']['second_debit_mJ']==56
    assert not any(r['read'] for r in full['withdraw_after']['trial']['records'][105:])
    for key,entry in full.items():
        assert len(entry['charges'])==len(entry['trial']['summary']['motions'])
        assert not sum(metrics[key]['balance'].values())
    for key in ['cal_same','cal_changed']:
        assert metrics[key]['inside'] and 0<metrics[key]['second_debit_mJ']<=48
        assert len(full[key]['trial']['history'])==2
    assert metrics['cal_mismatch']['mm']==g['mm']
    assert not metrics['cal_withdraw']['external_test_mJ']
    return full,metrics



def coupon(assumed):
    """Examiner uses a separate 1 N sled on a sample, not the book or the hand."""
    from retention import slide
    from effort_lab import from_trial
    def hook(x,s,f,state,meter):
        t=s['steps']
        if t==101 and state['receipt'] and f['permit'] and f['access']:
            old=x['history'][0]['sample']
            mm=slide(20,assumed)
            state['coupon']=dict(at=t,drive=20,sensed=mm,unit='mm',source='test-slide',
                scope=digest([old['source'][:3],'red1',old['tip'],t]),left_mJ=20-mm,work_mJ=mm)
        if t>=96 and f['offer'] is not None:
            old=x['history'][0]['sample']
            test=state.get('coupon')
            choice=from_trial(old,test,t,f['offer'],48,granted=f['permit'] and f['access'])
            if choice['action']=='quarantine':
                notebook=s['notebooks']['A']
                notebook.update(valid=False,samples=[])
            state['decisions'].append(dict(t=t,asked=f['offer'],limit_mJ=48,**choice))
            return dict(f,offer=choice['proposal'])
        return f
    return hook
