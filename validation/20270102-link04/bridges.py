# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Small, explicit links. No identity records, long-running controller or goal service."""
from copy import deepcopy
import windows
import lab_inner as inner
import lab_commons as commons
import retention,thermal_link,exchange
import questions_lab as topics
from ledger import Conflict,digest
from room import DT
from collections import Counter


def physiology(m,log):
    # Reuse the same physiological adapter across three forms, never copy M's work parameters.
    data={}
    for f in 'QSM':
        rows=log[f][0]
        body,room=thermal_link.resume(m,rows,98)
        state=exchange.connect(m,f,windows.core.day.RUN)
        before=room.copy()
        new,r=thermal_link.period(m,f,state,body,room,rows[99])
        assert r==rows[99] and new['t']==100
        x=topics.sample('A',state[0].run,f,98,rows[98]['fields'])
        y=topics.sample('A',state[0].run,f,99,r['fields'])
        assert len(r['fields'])==65 and len([r['fields'][k] for k in m.ZNAMES])==24
        assert not topics.candidates(x,y,'A',state[0].run,{'M':'S','Q':'M','S':'Q'}[f],100,open_to_it=True)
        data[f]=dict(wake=[r['prior'],r['after']],heat_mJ=r['room_mJ'],source=digest(r),
            charge_J=before['battery_J']-room['battery_J'],water_mg=room['soil_mg']+room['vapour_mg'])
    assert len(set(e['source'] for e in data.values()))==3
    return data


def library(trial,allow_second):
    # The two separate notebooks only ever receive an authorized, shared measurement.
    logs=trial['records']
    def own(t):
        x=logs[t]['read']
        return dict(at=t,position_mm=x['mm'],revision=x['revision'],object_id='red1',event=x['event'])
    a,b=retention.blank(),retention.blank()
    start=own(101)
    memories={k:[deepcopy(start)] for k in 'AB'}
    counts=Counter()
    for owner,book,load in [('A',a,0),('B',b,3)]:
        for seed in range(24):
            counts[owner+'_'+retention.recall(memories[owner],'red1',{'red1'},104,load,seed)['kind']]+=1
        retention.compete(book,memories[owner],'red1',{'red1'},'dim',104,load,0)
        if allow_second:
            fresh=own(105)
            assert fresh['event']!=start['event']
            retention.correct(book,fresh)
            memories[owner].append(deepcopy(fresh))
            try:retention.correct(book,fresh)
            except Conflict:pass
            else:raise AssertionError('two corrections')
        else:assert logs[105]['read'] is None and not book['corrections']
    assert memories['A'] is not memories['B'] and a is not b
    assert counts['A_hypothesis']>counts['B_hypothesis']
    return dict(distribution=counts,
        correction=[z['result'] for book in (a,b) for z in book['corrections']],
        records_per_seat=len(memories['A']),views=[digest(a),digest(b)])


def reaction(topic,run,rows,shift):
    # The timing of the caution hypothesis comes from react(), not the shock window.
    n=inner.initial('A')
    series=[]
    for t in range(106,112):
        pulse='impact' if shift and t==106 else None
        event=inner.react(n,t,pulse)
        opts=inner.propose(n,t,0,False,False,False,False)
        if n['fast']<7 and 'regulate' not in opts.values():
            opts['explore']=topic['question']
        act=inner.selection(opts,n,'A',t,run)
        assert rows[t]['phase']=='awake'
        series.append(dict(t=t,change=event,option='explore' in opts,selected=act))
    return series


def panel_after_exit(log,run,trial):
    # A separate workshop with its own explicit votes. A book ticket never grants ink.
    panel=commons.empty()
    inputs=[]
    def tick(t,do,exit=()):
        measured=log['M'][0][t]['boundary']['daylight_W_m2']
        response=commons.settle(panel,t,['A','B'],do,measured,list(exit))
        inputs.append(dict(at=t,receipt=digest(response),light=measured))
        return response
    tick(100,{})
    assert not commons.permission(panel,'A',101)
    tick(101,{'A':'join','B':'join'})
    tick(102,{'A':'compose'})
    tick(103,{'B':'compose'})
    version=digest(panel['tiles'])
    assert trial['state']['threads'][-1]['status']=='withdrawn'
    assert trial['state']['threads'][-1]['closed']==104
    # B also elects to exit the workshop, a distinct input.
    tick(104,{'A':'compose','B':'compose'},['B'])
    prior=digest(panel)
    try:tick(105,{'B':'join','A':'compose'})
    except Conflict:assert digest(panel)==prior
    else:raise AssertionError('stale vote revived')
    assert tick(105,{'A':'compose'})['A']['kind']=='not_authorized'
    assert digest(panel['tiles'])==version and panel['remaining']==46
    assert panel['charter'] is None and panel['departed']==['B']
    assert [v['author'] for v in panel['tiles']]==['A','B']
    return dict(kept=panel['version'],remaining=panel['remaining'],former=panel['departed'],head=version)


def test(m,log,pads,effort,questions,scores,vetoes):
    x=effort['baseline']['trial']
    exited=effort['withdraw_after']['trial']
    run=x['history'][0]['sample']['source'][0]
    records=x['records']
    assert records[72]['sleep']['origin']=='dream' and records[98]['sleep']['fragment_of']==72
    assert records[99]['choice']=='reflect' and not records[99]['read'] and records[101]['read']
    assert not records[98]['sleep']['world_fact']
    assert x['state']['receipt']==records[101]['read']['event']
    assert records[101]['read']['event']!=records[36]['read']['event']
    views=library(x,True)
    withdrawn=library(exited,False)
    assert 'old_revision' in views['correction']
    # Fork only the same trial's local observations. No examiner alert, fault label,
    # cross-run topic or unobserved position reaches the optional question selector.
    def follow(data,suppress=False):
        arm=data['trial']
        rec=arm['records']
        past={r['t']:r for r in data['records']}
        session=arm['history'][0]['sample']['source'][0]
        def sense(t):
            assert rec[t]['phase']=='awake'
            return topics.sample('A',session,'M',t,past[t]['fields'])
        choices=topics.candidates(sense(98),sense(99),'A',session,'M',100,open_to_it=True)
        q=choices[0]
        assert q['id']==questions['ideas'][0]['id']
        initial,post=rec[101]['read'],rec[105]['read']
        ask=arm['state']['decisions'][0]
        if not post:return dict(outcome='not observed',feedback=None)
        assert initial['revision']+1==post['revision'] and initial['event']!=post['event']
        error=post['mm']-initial['mm']-ask['proposal']
        events=reaction(q,session,rec,not suppress and abs(error)>4)
        first=next((r['t'] for r in events if r['selected']=='explore'),None)
        if first is not None:
            topics.choose(q,'A',first,'investigate')
            if first+3<=rec[-1]['t']:
                assert topics.observe(q,sense(first+1),sense(first+2),first+3)
        return dict(events=events,delta_mm=error,feedback=digest([session,initial,ask,post]),
                    adopted_at=first,readings=len(q['evidence']),question=q['id'])
    regular=follow(effort['cal_same'])
    suppressed=follow(effort['cal_mismatch'],True)
    surprised=follow(effort['cal_mismatch'])
    stopped=follow(effort['withdraw_after'])
    assert stopped['feedback'] is None and regular['feedback']!=surprised['feedback']
    assert regular['delta_mm']==0 and surprised['delta_mm']==suppressed['delta_mm']==9
    assert regular['adopted_at']==suppressed['adopted_at']==106 and surprised['adopted_at']==111
    assert regular['readings']==1 and not surprised['readings']
    early,late=suppressed['events'],surprised['events']
    assert early[0]['option'] and not late[0]['option'] and not late[1]['option']
    assert 'interpretation' not in late[0]['change']
    assert late[1]['change']['interpretation']['reading']=='caution'
    assert late[-1]['option']
    assert all(t['motions']==[36] for t in vetoes.values())
    assert x['records'][104]['pad']==pads['normal']['digest'] and x['records'][104]['interlock']
    assert pads['loss300']['first_stop']==300 and not pads['loss300']['ready']
    for a in effort.values():
        assert a['trial']['balance']['credits']+a['trial']['balance']['paid']==500
        assert all(r['room']['soil_mg']+r['room']['vapour_mg']==80000 for r in a['records'])
        assert not a['trial']['balance']['held']
        for evt in a['charges'].values():
            assert any(v['t']==evt['t'] and v['body']==evt['after'] for v in a['records'])
    return dict(physiology=physiology(m,log),recall=views,after_exit=withdrawn,
        skill=[effort[k]['trial']['state']['decisions'][0]['action'] for k in ('cal_same','cal_changed')],
        local_reaction=late,no_pulse=early,feedback=[regular,suppressed,surprised,stopped],dream=72,woke=98,reflect=99,
        separate_new_observation=101,workshop=panel_after_exit(log,run,exited),
        body_contact=104,first_sensor_stop=300,room_water_mg=80000,cuts=sum(len(a['cuts']) for a in effort.values()))

