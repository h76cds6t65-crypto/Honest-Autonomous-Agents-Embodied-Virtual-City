# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Finite integration comparisons. Each continuation has its own ledger, seat and form."""
from pathlib import Path
import hashlib,json,gzip,sys,os
from collections import Counter
from copy import deepcopy
from day import N,RUN,canonical,digest
from link_study import CASES,cold_start,cycle,scoped
from ledger import Conflict,Journal
from room import DT


def contact(root):
    prefix='research/m14/senses_01/'
    manifest=json.loads((root/prefix/'RESTORE_RECEIPT.json').read_bytes())['private_files']
    status={}
    for k in ('normal','loss300','conflict','repeat','future'):
        path=prefix+'traces/'+k+'.json.gz'
        raw=(root/path).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==manifest[path]['sha256']
        data=json.loads(gzip.decompress(raw))
        assert len(data)==864 and data[0]['config']['owner']['form']=='M'
        assert data[0]['config']['hz']==480
        gate=[]
        for t in range(264,303):
            v=data[t]
            c=v['command']
            assert v['step']==t and c['apply_step']==t+1
            ok=(c['accepted'] and c['history_valid'] and c['action']!='RETREAT'
                and set(c['contact'])=={'right/index/distal','right/middle/distal'}
                and all(p['active'] and p['normal_uN']>0 and p['area_mm2'] is not None for p in v['pads']))
            gate.append(ok)
        status[k]=dict(ready=all(gate),digest=digest(data[264:303]),first_stop=None if all(gate) else 264+gate.index(False))
    assert status['normal']['ready'] and status['loss300']['first_stop']==300
    assert all(status[k]['first_stop']==264 for k in ('conflict','repeat','future'))
    return status


class Balance:
    # Archive 743 uses abstract, finite credits, not heat or metabolic energy.
    def __init__(self,model,folder,fail=None):
        self.m=model(folder)
        self.fail=fail

    def __call__(self,run,t,rev,case):
        m=self.m
        key=digest([run,case,t,rev,'reading'])
        signature=digest(['dragon',1,t*DT,rev,1,'diagnostic slot'])
        if case=='no_balance':
            assert m.reserve('other',500) in ('HELD','EXISTS')
        status=m.reserve(key,1)
        if status=='INSUFFICIENT':return False
        assert status in ('HELD','EXISTS')
        if self.fail=='reserve' and t>=96:os._exit(81)
        if case=='revoked_epoch':
            m.revoke('dragon')
        verdict=m.effect(key,signature,'dragon',1,t*DT)
        if verdict=='REVOKED':
            assert m.settle(key)=='WORLD_NOT_CONFIRMED'
            return False
        assert verdict in ('COMMITTED','ALREADY_COMMITTED')
        if self.fail=='commit' and t>=96:os._exit(82)
        assert m.settle(key) in ('SETTLED','ALREADY_SETTLED')
        if self.fail=='settle' and t>=96:os._exit(83)
        assert m.reserve(key,2)=='ID_CONFLICT'
        assert m.effect(key,signature+'x','dragon',1,t*DT)=='ID_CONFLICT'
        return True

    def finish(self):
        m=self.m
        worlds=[r[0] for r in m.world.execute('SELECT id FROM world ORDER BY id')]
        funds=[r[0] for r in m.mag.execute('SELECT id FROM settlements ORDER BY id')]
        left=m.mag.execute("SELECT balance FROM credits WHERE actor='dragon'").fetchone()[0]
        held=m.mag.execute("SELECT coalesce(sum(amount),0) FROM reservations WHERE status='HELD'").fetchone()[0]
        assert worlds==funds and left+len(funds)==500 and left>=held
        for db in [m.mag,m.world]:
            assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
        m.close()
        return dict(credits=left,held=held,spendable=left-held,paid=len(funds),events=worlds)


def stats(x):
    a=x['scene']['inner']['A']
    logs=x['ledger']
    pos=logs[-1]['mm']
    return dict(mm=pos,goal=x['goal'],accepted=sum(r['accepted'] for r in logs),
          reread=sum(r['read'] is not None for r in logs),
          motions=[r['t'] for r in logs if r['moved']],work_mJ=x['heat_mJ'],
          pressure_holds=sum(r['pressure_hold'] for r in logs),dreams=a['episodes'],
          recalled=a['remembered'],next_offer=[r['offer'] for r in logs if r['t']>=96 and r['offer']],
          confirmed_last=any(r['read'] and r['read']['revision']==logs[-1]['revision'] for r in logs))


def run(model,work,rows,touch,case,seed=RUN,fail=None,recover=False):
    work.mkdir(exist_ok=True,parents=True)
    pay=Balance(model,work,fail)
    path=work/'journal.db'
    db=Journal(path if case=='connected' else ':memory:')
    branch=digest([seed,case,'joint-1'])
    n,head=db.verify(branch)
    x=cold_start(seed)
    if recover:
        assert n in (99,100)
        q=json.loads(db.db.execute('select payload from frames where step=95').fetchone()[0])
        x=q['snapshot']
        assert digest(x)==q['state']
        for rec, in db.db.execute('select payload from frames where step>=96 order by step'):
            frame=json.loads(rec)
            cycle(x,rows[frame['step']],case,pay,touch)
            assert digest(x)==frame['state'] and frame['result']==x['ledger'][-1]
    else:
        assert n==0
    for t in range(n,len(rows)):
        result=cycle(x,rows[t],case,pay,touch)
        # Scope the snapshot to a private synthetic branch.
        frame=dict(step=t,run=branch,parent=head,state=digest(x),result=result,
                   snapshot=x if t==95 else None,command=dict(action='NO_ACTION',at=dict(step=t),apply_step=t+1))
        def stop(phase):
            if t==99 and fail==phase:os._exit(84 if phase=='before' else 85)
        head,fresh=db.put(frame,barrier=stop)
        assert fresh
        if t==95:
            assert db.put(frame)==(head,False)
            try:db.put(dict(frame,state='other'))
            except Conflict:pass
            else:raise AssertionError('collision')
    assert db.verify(branch)==(N,head)
    db.close()
    return dict(summary=stats(x),balance=pay.finish(),tip=head,records=x['ledger'],witness=x['heard'])


def compare(model,work,rows,touch):
    arms={k:run(model,work/k,rows,touch,k) for k in CASES}
    report={k:dict(a['summary'],paid=a['balance']['paid']) for k,a in arms.items()}
    a=report['connected']
    assert a['motions']==[36,103] and a['mm']==a['goal']==275 and a['paid']==3 and a['confirmed_last']
    assert report['no_history']['mm']==269 and report['no_recall']['mm']==261
    assert report['new_surface']['mm']==274 and report['unsafe_transfer']['mm']==286
    for k in set(CASES)-{'connected','new_surface','unsafe_transfer','no_history','no_body_cue'}:
        assert report[k]['motions']==[36],(k,report[k])
    assert arms['revoked_epoch']['balance']['held']==1
    assert all(set(w)=={'event','seat','reading'} for w in arms['connected']['witness'])
    assert len(arms['connected']['witness'])==3 and not arms['observer_leaves']['witness']
    assert arms['no_balance']['balance']['spendable']==0
    changed=[a['t'] for a,b in zip(arms['connected']['records'],arms['no_body_cue']['records'])
             if a['choice']!=b['choice']]
    assert changed
    hist=[dict(sample={'drive':1},form='M',surface='x',book='red1')]
    for args in [('red2','x','M'),('red1','x','S'),('red1','x','Q'),('red1','y','M')]:
        assert not scoped(hist,*args)
    return arms,dict(cases=report,body_decision_differences=changed)


def seeds(model,work,rows,touch):
    groups=[]
    totals=Counter()
    for i in range(24):
        seed=RUN+'/control/'+str(i)
        a=cold_start(seed)
        pay=Balance(model,work/str(i))
        try:
            for row in rows:
                cycle(a,row,'connected',pay,touch)
        except Conflict as e:
            if str(e)!='driver incompatible with precomputed ODE interval':raise
            totals['incompatible']+=1
            groups.append(dict(seed=i,blocked_at=row['t'],reason=str(e),balance=pay.finish()))
            continue
        sa=stats(a)
        groups.append(dict(seed=i,summary=sa,balance=pay.finish()))
        totals['comparable']+=1
        totals['first_move']+=len(sa['motions'])>0
        totals['refused_first']+=not a['ledger'][34]['accepted']
        totals['proposal']+=bool(sa['next_offer'])
        totals['moved_again']+=len(sa['motions'])>1
        totals['inside']+=sa['goal'] is not None and abs(sa['mm']-sa['goal'])<=4
        totals['dreams']+=sa['dreams']
        totals['recalled']+=sa['recalled']
    return groups,totals


def recover_seed(m,model,root,rows,touch,checkpoint,groups):
    from suffix import Suffix
    records=[]
    for b in groups:
        if 'blocked_at' not in b:continue
        idx=b['seed']
        assert b['blocked_at']>=96
        seed=RUN+'/control/'+str(idx)
        x=cold_start(seed)
        pay=Balance(model,root/str(idx))
        driver=Suffix(m,checkpoint)
        for r in rows:
            cycle(x,r,'connected',pay,touch,adapt=driver)
        fixed=driver.rows
        k=b['blocked_at']-96
        assert fixed[:k]==rows[96:b['blocked_at']] and fixed[k]['after']!=rows[b['blocked_at']]['after']
        assert fixed[-1]['fields']!=rows[-1]['fields']
        old=next(a['t'] for a in rows if a['prior']=='asleep' and a['after']=='awake')
        new=next(a['t'] for a in fixed if a['prior']=='asleep' and a['after']=='awake')
        records.append(dict(seed=idx,prior_wake=old,wake=new,summary=stats(x),balance=pay.finish(),
                   rows=fixed,pressure_change=fixed[-1]['fields']['sleep_pressure']-rows[-1]['fields']['sleep_pressure']))
    return records


def paired_memory(model,work,rows,touch,groups,fixed):
    tests=[]
    by={b['seed']:b for b in fixed}
    for r in groups:
        i=r['seed']
        sub=rows if i not in by else rows[:96]+by[i]['rows']
        x=cold_start(RUN+'/control/'+str(i))
        pay=Balance(model,work/str(i))
        for row in sub:
            cycle(x,row,'no_recall',pay,touch)
        a=by.get(i,r)['summary']
        b=stats(x)
        assert b['goal']==a['goal'] and len(b['motions'])<=1
        delta=None if a['goal'] is None else abs(b['mm']-a['goal'])-abs(a['mm']-a['goal'])
        tests.append(dict(seed=i,with_memory=a,without=b,without_balance=pay.finish(),error_saved_mm=delta))
    n=Counter()
    for v in tests:
        a=v['with_memory']
        delta=v['error_saved_mm']
        n['no_first_move' if delta is None else 'better' if delta>0 else 'same' if delta==0 else 'worse']+=1
        n['corrected_inside']+=a['goal'] is not None and abs(a['mm']-a['goal'])<=4
        n['proposal']+=bool(a['next_offer'])
        n['first_declined']+=not v['without']['accepted']
        n['moved_again']+=len(a['motions'])>1
        n['dreams']+=a['dreams']
        n['recalled']+=a['recalled']
        n['confirmed_last']+=a['confirmed_last'] and len(a['motions'])>1
    return tests,n
