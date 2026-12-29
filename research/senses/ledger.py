# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Single-host event receipts for a deterministic offline fixture. No external actuator."""
import json,sqlite3
from hashlib import sha256
from contextlib import contextmanager
from pathlib import Path

def canonical(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)

def digest(x):return sha256(canonical(x).encode()).hexdigest()

@contextmanager
def local_transaction(conn):
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:conn.execute("ROLLBACK")
        raise

class Conflict(ValueError):pass

class Journal:
    """A step includes this tick's observation, prior command outcome and next command.
    On restart re-simulate from a clean deterministic fixture, verifying the committed prefix.
    Only insertion commits a new command. Replayed events never dispatch a second effect.
    """
    def __init__(self,path,transaction=local_transaction):
        self.db=sqlite3.connect(path,isolation_level=None,timeout=15)
        self.transaction=transaction
        self.db.execute('pragma synchronous=FULL')
        self.db.execute('create table if not exists frames (run text, step integer, parent text not null, '
                        'payload text not null, receipt text not null, primary key(run,step))')
    def close(self):self.db.close()
    def put(self,event,barrier=lambda phase:None):
        raw=canonical(event);run=event['run'];i=event['step']
        if not isinstance(run,str)or not run or type(i)!=int or i<0:raise ValueError('event')
        with self.transaction(self.db):
            cmd=event['command']
            if cmd['apply_step']!=i+1 or cmd['at']['step']!=i:raise Conflict('actuation order')
            parent='ROOT'
            if i:
                prev=self.db.execute('select receipt from frames where run=? and step=?',(run,i-1)).fetchone()
                if not prev:raise Conflict('gap')
                parent=prev[0]
            receipt=digest([parent,event])
            row=self.db.execute('select parent,payload,receipt from frames where run=? and step=?',(run,i)).fetchone()
            if row is not None:
                if row!=(parent,raw,receipt):raise Conflict('same ID, different evidence')
                return row[2],False
            self.db.execute('insert into frames values(?,?,?,?,?)',(run,i,parent,raw,receipt))
            barrier('before')
        barrier('after')
        return receipt,True
    def verify(self,run):
        parent='ROOT';size=0
        for i,p,s,h in self.db.execute('select step,parent,payload,receipt from frames where run=? order by step',(run,)):
            e=json.loads(s)
            if i!=size or e['step']!=i or e['run']!=run or parent!=p or digest([p,e])!=h:raise Conflict('broken prefix')
            size+=1;parent=h
        return size,parent
