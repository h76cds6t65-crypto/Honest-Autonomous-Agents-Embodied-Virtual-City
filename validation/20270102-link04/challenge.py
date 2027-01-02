# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Retest the three review failures after wiring. The edge experiment is a separate counterfactual."""
import windows, reference
from ledger import digest
from room import DT
from collections import Counter
from opposed_lab import Edge,edge_check,request,Sample,mixed
from dataclasses import asdict


def conflict(pairs,obs):
    cases=Counter()
    for ref in obs['trials']:
        g=pairs[str(ref['seed'])]
        cases['was_read']+=int(ref['flags']['after_withdrawal_read'])
        cases['was_moved']+=int(ref['flags']['after_withdrawal_motion'])
        assert len({g[k]['cuts'][0]['tip'] for k in ('busy','no_slot','decline')})==3
        for name in ('conflict','reverse'):
            arm=g[name]
            assert arm['state']['threads'][0]['closed']==ref['cut']+1
            assert not arm['state']['opened'] and not arm['state']['accepted']
            assert not any(x['moved'] or x['read'] or x['offer'] for x in arm['suffix'])
        assert g['after_commit']['summary']['motions']==g['busy']['summary']['motions']
        cases['completed_before_exit']+=int(bool(g['after_commit']['state']['committed']))
        cases['fresh_motion']+=int(bool(g['new']['state']['committed']))
        cases['separate_checkpoint']+=1
    assert cases['was_read']==cases['separate_checkpoint']==19 and cases['was_moved']==11
    return dict(cases,after_read=0,after_move=0)


def edge_trial(db,root,tracks,base,pri):
    # Exactly the same finite allowance as the paired trial. Reserve 458 for the base
    # protocol before adding optional readings. No scoring labels enter allocation.
    rows,changed,_,_=reference.old.fork(pri)
    fixed={x['window']:x for x in rows}
    ordered=sorted(changed)
    outcomes={}
    report={}
    for tag,trace,baseline in [('anchored_motion','movement','strip_motion'),
                             ('anchored_fault','opposed_error','strip_common'),
                             ('shared_datum','opposed_error','strip_common'),
                             ('mix_motion','movement','strip_motion'),
                             ('mix_bias','bias','strip_common'),
                             ('mix_fault','opposed_error','strip_common'),
                             ('mix_noise','movement_noise','strip_motion'),
                             ('mix_shared','opposed_error','strip_common')]:
        diverse=tag.startswith('mix_')
        arm={r['at']:r for r in base[baseline]['events']}
        path=root/tag
        path.mkdir(parents=True)
        bank=windows.joined.Balance(db,path)
        data=[]
        count=Counter()
        for r in tracks[trace]:
            t=r['t']
            ctx=reference.old.prepare(fixed[t])
            for ch,n in [('roll',0),('zero1',0),('zero2',1),('strip',1)]+(
                    ([('reverse',1)] if diverse else [('forward',1),('reverse',1)]) if r['pair'] else []):
                assert bank(ctx.run,t+n,ctx.version,'bench04/'+ch)
        initial=bank.finish()
        assert initial['paid']==(387 if diverse else 458)
        bank=windows.joined.Balance(db,path)
        for r in tracks[trace]:
            t=r['t']
            original=arm[t]
            x=(changed if baseline=='strip_motion' else fixed)[t]
            ctx=reference.old.prepare(x)
            now=(t+2)*DT
            prior=original['proposal'] if diverse else r['offer']
            mark=None
            key=request(ctx,prior,now,granted=True)
            funded=bool(key and bank(ctx.run,t+1,ctx.version,'fixed-edge'))
            state,_=reference.old.inspect(x)
            pos=state['books'][ctx.book]['position_mm']
            if funded:
                value=pos
                if tag in ('shared_datum','mix_shared'):value=changed[t]['world']['books'][ctx.book]['position_mm']
                mark=Edge(key,now,value//4)
            if diverse:
                neg=Sample(**r['pair'][1]) if r['pair'] else None
                p,why=mixed(ctx,prior,now,neg,mark,authorized=True,reverse_paid=bool(neg),edge_paid=funded)
            else:p,why=edge_check(ctx,prior,now,mark,authorized=True,funded=funded)
            action=reference.old.after(x,state,p) if p is not None else None
            if action is not None:assert digest(action)==digest(original['action'])
            end=action['position_mm'] if action else pos
            assert pos==original['start']
            before=abs(pos-original['target'])<=4
            after=abs(end-original['target'])<=4
            count[why]+=1
            count['harm']+=int(before and not after)
            count['corrected']+=int(not before and after)
            count['missed']+=int(not before and not after)
            count['executed']+=int(bool(action and action['executed']))
            data.append(dict(t=t,edge=asdict(mark) if mark else None,why=why,end=end,offer=p))
        final=bank.finish()
        assert final['paid']==(458 if diverse else 500) and final['credits']==500-final['paid'] and final['held']==0
        assert [e['t'] for e in data]==ordered
        outcomes[tag]=data
        report[tag]=dict(count,credits_spent=final['paid'])
    assert report['anchored_fault']['harm']==0 and report['shared_datum']['harm']>0
    assert report['anchored_motion']['corrected']>0
    assert all(a['edge']==b['edge'] and a['offer']==b['offer'] for a,b in
               zip(outcomes['anchored_motion'],outcomes['shared_datum'],strict=True))
    assert report['mix_motion']['corrected']==report['mix_noise']['corrected']==48
    assert report['mix_bias']['harm']==report['mix_fault']['harm']==0
    assert report['mix_shared']['harm']==53
    assert all(a['edge']==b['edge'] and a['offer']==b['offer'] for a,b in
               zip(outcomes['mix_motion'],outcomes['mix_shared'],strict=True))
    return outcomes,report
