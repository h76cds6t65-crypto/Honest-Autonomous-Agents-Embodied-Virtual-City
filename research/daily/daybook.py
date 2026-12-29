# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""One trusted audit process, one isolated journal per synthetic branch. No actuators."""
from copy import deepcopy
import json

from actors import deliver, motion, observation, rest, social, transfer
from ledger import Journal, Conflict, canonical, digest, local_transaction
from streams import stamp
from room import DT, PEERS, allocate, advance, init_room, integer, require

VERSION = 'daily/1'
SLEEP = ('settle','sleep','dream_sample','wake_alarm','wake_rest','resume')
MAIL = ('send','miss','notice','accept','decline','exit')


def initial():
    return dict(steps=0, wall_s=0, epoch=0, room=init_room(), slots=0,
                wait=dict.fromkeys(PEERS,0), served=dict.fromkeys(PEERS,0),
                bodies={p:dict(rest_status='awake', sleep_proxy=0, candidate=None,
                               arousal_source=None, last_recall=None) for p in PEERS},
                invites={}, seen={p:[] for p in PEERS},
                book=dict(object_id='book-01', owner='A', holder='A', revision=0,
                          wear=0, geometry_version=1, position_mm=100, updated=None,
                          origin='initial'))


def observer(s, who):
    """Subject-side projection of a lab record. Caller is the trusted fixture."""
    require(who in PEERS, 'invalid observer')
    v = dict(body=s['bodies'][who], observations=s['seen'][who], mail={})
    for key, x in s['invites'].items():
        if x['revoked'] is not None:
            continue
        if who == x['sender']:
            v['mail'][key] = dict(sent=x['sent'], reply=x['reply'])
        elif who == x['target'] and x['delivery'] is not None:
            item = dict(delivery=x['delivery'])
            if x['attention'] is not None:
                item.update({a:x[a] for a in ('attention','sender','invitation',
                                                'book','revision','decision','consent')})
            v['mail'][key] = item
    return deepcopy(v)


def personal(s, p, task, now, grants, run):
    body = s['bodies'][p]
    require(type(task) is dict and type(task.get('op')) is str, 'unknown task')
    op = task['op']
    keys = {'op'}
    if op in SLEEP:
        if op.startswith('wake_'):
            keys.add('recall')
        data = rest(body, op, now, task.get('recall'))
        code = 'BODY'
    else:
        require(body['rest_status'] == 'awake', 'not awake')
        if op in MAIL:
            keys.add('key')
            if op == 'send':
                keys.add('target')
            data = social(s,p,op,task.get('key'),task.get('target'),now,grants,run)
            code = 'UNATTENDED' if data == 'missed' else 'SOCIAL'
        elif op == 'inspect':
            keys.add('visible')
            require(task.get('visible') is True, 'no line of sight')
            require(observation(run,p,now,'book-01',False) == 'noticed','not observed')
            book = s['book']
            data = dict(at=now, object_id=book['object_id'], revision=book['revision'],
                        position_mm=book['position_mm'], origin='world_observation')
            s['seen'][p].append(data)
            code = 'OBSERVED'
        elif op == 'idle':
            # The fixture supplies the choice. Silence alone never sets this code.
            data, code = None, 'CHOSEN_IDLE'
        elif op == 'motion':
            keys.update(('evidence','change'))
            data, code = motion(task.get('evidence'),p,now), 'MOTION'
        else:
            raise Conflict('unknown task')
    require(set(task) == keys, 'unexpected or missing task field')
    return dict(reason=code, data=data)


def reduce_frame(previous, frame, run):
    s = deepcopy(previous)
    now = s['steps']
    if 'gap_s' in frame:
        require(set(frame) == {'gap_s'} and integer(frame['gap_s'],1,86400*365),
                'uncovered interval')
        start = s['wall_s']
        s['wall_s'] += frame['gap_s']
        s['epoch'] += 1
        return s, dict(reason='OFFLINE_GAP', from_s=start, to_s=s['wall_s'],
                       epoch=s['epoch'], sim_time_s=now*DT)
    require(set(frame) == {'boundary','budget','grants','tasks'}, 'frame fields')
    grants, tasks = frame['grants'], frame['tasks']
    require(type(grants) is list and all(type(g) is str and len(g)==2 and
            g[0] in PEERS and g[1] in PEERS and g[0]!=g[1] for g in grants)
            and len(set(grants)) == len(grants), 'unknown ACL')
    require(type(tasks) is dict and set(tasks) <= set(PEERS), 'unknown subject')
    room = advance(s['room'],now,frame['boundary'])
    schedule = allocate(s,frame['budget'])
    transport = deliver(s,now,grants)
    outcomes = {}
    # Actions are proposals only for allocated slots. Never queue an unscheduled
    # private choice. Input must be resubmitted explicitly in a later window.
    require(set(tasks) <= set(schedule['resident_slot']), 'unallocated proposal')
    changes = []
    for p in PEERS:
        if p not in schedule['resident_slot']:
            outcomes[p] = dict(reason='COMPUTE_STARVED')
        elif p not in tasks:
            outcomes[p] = dict(reason='NO_INPUT')
        else:
            # A failed local proposal has no effect on other subjects or the clock.
            tentative = deepcopy(s)
            try:
                outcomes[p] = personal(tentative,p,tasks[p],now,grants,run)
            except Conflict as failure:
                outcomes[p] = dict(reason='REJECTED', issue=str(failure))
                continue
            s = tentative
            if tasks[p].get('change') is not None:
                changes.append(p)
    # Read old revision, process all social changes first, then try the transfer.
    # Discard only the failed object change, never a concurrent withdrawal.
    delta = issue = None
    if changes:
        tentative = deepcopy(s)
        try:
            require(len(changes) == 1,'contended object')
            p = changes[0]
            delta = transfer(tentative,p,tasks[p]['change'],outcomes[p]['data'],now)
            s = tentative
        except Conflict as failure:
            issue = str(failure)
    s['steps'] += 1
    s['wall_s'] += DT
    clock = stamp(s['steps'] * DT - 1,1)
    return s, dict(window=now,epoch=s['epoch'],clock=clock,wall_s=s['wall_s'],
                   environment=room,scheduler=schedule,transport=transport,
                   people=outcomes, object_delta=delta, object_issue=issue)


class Daybook:
    """Validate by deterministic replay on open. One writer, synthetic data only."""
    def __init__(self,path,branch):
        require(type(branch) is str and branch.startswith('lab/') and len(branch)>4,
                'lab branch required')
        self.run = digest([VERSION,branch,PEERS,DT])
        self.j = Journal(path)
        self.state = initial()
        self.rows = []
        self.tail = 'ROOT'
        self.dirty = False
        try:
            with local_transaction(self.j.db):
                self.j.db.execute('CREATE TABLE IF NOT EXISTS daily_binding('
                                  'only INTEGER PRIMARY KEY CHECK(only=1), run TEXT NOT NULL)')
                self.j.db.execute('INSERT OR IGNORE INTO daily_binding VALUES(1,?)',(self.run,))
                require(self.j.db.execute('SELECT run FROM daily_binding').fetchall()
                        == [(self.run,)], 'wrong branch')
                require(not self.j.db.execute('SELECT 1 FROM frames WHERE run<>?',
                        (self.run,)).fetchone(), 'foreign journal')
            count, head = self.j.verify(self.run)
            for raw, receipt in self.j.db.execute(
                    'SELECT payload,receipt FROM frames WHERE run=? ORDER BY step',(self.run,)):
                old = json.loads(raw)
                nxt, computed = self.prepare(old['input'])
                require(canonical(computed) == raw, 'semantic replay mismatch')
                self.accept(nxt, computed, receipt)
            require(len(self.rows) == count and self.tail == head,'concurrent recovery')
        except BaseException:
            self.close()
            raise

    def prepare(self,frame):
        i = len(self.rows)
        nxt, out = reduce_frame(self.state,frame,self.run)
        event = dict(run=self.run, step=i, parent=self.tail, input=frame, output=out,
                     state_digest=digest(nxt), command=dict(at=dict(step=i),
                     action='NO_ACTION',apply_step=i+1))
        return nxt,event

    def accept(self,nxt,event,receipt):
        self.state = nxt
        self.tail = receipt
        self.rows.append((event, receipt))

    def submit(self,run,i,frame,hook=lambda phase:None):
        require(not self.dirty,'reopen after interrupted commit')
        require(run == self.run and integer(i,0,len(self.rows)), 'wrong run or gap')
        require(type(frame) is dict,'unknown input')
        frame = json.loads(canonical(frame))
        if i < len(self.rows):
            old, receipt = self.rows[i]
            require(canonical(frame)==canonical(old['input']),'conflicting retry')
            return receipt,False
        nxt,event = self.prepare(frame)
        self.dirty = True
        receipt, fresh = self.j.put(event,hook)
        self.accept(nxt,event,receipt)
        self.dirty = False
        return receipt,fresh

    def close(self):
        self.j.close()

    def __enter__(self):
        return self

    def __exit__(self,*exc):
        self.close()
