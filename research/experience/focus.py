# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Six-state offline observation protocol. No camera, resident, or external operation."""
from ledger import Conflict,digest
from sequence import Trace

STATES=("missed","noticed","uncertain","predicted","forbidden","abandoned")

class Focus(Trace):
    def __init__(self,path,owner,budget):
        if type(budget)!=int or budget<0:raise ValueError("invalid budget")
        super().__init__(path,owner,"focus",budget)
        self.budget=budget

    def balance(self):
        return self.budget-sum(r['cost'] for r in self.entries())

    def receive(self,who,key,tick,source,*,permit,mode="observe",parent=None,
                busy=False,quality=None,read=None,expect=None):
        if who!=self.owner:raise Conflict("owner")
        if not all(type(v)==str and v for v in (key,source)) or type(tick)!=int or tick<0:
            raise ValueError("identity or time")
        rows=self.entries()
        by_key={v["id"]:v for v in rows}
        if mode not in ("observe","look_again","predict","abandon","revoke"):
            raise ValueError("mode")
        token=digest([key,tick,source,mode,parent,quality,expect])
        if key in by_key:
            if by_key[key]["token"]!=token:raise Conflict("changed observation header")
            # A retry has no authority to sample again, even if the caller changed attention.
            return "duplicate"
        if rows and rows[-1]["tick"]>=tick:raise Conflict("requires a later tick")
        if parent is not None and (parent not in by_key or by_key[parent]["source"]!=source):
            raise Conflict("reference")
        if mode=="look_again" and (not parent or by_key[parent]["state"] not in ("missed","uncertain","noticed")):
            raise Conflict("new observation needs a prior sample")
        if mode=="abandon" and not parent:raise Conflict("no target")
        prior=[r["state"] for r in rows if r["source"]==source]
        item=dict(id=key,source=source,tick=tick,token=token,parent=parent,mode=mode,cost=0)
        if permit is not True or mode=="revoke" or "forbidden" in prior:
            state="forbidden"
        elif mode=="abandon" or "abandoned" in prior:
            state="abandoned"
        elif mode=="predict":
            state="predicted"
            item["hypothesis"]=expect
        else:
            if not self.balance():return "budget_exhausted"
            if mode=="look_again" and busy:return "deferred"
            if quality not in ("clear","blurred") or not callable(read):raise ValueError("sample")
            # Synthetic acquisition only. Missed content stays out of the subjective record.
            value=read()
            item["cost"]=1
            state="missed" if busy else "uncertain" if quality=="blurred" else "noticed"
            if state in ("noticed","uncertain"):item["value"]=value
        item["state"]=state
        self.append(len(rows),item)
        return state

    def recall_source(self,who,key,*,permit):
        if who!=self.owner or permit is not True:return None
        rows=self.entries()
        item=next((r for r in rows if r["id"]==key),None)
        if not item or item["state"]!="noticed":return None
        if any(v["state"]=="forbidden" and v["source"]==item["source"] for v in rows):return None
        return dict(kind="archive_read",origin=key,at=item["tick"],value=item["value"])

    def next_look(self,who,key,*,permit,busy=False,continue_goal=True):
        if who!=self.owner or permit is not True:return "blocked"
        rows=self.entries()
        item=next((v for v in rows if v["id"]==key),None)
        if not item:return "unknown"
        latest=next(v for v in reversed(rows) if v["source"]==item["source"])
        if latest["state"] in ("abandoned","forbidden") or latest!=item:return "blocked"
        if not continue_goal:return "abandon"
        if busy:return "defer"
        if item["state"] in ("uncertain","missed"):
            return "look_again" if self.balance() else "no_budget"
        return "none"
