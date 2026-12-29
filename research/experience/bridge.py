# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""One-host research projection. Only a local test harness may supply the W34 ledger."""
import sqlite3
from contextlib import closing
from ledger import canonical,digest,local_transaction,Conflict

class Archive:
    """A single assigned endpoint per file. No principal or network authentication."""
    def __init__(self,path,owner):
        self.path=path
        if not isinstance(owner,str) or not owner:raise ValueError('owner')
        self.owner=owner
        with closing(self.open()) as db,local_transaction(db):
            db.execute('CREATE TABLE IF NOT EXISTS binding (n INTEGER PRIMARY KEY CHECK(n=1), owner TEXT NOT NULL)')
            db.execute('INSERT OR IGNORE INTO binding VALUES(1,?)',(owner,))
            self.check(db)
            db.execute('CREATE TABLE IF NOT EXISTS candidates (id TEXT PRIMARY KEY, evidence TEXT NOT NULL, payload TEXT NOT NULL)')
    def open(self):
        db=sqlite3.connect(self.path,isolation_level=None)
        db.execute('PRAGMA synchronous=FULL')
        return db
    def check(self,db):
        if db.execute('SELECT owner FROM binding WHERE n=1').fetchone()!=(self.owner,):
            raise Conflict('different recipient')
    def rows(self):
        import json
        with closing(self.open()) as db:
            self.check(db)
            return [json.loads(z[0])for z in db.execute('SELECT payload FROM candidates ORDER BY id')]
    def handle(self,sample,attended,derive,cut=lambda _:None):
        if sample is None:return 'no_input'
        if sample.get('observed_by')!=self.owner:raise Conflict('misdirected')
        if sample.get('trusted') is not True:return 'invalid'
        if attended is not True:return 'ignored'
        key=sample['event_id']
        fingerprint=digest(sample)
        with closing(self.open()) as db,local_transaction(db):
            self.check(db)
            prior=db.execute('SELECT evidence FROM candidates WHERE id=?',(key,)).fetchone()
            if prior:
                if prior[0]!=fingerprint:raise Conflict('changed evidence')
                return 'duplicate'
            # derive must be deterministic and side-effect free outside this transaction.
            item=dict(observation=sample,inference=derive(sample),status='candidate_only')
            db.execute('INSERT INTO candidates VALUES(?,?,?)',(key,fingerprint,canonical(item)))
            cut('before')
        cut('after')
        return 'recorded'

def witness(state,recipient):
    """Join the source and committed projection to the correct epoch, operation and tick."""
    fixture=state['fixture']
    if fixture['observer_id']!=recipient:return None
    rows=[o for o in state['observations'] if o['observer_id']==recipient and
          o['projection_status']=='PROJECTED' and o['claim_class']=='SYNTHETIC_OBSERVER'
          and o['visibility']=='LAB_ONLY' and o['kind']=='CONTACT']
    if not rows:return None
    if len(rows)!=1:raise Conflict('ambiguous')
    o=rows[0]
    receipts=[q for q in state['receipts'] if q['result']['status']=='COMMITTED'
             and q['result']['branch_id']==o['branch_id']==fixture['branch_id']
             and q['result']['operation_id']==o['operation_id']
             and q['result']['commit_revision']==o['source_revision']
             and q['result']['event_tick']==o['observation_tick']
             and q['result']['authority_epoch']==fixture['authority_epoch']
             and q['result']['command_sha256']==digest(q['command'])
             and q['result']['fixture_sha256']==digest(fixture)]
    if len(receipts)!=1:raise Conflict('unmatched projection')
    return dict(branch=o['branch_id'],operation=o['operation_id'],revision=o['source_revision'],
                epoch=fixture['authority_epoch'],at=o['observation_tick'],recipient=recipient)

def project(state,archive,channels,observe,derive,attention,cut=lambda _:None):
    ticket=witness(state,archive.owner)
    if ticket is None:return []
    statuses=[]
    for label,cue in channels:
        # Labels are synthetic co-occurring sensory tags, never instructions.
        key=canonical([ticket['branch'],ticket['epoch'],ticket['operation'],label])
        obs=observe(key,ticket['at'],label,cue,archive.owner)
        if obs is not None:
            if obs['event_id']!=key or obs['observed_by']!=ticket['recipient']:raise Conflict('route')
            obs=dict(obs,reference=ticket)
        statuses.append(archive.handle(obs,attention,derive,cut))
    return statuses

def attend(owner,recipient,decision,focus):
    """Keep prior protective stops independent of the observer's attention."""
    if owner!=recipient:return 'no_input'
    if not decision['accepted'] or decision['stop'] is not None:return 'diagnostic_only'
    if focus is not True:return 'ignored'
    return 'candidate_only'
