# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Integrate successive 900 s intervals after actual committed motion in this fixture."""
from copy import deepcopy
import numpy as np
from ledger import Conflict,digest
from work_lab import change,can_cover
import day,exchange
import thermal_link as h
import responses


class Meter:
    def __init__(self,m,rows,seed):
        self.m=m
        self.rows=rows
        self.seed=seed
        self.port=exchange.connect(m,'M',seed)
        self.current=None
        self.charges={}
        self.records=[]
        self.pre=None

    def start(self,x,row):
        assert x['seed']==self.seed
        if self.current is None:
            self.ready=can_cover(row['fields']['ATP_J'],4)
            return row
        assert x['past']['ATP_J']==self.current['y'][self.m.X['ATP_J']]
        assert x['scene']['room']==self.room
        self.current,out=h.period(self.m,'M',self.port,self.current,self.room,row)
        self.ready=can_cover(out['fields']['ATP_J'],4)
        return out

    def settle(self,x,rec):
        t=rec['t']
        m=self.m
        if rec['moved']:
            if self.current is None:
                self.current,self.room=h.resume(m,self.rows,t)
            p=x['ledger'][-2]
            def attempt(body,evt=rec):
                return change(body,m,'M','A',self.seed,evt,p,self.charges,4)
            pre=self.current
            self.current,posted=attempt(pre)
            assert posted
            again,posted=attempt(self.current)
            assert not posted and again==self.current
            sig=digest(self.charges)
            for bad in [dict(rec,book_receipt='other'),dict(rec,moved=False),dict(rec,interlock=False)]:
                try:attempt(self.current,bad)
                except Conflict:assert digest(self.charges)==sig
                else:raise AssertionError('invalid work event')
            if self.pre is None:self.pre=(pre,rec,p)
            x['past']['ATP_J']=self.current['y'][m.X['ATP_J']]
        if self.current is not None:
            y=np.asarray(self.current['y'])
            fields=exchange.sample(exchange.connect(m,'M',self.seed),m,y,(t+1)*day.DT)
            assert fields['ATP_J']==x['past']['ATP_J']
            checks={k:float(v) for k,v in m.conservation(y).items()}
            checks['energy_J']+=(self.current['credited_mJ']+self.current['carry_mJ'])/1000
            self.records.append(dict(t=t,checks=checks,fields=fields,carry_mJ=self.current['carry_mJ'],
                cumulative_room_mJ=self.current['credited_mJ'],room=self.room.copy(),
                prior_to_settlement=rec['body_receipt'],body=digest(self.current),posted=len(self.charges)))

    def result(self,trial):
        rows=self.rows
        charges=list(self.charges.values())
        assert [a['t'] for a in charges]==trial['summary']['motions']
        assert sum(a['work_mJ'] for a in charges)==trial['summary']['work_mJ']
        assert len(self.records)==len(rows)-charges[0]['t']
        res=h.residuals(self.m,'M',self.records)
        # Compare the first post-action interval to the same uncharged body.
        nxt=self.records[1]
        delta={k:nxt['fields'][k]-rows[nxt['t']]['fields'][k] for k in nxt['fields']}
        assert delta['ATP_J']!=0 and delta['core_heat_J']!=0
        return dict(records=self.records,charges=self.charges,trial=trial),dict(
            actions=[c['t'] for c in charges],work_mJ=trial['summary']['work_mJ'],
            paid=trial['balance']['paid'],intervals_reintegrated=len(self.records)-1,
            total_delta_mJ={k:sum(c['delta_mJ'][k] for c in charges) for k in charges[0]['delta_mJ']},
            next_delta_J={k:delta[k] for k in ('ATP_J','core_heat_J','world_heat_J')},
            next_DPB_changed=sum(delta[k]!=0 for k in self.m.ZNAMES),max_residual=res)


def variants(m,log,experiment):
    pre,rec,p=experiment.pre
    result={}
    for d in (3,4,5):
        entries={}
        out,ok=change(pre,m,'M','A',experiment.seed,rec,p,entries,d)
        assert ok
        result[d]=next(iter(entries.values()))['delta_mJ']
    # Insufficiency is tested on a copy only. No zero-ATP state enters the trajectory.
    low=deepcopy(pre)
    low['y'][m.X['ATP_J']]=0.
    for body,form,owner in [(low,'M','A'),(pre,'Q','A'),(pre,'S','A'),(pre,'M','B')]:
        entries={}
        initial=digest(body)
        try:change(body,m,form,owner,experiment.seed,rec,p,entries,4)
        except Conflict:assert not entries and initial==digest(body)
        else:raise AssertionError('insufficient or foreign source')
    assert can_cover(.32,4) and not any(can_cover(n,4) for n in (.3199,None,True,float('nan')))
    return result


def refinement(m,meter):
    # Keep identical clock, uncharged initial state, and room in both controls.
    before,rec,_=meter.pre
    t=rec['t']
    rows=meter.rows
    runs={}
    for refine in [1,2,4]:
        ends=[]
        for paid in (False,True):
            y=np.array(before['y'])
            if paid:
                c=next(iter(meter.charges.values()))
                for name,d in c['delta_mJ'].items():y[m.X[name]]+=d/1000
            z,_=exchange.solve(m,'M',y,t+1,before['ambient_mC']/1000,
                               1.04 if rows[t+1]['prior']=='awake' else 1.,refine)
            ends.append(z)
        runs[refine]={k:float((ends[1]-ends[0])[m.X[k]]) for k in ('ATP_J','core_heat_J','skin_heat_J')}
    return runs


def test(m,model,folder,log,pads):
    raw,metrics={},{}
    for key,i,mode,new in [('ordinary',None,'share',False),('new_slot',0,'busy',True)]:
        rows,seed=responses.core.plan(log,i)
        meter=Meter(m,rows,seed)
        trial=responses.branch(model,folder/key,log,pads,i,99,mode,new,meter=meter)
        raw[key],metrics[key]=meter.result(trial)
        if i is None:
            base=log['arms']['connected']
            assert base['summary']==trial['summary'] and base['balance']==trial['balance']
            assert all({k:v for k,v in newr.items() if k!='body_receipt'}==
                       {k:v for k,v in oldr.items() if k!='body_receipt'}
                       for oldr,newr in zip(base['records'],trial['records'],strict=True))
            assert metrics[key]['total_delta_mJ']=={'ATP_J':-120,'core_heat_J':90,'world_heat_J':30}
            metrics[key]['sensitivity_first_mJ']=variants(m,log,meter)
            metrics[key]['paired_refinement_J']=refinement(m,meter)
        else:
            assert trial['response']['status']=='used' and not trial['records'][99]['read']
    return raw,metrics

