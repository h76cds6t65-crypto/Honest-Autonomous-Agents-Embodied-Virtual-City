# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Public synthetic tests, no protected archives required. Run under python3 -IB."""
import sys
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
from dataclasses import replace
if not __debug__:raise RuntimeError('enable checks')
sys.path.insert(0,str(Path(__file__).resolve().parent))
import windows,reverse_trial,seams,reference
from opposed_lab import mixed,Sample,Edge,request
from ledger import digest
from work_lab import change
from coherent_cut import repeat_post
from effort_lab import estimate,from_trial
from questions_lab import sample,candidates,choose,observe
from room import DT


def test():
    assert windows.controls()==8
    reverse_trial.controls()
    ctx=reference.Context('demo','A','red1',1,30,245,30)
    now=32*DT
    key=request(ctx,14,now,granted=True)
    s=Sample(key,now,now,-1,-16)
    mark=Edge(key,now,261//4)
    def use(r,m,authorized=True,funded=True):
        return mixed(ctx,14,now,r,m,authorized=authorized,reverse_paid=funded,edge_paid=funded)[0]
    assert use(s,mark)==14 and use(s,mark,False) is None and use(s,mark,True,False) is None
    for f,v in [('origin','eye'),('band',True),('band',267//4),('key','other'),('at',now-1)]:
        assert use(s,replace(mark,**{f:v})) is None
    assert use(replace(s,mm=-11),mark) is None and use(None,mark) is None
    m=SimpleNamespace(X={'ATP_J':0,'core_heat_J':1,'world_heat_J':2})
    body=dict(y=[1.]+[0.]*64,t=2)
    a=dict(t=0,revision=0,moved=False,mm=245,work_total_mJ=0)
    b=dict(t=1,revision=1,moved=True,mm=261,work_total_mJ=16,interlock=True)
    paid={}
    post,ok=change(body,m,'M','A','demo',b,a,paid,4)
    assert ok and repeat_post('demo',[a,b],post,paid,m)==(post,False)
    for bad in ({},dict(paid,extra=True)):
        seams.refused(lambda:repeat_post('demo',[a,b],post,bad,m))
    seams.refused(lambda:repeat_post('demo',[a,b],body,paid,m))
    prior=dict(window=1,unit='mm',quantization_mm=.5,source=['demo','A','M'],drive=30,sensed=16,tip='test')
    budget=dict(ATP_J=1.,muscle_activation=.2,sleep_pressure=.2,melatonin_drive=.9)
    charge=next(iter(paid.values()))
    def choice(n,**kw):
        return estimate('demo',dict(budget,**kw),prior,charge,3,14,n,granted=True)['action']
    assert [choice(i) for i in (80,48,36)]==['full','shorter','defer']
    assert choice(80,ATP_J=.2)==choice(80,muscle_activation=.01)=='defer'
    r=dict(source='test-slide',at=2,drive=20,sensed=19,unit='mm',
           scope=digest([prior['source'],'red1','test',2]))
    assert from_trial(prior,r,3,14,48,granted=True)['action']=='quarantine'
    assert from_trial(prior,r,4,14,48,granted=True)['action']=='defer'
    def reading(t):
        return sample('A','demo','M',t,dict(heart_rate_bpm=65+t,proprioception_rad=.01*t))
    one,=candidates(reading(1),reading(2),'A','demo','M',3,open_to_it=True)
    assert choose(one,'A',3,'investigate')=='investigate'
    assert observe(one,reading(4),reading(5),6)
    assert not observe(one,reading(4),reading(5),6)
    choose(one,'A',7,'abandon')
    assert not observe(one,reading(8),reading(9),10)
    print('Public synthetic controls OK. Private trajectories and deployment excluded.')


if __name__=='__main__':test()

