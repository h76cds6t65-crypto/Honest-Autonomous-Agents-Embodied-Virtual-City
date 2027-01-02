# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""One local offline cut. External split databases must agree at restoration.
The caller retains the expected tip separately. No distributed transaction or authentication.
"""
import json, sqlite3, zlib
from contextlib import closing
from ledger import digest, canonical, Conflict, local_transaction
from room import require
from work_lab import change


def coverage(run,events,body,charges,model):
    require(type(charges) is dict and len(body['y'])==65 and body['t']==len(events),'body clock')
    expected={}
    for i,e in enumerate(events):
        require(e['t']==i,'clock')
        if not e['moved']:continue
        require(i>0 and e['interlock'] is True and e['revision']==events[i-1]['revision']+1,'uncommitted')
        key=digest([run,'A','M','red1',e['revision']])
        a=charges.get(key)
        distance=abs(e['mm']-events[i-1]['mm'])
        require(a and key not in expected and a['payload']==digest([e,events[i-1],4])
                and a['t']==i and a['position_mm']==e['mm'] and a['revision']==e['revision']
                and 0<distance<=80 and distance==a['work_mJ']==e['work_total_mJ']-events[i-1]['work_total_mJ']
                and a['delta_mJ']==dict(ATP_J=-4*distance,core_heat_J=3*distance,world_heat_J=distance),
                'missing or different charge')
        expected[key]=distance
        if i+1==len(events):
            require(a['after']==digest(body),'wrong post-state')
    require(set(expected)==set(charges) and sum(expected.values())==events[-1]['work_total_mJ'],'orphan')
    require(body['y'][model.X['ATP_J']]>=0,'unfunded')


def repeat_post(run,events,body,charges,model):
    """Only a verified post-state may reach the old retry interface."""
    coverage(run,events,body,charges,model)
    if not events[-1]['moved']:raise Conflict('not a post-action cut')
    return change(body,model,'M','A',run,events[-1],events[-2],charges,4)


def validate(frame,actual,expected_run,model):
    try:
        require(set(frame)=={'x','side','route','balance','body','charges','room','stage','tick','coupled'},
                'incomplete frame')
        x=frame['x']
        state=frame['route']
        s=x['scene']
        rows=x['ledger']
        end=rows[-1]
        now=frame['tick']
        require(frame['stage'] in ('inbox','end') and x['seed']==expected_run
                and len(rows)==s['steps']==end['t']+1==now+int(frame['stage']=='end'),'cut')
        obj=s['books']['red1']
        require((obj['revision'],obj['position_mm'],s['tips']['red1'],x['heat_mJ'])==
                (end['revision'],end['mm'],end['book_receipt'],end['work_total_mJ']),'world')
        require(actual==frame['balance'] and not actual['held'] and
                actual['paid']==len(set(actual['events']))==len(state['calls'])
                and actual['credits']+actual['paid']==500,'balance')
        if x['episode']:
            seal=frame['side']['seal']
            require(seal['tip']==digest(seal['raw']) and seal['raw']['run']==expected_run,'memory')
        for j,q in enumerate(state['threads']):
            require(q['key']==digest(q['scope']) and q['scope'][:5]==[expected_run,'M','A','B','red1']
                    and q['scope'][7]==j and q['last']<=now and
                    all(h['msg']['thread']==q['key'] and h['msg']['issued']<=h['received']<=q['last']
                        for h in q['history']),'scope')
            if j:require(state['threads'][j-1]['closed'] is not None,'open predecessor')
        if state['opened'] or state['receipt'] or state['accepted'] is not None:
            require(state['threads'] and state['opened']==[q['used'] for q in state['threads']
                      if q['used'] is not None],'lost consent')
        if state['threads'] and state['threads'][-1]['closed'] is not None:
            require(not x['pending'] and (not s['inner']['A']['request'] or
                    s['inner']['A']['request']['start']!=state['accepted']),'revoked work')
        if frame['coupled'] is True:
            coverage(expected_run,rows,frame['body'],frame['charges'],model)
            require(frame['room']==s['room'] and
                    frame['body']['y'][model.X['ATP_J']]==x['past']['ATP_J'],'body')
        else:
            require(frame['coupled'] is False and frame['body'] is None and frame['room'] is None
                    and frame['charges'] is None,'wrong kind of cut')
    except (KeyError,TypeError,IndexError,AttributeError) as exc:
        raise Conflict('missing component') from exc


def store(path,previous,frame,abort=False):
    raw=canonical(frame)
    tip=digest([previous,raw])
    with closing(sqlite3.connect(path,isolation_level=None)) as con:
        con.execute('CREATE TABLE IF NOT EXISTS cuts(n INTEGER PRIMARY KEY,prev TEXT,tip TEXT,cut BLOB)')
        with local_transaction(con):
            last=con.execute('SELECT tip FROM cuts ORDER BY n DESC LIMIT 1').fetchone()
            require((last[0] if last else None)==previous,'stale writer')
            con.execute('INSERT INTO cuts(prev,tip,cut) VALUES (?,?,?)',
                        (previous,tip,zlib.compress(raw.encode(),1)))
            if abort:raise Conflict('cut interrupted')
    return tip


def restore(path,pin,run,actual,model):
    try:
        with closing(sqlite3.connect(path)) as con:
            row=con.execute('SELECT prev,tip,cut FROM cuts ORDER BY n DESC LIMIT 1').fetchone()
        require(row and pin and row[1]==pin,'missing/stale cut')
        raw=zlib.decompress(row[2]).decode()
        require(digest([row[0],raw])==pin,'damaged cut')
        frame=json.loads(raw)
        validate(frame,actual,run,model)
        return frame
    except (sqlite3.Error,zlib.error,UnicodeError,json.JSONDecodeError) as exc:
        raise Conflict('unreadable cut') from exc

