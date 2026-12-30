# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline, single-writer extension of the daily fixture. No resident runtime."""
from copy import deepcopy
from collections import defaultdict

from actors import deliver, observation, social, transfer
from daybook import Daybook, MAIL, initial, observer, personal, reduce_frame
from ledger import Conflict, canonical, digest
from room import PEERS, integer, require

MODEL = 'shelf/1'
MAX_REV = 2**63 - 1


def label(x):
    return type(x) is str and 0 < len(x) <= 64 and x.isascii() and x.isalnum()


def genesis(catalog):
    """Catalog is pinned at branch creation. Entries: (object ID, owner, mm)."""
    require(type(catalog) is list and catalog, 'empty catalog')
    s = initial()
    template = s.pop('book')
    s.update(books={}, tips={}, loans={})
    for row in catalog:
        require(type(row) in (tuple, list) and len(row) == 3, 'bad catalog')
        oid, owner, position = row
        require(label(oid) and oid not in s['books'] and owner in PEERS
                and integer(position, 0, 500), 'bad catalog')
        b = dict(template, object_id=oid, owner=owner, holder=owner, position_mm=position)
        s['books'][oid] = b
        s['tips'][oid] = digest([MODEL, 'genesis', b])
        s['loans'][oid] = None
    return s


def invitation_id(run, sender, target, oid, revision, tag):
    """Opaque routing ID, never a permission by itself."""
    return digest([run, sender, target, oid, revision, tag])


def rights(s, raw):
    require(type(raw) is list, 'ACL required')
    allowed = set()
    for g in raw:
        require(type(g) is list and len(g) in (3, 4) and all(type(x) is str for x in g),
                'invalid ACL')
        require(g[1] in PEERS and g[-1] in s['books'] and
                ((g[0] == 'view' and len(g) == 3) or
                 (g[0] == 'offer' and len(g) == 4 and g[2] in PEERS and g[1] != g[2])),
                'invalid ACL')
        require(tuple(g) not in allowed, 'duplicate ACL')
        allowed.add(tuple(g))
    return allowed


def transport(s, now, acl):
    """Revoke per sender/recipient/object before processing deliveries."""
    events = {}
    for key, v in sorted(s['invites'].items()):
        channel = ('offer', v['sender'], v['target'], v['book'])
        routes = [v['sender'] + v['target']] if channel in acl else []
        # Isolate the legacy pair-wide delivery check to this envelope.
        events.update(deliver({'invites': {key: v}}, now, routes))
    return events


def offer(s, p, task, now, acl, run):
    require(set(task) == {'op','target','object','revision','tag'}, 'offer fields')
    q, oid, rev, tag = (task[k] for k in ('target','object','revision','tag'))
    require(q in PEERS and label(oid) and label(tag) and integer(rev, 0, MAX_REV)
            and ('offer',p,q,oid) in acl, 'offer denied')
    b = s['books'][oid]
    require(b['revision'] == rev, 'stale offer')
    key = invitation_id(run,p,q,oid,rev,tag)
    social({'book': b, 'invites': s['invites']},p,'send',key,q,now,[p+q],run)
    return dict(reason='SOCIAL', data='sent', envelope=key)


def propose(s, p, task, now, acl, run):
    require(type(task) is dict and type(task.get('op')) is str, 'unknown task')
    op = task['op']
    if op not in MAIL + ('withdraw', 'inspect'):
        return personal(s,p,task,now,(),run)
    require(s['bodies'][p]['rest_status'] == 'awake', 'not awake')
    if op == 'inspect':
        oid = task.get('object')
        require(set(task) == {'op','object','visible'} and label(oid)
                and task['visible'] is True and ('view', p, oid) in acl, 'not visible')
        require(observation(run,p,now,oid,False) == 'noticed', 'unnoticed')
        b = s['books'][oid]
        seen = dict(at=now, origin='world_observation', object_id=oid,
                    revision=b['revision'], position_mm=b['position_mm'])
        s['seen'][p].append(seen)
        return dict(reason='OBSERVED',data=seen)
    if op == 'send':
        return offer(s,p,task,now,acl,run)
    key = task.get('key')
    require(set(task) == {'op','key'} and label(key) and key in s['invites'], 'unavailable')
    v = s['invites'][key]
    if op == 'withdraw':
        require(v['sender'] == p and v['revoked'] is None and v['used'] is None,
                'unavailable')
        v['revoked'] = now
        v['pending'] = None
        return dict(reason='SOCIAL',data='withdrawn',envelope=key)
    if op in ('accept','decline'):
        require(v['target'] == p and v['revoked'] is None and v['attention'] is not None,
                'unavailable')
        if op == 'accept':
            require(s['books'][v['book']]['revision'] == v['revision'], 'stale offer')
    status = social(s,p,op,key,None,now,(),run)
    return dict(reason='UNATTENDED' if status == 'missed' else 'SOCIAL',
                data=status,envelope=key)


def candidate(s, p, change, movement, now):
    """Preflight against the common post-consent snapshot, with no shared mutation."""
    require(type(change) is dict and label(change.get('id')), 'invalid object')
    oid = change['id']
    require(oid in s['books'] and s['books'][oid]['holder'] == p, 'not held')
    b = s['books'][oid].copy()
    loan = s['loans'][oid]
    data = change.copy()
    op = data.get('op')
    box = {}
    used = None
    if op == 'lend':
        key = data.get('invitation')
        require(loan is None and label(key) and key in s['invites'], 'no loan authority')
        v = s['invites'][key]
        require(v['book'] == oid and v['sender'] == p and
                data.pop('target',None) == v['target'], 'wrong loan scope')
        box[key] = v.copy()
        used = loan = key
    elif op == 'return':
        require(loan is not None and data.pop('loan',None) == loan, 'wrong return')
        require(s['invites'][loan]['target'] == p and s['invites'][loan]['book'] == oid,
                'wrong return')
        loan = None
    changed = transfer({'book': b, 'invites': box},p,data,movement,now)
    require(changed['revision'] <= MAX_REV, 'revision exhausted')
    delta = dict(object_id=oid, prior=s['tips'][oid], actor=p, operation=op,
                 prior_loan=s['loans'][oid], loan=loan, book=changed)
    return dict(delta, tip=digest(delta)), used


def invariant(s):
    for oid,b in s['books'].items():
        key = s['loans'][oid]
        require(b['object_id']==oid and (key is None)==(b['holder']==b['owner']),
                'custody invariant')
        if key is not None:
            v = s['invites'][key]
            require(v['used'] is not None and v['book']==oid and
                    v['sender']==b['owner'] and v['target']==b['holder'] and
                    b['revision'] > v['revision'], 'loan invariant')


def window(previous, frame, run):
    # Use daily/1 for the clock, budgets, gap handling and environment only.
    if 'gap_s' in frame:
        return reduce_frame(previous,frame,run)
    require(set(frame)=={'boundary','budget','rights','tasks'}, 'frame fields')
    acl = rights(previous,frame['rights'])
    tasks = frame['tasks']
    require(type(tasks) is dict and set(tasks) <= set(PEERS), 'invalid subjects')
    clock = dict(previous,invites={})
    s, out = reduce_frame(clock,dict(tasks={},grants=[],boundary=frame['boundary'],
                                    budget=frame['budget']),run)
    require(set(tasks) <= set(out['scheduler']['resident_slot']), 'unallocated proposal')
    del out['object_delta'],out['object_issue']
    s['invites'] = deepcopy(previous['invites'])
    now = out['window']
    out['transport'] = transport(s,now,acl)
    issues = {}
    motions = {}
    # Revoke first so same-window read and acceptance cannot see a withdrawn invitation.
    def phase(p):
        t = tasks[p]
        return (0 if type(t) is dict and t.get('op')=='withdraw' else 1,p)

    for p in sorted(tasks,key=phase):
        t = tasks[p]
        tentative = deepcopy(s)
        try:
            result = propose(tentative,p,t,now,acl,run)
        except Conflict as err:
            out['people'][p] = dict(reason='REJECTED',issue=str(err))
            continue
        s = tentative
        out['people'][p] = result
        if t.get('change') is not None:
            motions[p] = t['change']

    # Exclude unauthorized proposals before grouping. No order-dependent hand-offs.
    groups = defaultdict(list)
    for p, change in motions.items():
        try:
            delta, used = candidate(s,p,change,out['people'][p]['data'],now)
        except Conflict as err:
            issues[p] = str(err)
            continue
        groups[delta['object_id']].append((delta,used))
    deltas = {}
    for oid, group in sorted(groups.items()):
        if len(group) != 1:
            for delta,_ in group:
                issues[delta['actor']] = 'contended object'
            continue
        delta, used = group[0]
        if used is not None:
            s['invites'][used]['used'] = now
        s['books'][oid] = delta['book'].copy()
        s['loans'][oid] = delta['loan']
        s['tips'][oid] = delta['tip']
        deltas[oid] = delta
    invariant(s)
    out.update(object_deltas=deltas,object_issues=issues)
    return s,out


class Shelf(Daybook):
    """One pinned catalog per anonymous lab branch. Audit data stays in the test process."""
    def __init__(self,path,branch,catalog):
        require(type(branch) is str and branch.startswith('lab/') and len(branch)>4,
                'lab branch required')
        self.seed = genesis(catalog)
        super().__init__(path,'lab/'+digest([MODEL,branch,self.seed]))
        if not self.rows:
            self.state = deepcopy(self.seed)

    def prepare(self,frame):
        i = len(self.rows)
        state, out = window(self.state if i else self.seed,frame,self.run)
        return state,dict(run=self.run,step=i,parent=self.tail,input=frame,output=out,
                          state_digest=digest(state),command=dict(at=dict(step=i),
                          action='NO_ACTION',apply_step=i+1))

    def project(self,who):
        require(not self.dirty, 'reopen interrupted journal')
        return observer(self.state,who)

    def history(self,oid):
        """Audit only. The returned history cannot mutate the journal."""
        require(not self.dirty and oid in self.seed['books'], 'unknown history')
        prior = self.seed['tips'][oid]
        version = 0
        result = []
        for event, receipt in self.rows:
            d = event['output'].get('object_deltas',{}).get(oid)
            if d is None:
                continue
            version += 1
            require(d['prior']==prior and d['book']['revision']==version and
                    d['tip']==digest({k:v for k,v in d.items() if k!='tip'}),
                    'broken object history')
            result.append(dict(step=event['step'],receipt=receipt,delta=deepcopy(d)))
            prior = d['tip']
        require(prior==self.state['tips'][oid], 'wrong tip')
        return result

    def checkpoint(self):
        """Pin this independently of the journal. A valid prefix alone cannot prove recency."""
        require(not self.dirty, 'reopen interrupted journal')
        require(self.j.verify(self.run) == (len(self.rows), self.tail), 'divergent journal')
        sid = digest(self.state)
        expected = self.rows[-1][0]['state_digest'] if self.rows else digest(self.seed)
        require(sid == expected, 'state mismatch')
        return dict(model=MODEL, run=self.run, records=len(self.rows), tail=self.tail,
                    state=sid, object_tips=self.state['tips'].copy())

    @classmethod
    def restore(cls, path, branch, catalog, anchor):
        """Exact restore of an existing archive with a separately trusted checkpoint."""
        from pathlib import Path
        require(type(anchor) is dict and Path(path).is_file(), 'missing restore input')
        db = cls(path, branch, catalog)
        try:
            require(canonical(db.checkpoint()) == canonical(anchor), 'checkpoint mismatch')
        except BaseException:
            db.close()
            raise
        return db
