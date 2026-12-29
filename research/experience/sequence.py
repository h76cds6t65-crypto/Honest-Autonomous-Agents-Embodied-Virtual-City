# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline per-owner traces. Journal is a local, single-writer boundary, not a service."""
from dataclasses import asdict
import json
from ledger import Journal, Conflict, canonical, digest, local_transaction
from streams import Identity, Route, Intake, Observation
from practice import Context, Routine, SITES, plan

class Trace:
    """Append-only, one owner and experiment per file. A no-op is the only journal command."""
    def __init__(self, path, identity, kind, spec):
        self.owner = identity
        self.j = Journal(path)
        binding = canonical([asdict(identity),kind,spec])
        self.run = digest(binding)
        try:
            with local_transaction(self.j.db):
                self.j.db.execute("CREATE TABLE IF NOT EXISTS assignment(id INTEGER PRIMARY KEY CHECK(id=1), spec TEXT)")
                self.j.db.execute("INSERT OR IGNORE INTO assignment VALUES(1,?)",(binding,))
                if self.j.db.execute("SELECT spec FROM assignment").fetchall()!=[(binding,)]:
                    raise Conflict("different stream")
            self.j.verify(self.run)
        except BaseException:
            self.close()
            raise

    def close(self):
        self.j.close()

    def entries(self):
        return [json.loads(b)["item"] for b, in self.j.db.execute(
            "SELECT payload FROM frames WHERE run=? ORDER BY step",(self.run,))]

    def append(self, i, item, hook=lambda _:None):
        return self.j.put(dict(run=self.run,step=i,item=item,
                    command=dict(action="NO_ACTION",at=dict(step=i),apply_step=i+1)),hook)

class Ordered(Trace):
    """A finite, declared series. No inference from gaps. Replay is not live actuation."""
    def __init__(self,path,owner,context,ids,lag=16):
        if (context.observer,context.form)!=(owner.resident,owner.form) or not ids or len(set(ids))!=len(ids):
            raise Conflict("scope")
        if not all(type(q)==str and q for q in ids):raise ValueError("ids")
        self.ids=tuple(ids)
        self.context=context
        # The clock here counts trials, not the 480 Hz ticks within one press.
        self.route=Route(context.part,"external","plateau","pressure_pair",
                         "pressure_pair","local",("uN","uN"),(None,None),lag,"simulation")
        super().__init__(path,owner,"pressure_series",[asdict(context),self.ids,lag])
        self.j.db.execute("CREATE TABLE IF NOT EXISTS arrivals(pos INTEGER PRIMARY KEY, packet TEXT NOT NULL)")
        self.flush()

    def flush(self, hook=lambda _:None):
        current=self.entries()
        packets={i:json.loads(p) for i,p in self.j.db.execute("SELECT pos,packet FROM arrivals")}
        if any(packets.get(i)!=row for i,row in enumerate(current)):raise Conflict("prefix mismatch")
        i=len(current)
        while i in packets:
            self.append(i,packets[i],hook)
            i+=1

    def deliver(self, key, sample, hook=lambda _:None):
        if (sample.owner!=self.owner or sample.route!=self.route or sample.hz!=1 or
            type(sample.sample)!=int or not 0<=sample.sample<len(self.ids) or
            key!=self.ids[sample.sample] or type(sample.arrival)!=int or
            sample.arrival<sample.sample or sample.revision!=0):
            raise Conflict("wrong source or clock")
        i=sample.sample
        # Validate against the actual arrival tick, even when the prefix is incomplete.
        port=Intake(self.owner,1,[self.route])
        port.pending=sample.arrival
        _,issues,fresh=port.accept(sample.arrival,[sample])
        reason=issues.get(self.route.key)
        good=not issues and bool(fresh) and not sample.flags and all(v>0 for v in sample.values)
        stamped=dict(id=key,occurrence=i,arrival=sample.arrival,valid=good,
                     values=list(sample.values) if good else [],
                     reason=None if good else reason or "invalid",
                     evidence=digest([key,sample.event,sample.values,sample.status,sample.flags,sample.error_abs]))
        with local_transaction(self.j.db):
            old=self.j.db.execute("SELECT packet FROM arrivals WHERE pos=?",(i,)).fetchone()
            if old:
                if json.loads(old[0])["evidence"]!=stamped["evidence"]:raise Conflict("changed input")
            else:
                self.j.db.execute("INSERT INTO arrivals VALUES(?,?)",(i,canonical(stamped)))
        if not old:hook("queued")
        self.flush(hook)
        return "duplicate" if old else ("accepted" if good else "stop")

    def summary(self):
        self.j.verify(self.run)
        rows=self.entries()
        routine=Routine(self.context)
        for row in rows:
            routine.record(row["id"],self.context,row["values"],row["valid"])
        ready=len(rows)==len(self.ids)
        return dict(committed=len(rows),streak=routine.streak if ready else None,
                    prompt=routine.suggest(self.context,True) if ready else "pending",
                    faults_seen=sum(not json.loads(r[0])["valid"] for r in self.j.db.execute(
                        "SELECT packet FROM arrivals")),commands=0)

def practice_only(store, recipient, total, authorized, expected):
    """Select a typed, declared subseries from an assigned lab archive. Never edit it."""
    if authorized is not True:return None
    if store.owner!=recipient:raise Conflict("wrong recipient")
    chosen=[]
    ids=set(expected)
    if len(ids)!=5:raise Conflict("expected five distinct trials")
    for entry in store.rows():
        o=entry["observation"]
        if o["observed_by"]!=recipient:raise Conflict("foreign recipient")
        if o.get("source")!="M14/press01":
            if o["event_id"] in ids:raise Conflict("reserved ID")
            continue
        if o["event_id"] not in ids:continue
        if (o["trusted"] is not True or o.get("window")!=[192,227] or o.get("hz")!=480 or
            entry["inference"]!={"kind":"pressure_pair","version":1}):
            raise Conflict("invalid practice")
        chosen.append(dict(trial=o["event_id"],valid=True,**{k:o[k] for k in SITES}))
    if {r["trial"] for r in chosen}!=ids:raise Conflict("incomplete history")
    return plan(total,"history",chosen)
