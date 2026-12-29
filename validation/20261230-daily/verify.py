# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Self-contained synthetic regression. Prints only a deterministic aggregate."""
from pathlib import Path
import sys
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from fixture import (Daybook, Conflict, PEERS, observer, mail, frame, movement,
                     commit, agreed, collision, scenario)
from ledger import digest, canonical
from itertools import product
import json
import tempfile
import os
import subprocess

if not __debug__:
    raise ValueError('assertions required')


def blocked(db,f,why,i=None,run=None):
    before = (len(db.rows),db.tail,digest(db.state))
    try:
        db.submit(run or db.run, len(db.rows) if i is None else i,f)
    except Conflict as err:
        assert str(err) == why,(err,why)
    else:
        raise AssertionError('unexpected commit')
    assert before == (len(db.rows),db.tail,digest(db.state))
    assert db.j.verify(db.run) == before[:2]


def at(db,i):
    return db.rows[i][0]['output']


def actor(db,i,p):
    return at(db,i)['people'][p]


def main_day(db):
    history = {}
    frames = list(scenario())
    for i,f in enumerate(frames):
        out = commit(db,f)
        assert out['window']==i and out['clock']['world_completed']==(i+1)*900*120
        if i in (20,21,26,30,31,32,33,34,35,36,39,41,42):
            history[i] = {p:observer(db.state,p) for p in PEERS}
        if i==26:
            assert out['environment']['daylight_W_m2']>0
            assert history[i]['B']['body']['rest_status']=='asleep'
        assert all(db.submit(db.run,i,f)==(db.tail,False) for _ in range(2))
    assert all(row['command']['action']=='NO_ACTION' for row,_ in db.rows)
    assert db.j.verify(db.run)==(96,db.tail)
    for i,(row,r) in enumerate(db.rows):
        assert row['parent']==('ROOT' if not i else db.rows[i-1][1])
        assert digest([row['parent'],row])==r
    env = [at(db,i)['environment'] for i in range(96)]
    prev = 20000*2000000
    used = 0
    for i,e in enumerate(env):
        h = e['heat_mJ']
        assert h['before']==prev
        assert h['after']==prev+h['sun']+h['wall']+h['lamp']-h['latent']
        assert e['input_id']==digest(frames[i]['boundary'])
        assert sum(e['plant_state'].values())==80000
        assert h['lamp']==1000*e['device_state']['lamp_J']
        used += e['device_state']['lamp_J']
        assert e['device_state']['battery_J']+used==216000
        prev=h['after']
    assert env[31]['room_temp_mC']!=env[30]['room_temp_mC']
    assert env[31]['plant_state']!=env[30]['plant_state']
    assert at(db,21)['transport']=={'L':'delivered'}
    assert history[21]['B']['mail']['L']=={'delivery':21}
    assert history[30]['B']['body']['last_recall']==dict(at=18,origin='dream_proxy',world_fact=False)
    assert history[30]['B']['observations']==[]
    assert history[32]['B']['mail']['L']=={'delivery':21}
    assert history[33]['B']['mail']['L']['attention']==33
    assert history[33]['B']['mail']['L']['consent'] is None
    assert history[34]['A']['mail']['L']==dict(sent=20,reply=None)
    assert history[35]['A']['mail']['L']['reply']==dict(value='accept',at=35)
    assert history[42]['A']['mail']['L']['reply']==dict(value='exit',at=42)
    for views in history.values():
        for p in ('C','D'):
            assert views[p]['mail']=={} and views[p]['body']['candidate'] is None
    assert all(at(db,i)['object_issue'] is None for i in range(96))
    moves = [at(db,i)['object_delta'] for i in range(96) if at(db,i)['object_delta']]
    assert [b['revision'] for b in moves]==[1,2,3,4,5]
    assert [b['holder'] for b in moves]==list('BBBAA')
    assert [b['position_mm'] for b in moves]==[120,140,130,100,100]
    assert [b['geometry_version'] for b in moves]==[1,1,1,1,2]
    assert all(b['owner']=='A' and b['object_id']=='book-01' and
               b['wear']==j+1 for j,b in enumerate(moves))
    assert history[39]['A']['observations']==[dict(at=22,object_id='book-01',
        position_mm=100, revision=0, origin='world_observation')]
    assert history[39]['B']['observations']==[]
    assert db.state['invites']['L']['used']==36
    assert actor(db,37,'B')['data']['control_origin']=='OWNER_TAKEOVER'
    assert not actor(db,37,'B')['data']['voluntary']
    assert [actor(db,i,p)['reason'] for i,p in ((31,'B'),(32,'B'),(43,'C'))]==[
        'COMPUTE_STARVED','UNATTENDED','CHOSEN_IDLE']
    assert db.state['served']==dict.fromkeys(PEERS,55)
    temps = [e['room_temp_mC'] for e in env]
    return dict(tail=db.tail, windows=len(db.rows), seconds=db.state['wall_s'],
        slots=db.state['served'],no_slot_windows=[21,31], rooms_mC=[min(temps),max(temps)],
        lamp_J=used, water_mg=env[-1]['plant_state'], heat_residual_mJ=0,
        loan=db.state['invites']['L'], book=moves,
        sampled_dream_is_world_fact=history[30]['B']['body']['last_recall']['world_fact'],
        motion_commands=0, same_input_retries=192)


def variants(tmp):
    with Daybook(':memory:','lab/missing') as db:
        for key in frame(0)['boundary']:
            f=frame(0)
            del f['boundary'][key]
            blocked(db,f,'unknown boundary')
        f=frame(0)
        f['boundary']['actor']='B'
        blocked(db,f,'unknown boundary')
        blocked(db,frame(0,budget=None),'unknown budget')
        blocked(db,frame(0,budget=False),'unknown budget')
        blocked(db,frame(0,{'A':dict(op='idle')},0),'unallocated proposal')
        blocked(db,frame(1),'unknown boundary')
        blocked(db,frame(0),'wrong run or gap',i=2)
        blocked(db,frame(0),'wrong run or gap',run='other')
        commit(db,frame(0))
        blocked(db,frame(0,budget=0),'conflicting retry',i=0)
    with Daybook(':memory:','lab/rest') as db:
        for i,op in enumerate(('settle','sleep','dream_sample','wake_rest')):
            t=dict(op=op)
            if i==3:
                t['recall']=False
            commit(db,frame(i,{'B':t}))
        assert db.state['bodies']['B']['last_recall'] is None
        assert db.state['seen']['B']==[] and db.state['book']['revision']==0
        commit(db,frame(4,{'B':dict(op='settle')}))
        commit(db,frame(5,{'B':dict(op='sleep')}))
        commit(db,frame(6,{'B':dict(op='wake_alarm',recall=True)}))
        assert actor(db,6,'B')['issue']=='no dream sample'
        assert db.state['bodies']['B']['rest_status']=='asleep'
        commit(db,frame(7,{'B':dict(op='inspect',visible=True)}))
        assert actor(db,7,'B')['issue']=='not awake'
    with Daybook(':memory:','lab/mail') as db:
        commit(db,frame(0,{'A':mail('send')},allow=False))
        assert not db.state['invites'] and actor(db,0,'A')['reason']=='REJECTED'
        commit(db,frame(1,{'A':mail('send')}))
        commit(db,frame(2,{'B':mail('accept'),'C':mail('notice')}))
        assert actor(db,2,'B')['issue']=='not noticed'
        assert actor(db,2,'C')['issue']=='unavailable'
        assert db.state['invites']['L']['consent'] is None
        commit(db,frame(3,{'B':mail('notice')}))
        commit(db,frame(4,{'B':mail('decline')}))
        commit(db,frame(5,{'A':movement('A',5,op='lend')}))
        assert at(db,5)['object_issue']=='no current consent'
        assert observer(db.state,'A')['mail']['L']['reply']['value']=='decline'
        commit(db,frame(6,allow=False))
        commit(db,frame(7,{'B':mail('accept')}))
        assert actor(db,7,'B')['issue']=='unavailable'
        assert observer(db.state,'B')['mail']=={}
    origins=[]
    with Daybook(':memory:','lab/origins') as db:
        for i,c in enumerate(('motor','spinal','impact','override')):
            data=commit(db,frame(i,{'A':movement('A',i,c)}))['people']['A']['data']
            assert data['measured_feedback_mm']==20
            origins.append(data['control_origin'])
            assert data['voluntary']==(i==0)
        assert origins==['SELF','REFLEX','EXTERNAL','OWNER_TAKEOVER']
        for i,(key,val,reason) in enumerate([
            ('channels',[],'ambiguous origin'),('channels',['spinal','motor'],'ambiguous origin'),
            ('measured_mm',None,'unknown feedback'),('subject','B','unknown feedback'),
            ('permit',None,'missing takeover grant'),('motor_intent','transfer','misattributed intent')
        ],4):
            t=movement('A',i,'override',op='move')
            t['evidence'][key]=val
            commit(db,frame(i,{'A':t}))
            assert actor(db,i,'A')['issue']==reason and db.state['book']['revision']==0
    with Daybook(':memory:','lab/book') as db:
        for i,(key,value) in enumerate([('revision',1),('revision',False),('wear_delta',-1),
                ('id','other'),('from_mm',101),('to_mm',None),('gates',{})]):
            t=movement('A',i,op='move')
            t['change'][key]=value
            assert commit(db,frame(i,{'A':t}))['object_issue']
        for i,g in enumerate(('contact','reach','force','material','permission'),7):
            t=movement('A',i,op='move')
            t['change']['gates'][g]=None
            assert commit(db,frame(i,{'A':t}))['object_issue']=='precondition'
        assert db.state['book']['revision']==0
    path=tmp/'withdraw'
    with Daybook(path,'lab/withdraw') as db:
        out=collision(db)
        assert out['object_issue']=='no current consent' and out['object_delta'] is None
    with Daybook(path,'lab/withdraw') as db:
        assert db.state['invites']['L']['consent']=='exit' and db.state['book']['holder']=='A'
        assert len(db.rows)==4
        assert commit(db,frame(4,{'A':movement('A',4,op='lend')}))['object_issue']
    with Daybook(':memory:','lab/acl') as db:
        agreed(db)
        assert commit(db,frame(3,{'A':movement('A',3,op='lend')},allow=False))['object_issue']
        assert db.state['invites']['L']['revoked']==3 and db.state['book']['revision']==0
    with Daybook(':memory:','lab/contend') as db:
        out=commit(db,frame(0,{p:movement(p,0,op='move') for p in 'AB'}))
        assert out['object_issue']=='contended object' and db.state['book']['revision']==0
    return dict(same_20mm=origins,simultaneous_exit='exit_preserved_transfer_denied',
                queued_reply_withdrawn=True,denied_without_attention=True,decline_preserved=True)


def fairness():
    from room import allocate
    from daybook import initial
    # All six-window sequences of 0..4 grants. Check every prefix against the
    # independent specification of a cyclic queue and an equal-cost service bound.
    trials=0
    for budgets in product(range(5),repeat=6):
        s=initial()
        line=list(PEERS)
        granted=0
        last=dict.fromkeys(PEERS,0)
        for n in budgets:
            a=allocate(s,n)
            assert a['first_slot']==granted and a['backpressure']==4-n
            for p in a['resident_slot']:
                assert p==line.pop(0)
                line.append(p)
                granted+=1
                assert granted-last[p]<=4
                last[p]=granted
            totals=list(a['starvation_proof']['served'].values())
            assert sum(totals)==granted and max(totals)-min(totals)<=1
            assert max(granted-k for k in last.values())<=3
        trials+=1
    return dict(budget_sequences=trials,windows_per_sequence=6,max_service_difference=1,
                bound_grants=4,wall_bound_s=None)


def other_days(tmp):
    with Daybook(tmp/'quiet','lab/quiet') as db:
        for i in range(96):
            out=commit(db,frame(i,{p:dict(op='idle') for p in PEERS}))
            assert all(s['reason']=='CHOSEN_IDLE' for s in out['people'].values())
            assert out['object_delta'] is None and not out['transport']
        assert db.state['steps']==96 and not db.state['invites']
        env=[at(db,i)['environment'] for i in range(96)]
    with Daybook(tmp/'dark','lab/dark') as db:
        for i in range(96):
            out=commit(db,frame(i,budget=0))
            assert all(s['reason']=='COMPUTE_STARVED' for s in out['people'].values())
            assert out['environment']==env[i]
        assert db.state['slots']==0 and db.state['wait']==dict.fromkeys(PEERS,96)
    with Daybook(tmp/'gap','lab/gap') as db:
        commit(db,frame(0,{'B':dict(op='settle')}))
        commit(db,frame(1,{'B':dict(op='sleep'),'A':mail('send')}))
        prior=digest({k:v for k,v in db.state.items() if k not in ('epoch','wall_s')})
        gap=commit(db,dict(gap_s=28800))
        assert gap['reason']=='OFFLINE_GAP' and gap['to_s']-gap['from_s']==28800
    with Daybook(tmp/'gap','lab/gap') as db:
        assert digest({k:v for k,v in db.state.items() if k not in ('epoch','wall_s')})==prior
        assert db.state['steps']==2 and db.state['invites']['L']['delivery'] is None
        assert db.state['bodies']['B']['candidate'] is None
        assert commit(db,frame(2,budget=0))['transport']=={'L':'delivered'}
        assert db.state['bodies']['B']['rest_status']=='asleep'
    return dict(idle_seconds=86400,zero_slots_seconds=86400,
                identical_room_windows=96,gap=gap,simulated_during_gap_s=0)


def crash(path,phase):
    def kill(where):
        if phase==where:
            os._exit(73)
    with Daybook(path,'lab/day') as db:
        db.submit(db.run,36,list(scenario())[36],kill)
    raise AssertionError('missed crash hook')


def recovery(tmp,expected):
    frames=list(scenario())
    checks={}
    for phase,n in (('before',36),('after',37)):
        path=tmp/phase
        with Daybook(path,'lab/day') as db:
            for f in frames[:36]:
                commit(db,f)
        ret=subprocess.run([sys.executable,'-I','-B',str(here/'verify.py'),
                            '--interrupt',str(path),phase],check=False)
        assert ret.returncode==73
        with Daybook(path,'lab/day') as db:
            assert len(db.rows)==n
            assert db.state['book']['holder']==('A' if n==36 else 'B')
            for i in range(36,96):
                _,fresh=db.submit(db.run,i,frames[i])
                assert fresh==(i>=n)
            assert db.tail==expected and db.state['book']['revision']==5
            checks[phase]=dict(committed_before_retry=n,matched=True)
    try:
        Daybook(path,'lab/another')
    except Conflict as e:
        assert str(e)=='wrong branch'
    else:
        raise AssertionError('branch not isolated')
    with Daybook(path,'lab/day') as db:
        db.j.db.execute("UPDATE frames SET receipt='bad' WHERE step=35")
    try:
        Daybook(path,'lab/day')
    except Conflict as e:
        assert str(e)=='broken prefix'
    else:
        raise AssertionError('tampering undetected')
    checks.update(branch_rejected=True,modified_receipt_rejected=True)
    return checks


def midnight(tmp):
    """Hold a loan across a simulated midnight, an offline gap and a cold reopen."""
    path=tmp/'midnight'
    with Daybook(path,'lab/midnight') as db:
        for i in range(92):
            commit(db,frame(i,budget=1))
        for i,t in enumerate(({'A':mail('send')},{'B':mail('notice')},
                              {'B':mail('accept')},{'A':movement('A',95,op='lend')}),92):
            commit(db,frame(i,t))
        assert db.state['book']['holder']=='B'
        saved=digest(db.state['book'])
        commit(db,dict(gap_s=28800))
    with Daybook(path,'lab/midnight') as db:
        assert digest(db.state['book'])==saved and db.state['steps']==96
        assert db.state['room']['battery_J']==0
        resumed=commit(db,frame(96,{'B':movement('B',96,op='return',revision=1,start=120,dx=-20)}))
        assert resumed['environment']['device_state']['lamp_J']==0
        assert resumed['object_delta']['holder']=='A' and resumed['object_delta']['wear']==2
        stale=commit(db,frame(97,{'A':movement('A',97,op='lend',revision=2)}))
        assert stale['object_issue']=='no current consent' and db.state['book']['holder']=='A'
        return dict(borrowed_at=95,returned_at=96,stale_loan_blocked=True,gap_s=28800)


def run(tmp):
    with Daybook(tmp/'day','lab/day') as db:
        result=main_day(db)
        events=db.rows
    with Daybook(tmp/'day','lab/day') as db:
        assert db.rows==events and db.tail==result['tail']
    report=dict(scope='PASS_WITH_SCOPE',evidence='VERIFIED_OFFLINE',resident_started=False,
                day=result,contrast=variants(tmp),fairness=fairness(),controls=other_days(tmp),
                recovery=recovery(tmp,result['tail']),overnight=midnight(tmp),
                integration='scripted synthetic windows',
                physics='NOT_RUN',biological_calibration='NOT_RUN',engine_input='NOT_RUN')
    return report,events


if __name__=='__main__':
    if sys.argv[1:2]==['--interrupt']:
        crash(*sys.argv[2:])
    elif len(sys.argv)==1:
        with tempfile.TemporaryDirectory() as t:
            print(json.dumps(run(Path(t))[0],sort_keys=True,indent=2))
    else:
        raise SystemExit('no arguments')
