# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Explicit lab assignments only. Each recipient uses its own durable observations."""
from bridge import Archive,Conflict
from practice import plan,Context,Routine,SITES
from dataclasses import replace

def ingest(store,allowed,attention,event):
    if store.owner not in allowed:return 'no_input'
    # Deliver only sensor quantities eligible for this experiment.
    reading={k:{field:event[k][field] for field in ('mm','uN')}for k in SITES}
    packet=dict(observed_by=store.owner,event_id=event['trial'],trusted=event['valid'],
                source='M14/press01',window=[192,227],hz=480,**reading)
    return store.handle(packet,attention,lambda _: dict(kind='pressure_pair',version=1))

def assign(store,recipient,total,task_authorized):
    if task_authorized is not True:return None
    if store.owner!=recipient:raise Conflict('wrong recipient')
    training=[]
    for item in store.rows():
        o=item['observation']
        if o['observed_by']!=recipient or o['source']!='M14/press01' or o['trusted'] is not True:
            raise Conflict('invalid source')
        training.append(dict(trial=o['event_id'],valid=True,**{k:o[k] for k in SITES}))
    if not training:return plan(total,'none')
    if len(training)!=5:raise Conflict('incomplete history')
    return plan(total,'history',training)

def transfer_test(held,transfer):
    base=Context('fixture','M','index+middle','original','balance')
    changed=replace(base,material='changed')
    old,new=Routine(base),Routine(changed)
    for j,r in enumerate(held):
        assert r['trial']==f'held_history{j}'
        old.record(r['trial'],base,r['measured_uN'])
    assert old.suggest(base,True)=='suggest_reuse'
    assert old.suggest(changed,True)=='no_cue'
    history=[]
    for j,r in enumerate(transfer):
        assert r['trial']==f'transfer_history{j}'
        values=r['measured_uN']
        assert not old.record(r['trial'],changed,values)
        assert new.record(r['trial'],changed,values)
        history.append(dict(trial=r['trial'],read_gap_uN=abs(values[0]-values[1]),
                            streak=new.streak,prompt=new.suggest(changed,True)))
    assert [r['streak']for r in history]==[1,2,0]
    assert all(r['prompt']=='unformed' for r in history)
    return dict(new_material=history,old_context_on_new=old.suggest(changed,True))
