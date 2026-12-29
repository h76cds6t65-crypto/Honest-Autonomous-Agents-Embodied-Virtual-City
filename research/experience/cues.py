# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Cue and intention test rig. No dispatch, rewards, life history or background task."""
from ledger import Conflict,digest
from sequence import Trace

TRANSITIONS={
    "new":(None,"created"), "activate":("created","active"),
    "shelve":("active","shelved"), "sleep":("shelved","dormant"),
    "consider":("awakened","reconsidered"), "resume":("reconsidered","active"),
    "revise":("reconsidered","active"), "decline":("reconsidered","shelved")}

class Cues(Trace):
    """A separate append-only explanation trail for one synthetic intention."""
    def __init__(self,path,focus):
        self.focus=focus
        super().__init__(path,focus.owner,"cues",focus.run)

    def state(self):
        rows=self.entries()
        return rows[-1]["after"] if rows else None

    def event(self,who,key,tick,kind,*,permit,ref=None,query=None):
        if who!=self.owner:raise Conflict("owner")
        if not key or type(key)!=str or type(tick)!=int or tick<0:raise ValueError("id/time")
        if permit is not True:return "forbidden"
        rows=self.entries()
        token=digest([key,tick,kind,ref,query])
        for row in rows:
            if row["id"]==key:
                if row["token"]!=token:raise Conflict("changed report")
                return "duplicate"
        if rows and tick<=rows[-1]["tick"]:raise Conflict("time")
        before=self.state()
        item=dict(id=key,token=token,tick=tick,before=before,kind=kind,ref=ref,after=before)
        if kind in ("remember","cue","new"):
            found=self.focus.recall_source(who,ref,permit=permit)
            # A later withdrawal blocks lookup. A historical read cannot pose as a new cue.
            if not found or found["at"]>tick:return "no_evidence"
            if any(x["ref"]==ref and x["kind"]==kind for x in rows):return "duplicate"
            if kind=="cue" and found["at"]!=tick:return "historical_only"
            signal=found["value"]
        if kind in TRANSITIONS:
            prior,after=TRANSITIONS[kind]
            if before!=prior:raise Conflict("transition")
            item["after"]=after
            if kind=="new":item["goal"]=signal
            if kind=="revise":
                if not query:raise ValueError("revision")
                item["goal"]=query
        elif kind=="abandon":
            if before in (None,"abandoned"):raise Conflict("transition")
            item["after"]="abandoned"
        elif kind=="remember":
            item["fragment"]=signal
        elif kind in ("cue","search"):
            if kind=="search":
                if not query:raise ValueError("empty lookup")
                signal=query
            hits=[]
            for r in rows:
                if r["kind"]!="remember" or r["fragment"]!=signal:continue
                if self.focus.recall_source(who,r["ref"],permit=permit):hits.append(r["id"])
            item["hits"]=hits
            if kind=="cue" and before in ("shelved","dormant"):
                origin=next(v for v in rows if v["kind"]=="new")
                goal=next(v["goal"] for v in reversed(rows) if "goal" in v)
                if (signal==goal and self.focus.recall_source(who,origin["ref"],permit=permit)
                        and found["at"]>rows[-1]["tick"]):
                    item["after"]="awakened"
        else:raise ValueError("operation")
        self.append(len(rows),item)
        return item
