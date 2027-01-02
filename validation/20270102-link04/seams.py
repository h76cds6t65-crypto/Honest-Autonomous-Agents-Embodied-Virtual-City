# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Recovery and omission tests using copies, never editing a baseline."""
from copy import deepcopy
import windows as w
from ledger import Conflict,digest
import coherent_cut as snap


def refused(f):
    try:f()
    except Conflict:return True
    raise AssertionError('accepted inconsistent state')


class Check:
    def __init__(self,folder,at,full=False):
        self.path=folder/'snapshot.db'
        self.at=at
        self.full=full
        self.trace=[]
        self.head=None

    def wants(self,stage,t):
        return (stage=='inbox' or t in (self.at,self.at+1,self.at+2) or
                self.full and t in (35,36,37,67,95,98,102,103,104,105,109,111))

    def save(self,stage,t,x,side,state,balance,meter):
        m=meter.m if meter else None
        active=meter is not None and meter.current is not None
        frame=dict(x=x,side=side,route=state,balance=balance,tick=t,stage=stage,coupled=active,
                   body=meter.current if active else None,charges=meter.charges if active else None,
                   room=meter.room if active else None)
        run=x['seed']
        snap.validate(frame,balance,run,m)
        def read():return snap.restore(self.path,self.head,run,balance,m)
        old=self.head
        if self.full and old:
            refused(lambda:snap.store(self.path,old,frame,abort=True))
            if self.previous_balance!=balance:refused(read)
            assert digest(snap.restore(self.path,old,run,self.previous_balance,m))==self.last
        self.head=snap.store(self.path,self.head,frame)
        if self.full:
            refused(lambda:snap.store(self.path,old,frame))
            refused(lambda:snap.restore(self.path,old,run,balance,m))
            refused(lambda:snap.restore(self.path,self.head,run+'X',balance,m))
            refused(lambda:snap.restore(self.path,self.head,run,dict(balance,paid=500),m))
            for key in frame:
                refused(lambda:snap.validate({k:v for k,v in frame.items() if k!=key},balance,run,m))
        out=read()
        self.last=digest(frame)
        self.previous_balance=balance
        assert self.last==digest(out)
        if active:
            meter.current,meter.room,meter.charges=out['body'],out['room'],out['charges']
            if x['ledger'][-1]['moved']:
                assert snap.repeat_post(run,out['x']['ledger'],meter.current,meter.charges,m)==(meter.current,False)
        self.trace.append(dict(stage=stage,t=t,tip=self.head,charges=len(out['charges'] or {}),
                               paid=balance['paid'],rev=x['ledger'][-1]['revision']))
        return out['x'],out['side'],out['route']


def fault_copies(model,archive,obs):
    from room import C_J_K
    evidence=[]
    for name,a in archive.items():
        run=w.core.day.RUN+('/control/0' if name=='new_slot' else '')
        history=a['trial']['records']
        for key,entry in a['charges'].items():
            t=entry['t']
            r=next(h for h in a['records'] if h['t']==t)
            body=dict(t=t+1,y=[r['fields'][k] for k in model.NAMES],
                      ambient_mC=r['room']['energy_mJ']//C_J_K,carry_mJ=r['carry_mJ'],
                      credited_mJ=r['cumulative_room_mJ'])
            paid=deepcopy({k:v for k,v in a['charges'].items() if v['t']<=t})
            events=history[:t+1]
            prior=next(c for c in obs['charges'] if c['t']==t and c['branch']==name)
            assert prior['source']==r['body']==digest(body)
            assert prior['work_event']==digest(events[-1])
            before=digest([events,body,paid])
            def retry(book):return snap.repeat_post(run,events,body,book,model)
            assert retry(paid)==(body,False)
            missing=deepcopy(paid)
            del missing[key]
            refused(lambda:retry(missing))
            assert key not in missing
            refused(lambda:retry(dict(paid,foreign=entry)))
            refused(lambda:retry({**paid,key:dict(entry,payload='stale')}))
            assert digest([events,body,paid])==before
            evidence.append(dict(arm=name,t=t,tip=before,before_mJ=prior['extra_mJ'],
                    after_mJ=0,missing='stopped',complete='already settled'))
    assert sorted(v['before_mJ'] for v in evidence)==[56,64,64]
    return evidence

