# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Recreate the 96 failing schedules from review 08 and compare the offline candidate."""
from pathlib import Path
from dataclasses import replace
from tempfile import TemporaryDirectory
from itertools import permutations
import json,sys,os,subprocess
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parents[1]/"research"/name) for name in ("experience","senses")]
from sequence import Ordered, Identity, Observation, Context, Conflict, practice_only
from access import ingest, assign
from bridge import Archive
from focus import Focus, STATES
from cues import Cues

A=Identity("lab","A","M","rig","v1")
B=replace(A,resident="B")
C=Context("A","M","index+middle","original","balance")

def reject(fn,*args,**kwargs):
    try:fn(*args,**kwargs)
    except Conflict:return
    raise AssertionError("conflict was not rejected")

def item(db,seq,n,t):
    name,forces=seq[n]
    return name,Observation(A,db.route,1,n,t,tuple(forces),"OK" if forces else "LOST",
                            arrival_kind="simulated")

def press_rows():
    results=json.loads((here.parent/"20261229-experience/results.json").read_bytes())
    source=sorted((r for r in results["press"]["held"]["trials"] if r["mode"]=="history"),
                  key=lambda r:r["total_mm"])
    return [(s["trial"],s["measured_uN"]) for s in source]

def permutations_check(tmp):
    baseline=json.loads((here.parent/"20261229-framework-review/results.json").read_bytes())
    out=[]
    for idx,group in enumerate(baseline["order"]):
        seq=press_rows()
        seq.insert(idx,("offline_gap",[]))
        assert group["invalid_slot"]==idx and group["ordered_end"]==[3-idx,"unformed" if idx else "suggest_reuse"]
        assert {tuple(c["arrival"]) for c in group["cases"]}==set(permutations(range(4)))
        for j,case in enumerate(group["cases"]):
            path=tmp/f"s-{idx}-{j}"
            def open_series():return Ordered(path,A,C,[s[0] for s in seq])
            db=open_series()
            for i,n in enumerate(case["arrival"]):
                k,o=item(db,seq,n,i+4)
                status=db.deliver(k,o)
                assert status==("stop" if n==idx else "accepted")
                assert db.deliver(k,replace(o,arrival=8+i))=="duplicate"
                state=db.summary()
                assert state["faults_seen"]==int(idx in case["arrival"][:i+1])
                if i<3:assert state["prompt"]=="pending" and state["streak"] is None
                if i==1:
                    db.close()
                    db=open_series()
                    assert db.summary()==state
            db.close()
            db=open_series()
            state=db.summary()
            assert state["committed"]==4 and not state["commands"]
            assert [state["streak"],state["prompt"]]==group["ordered_end"]
            assert [v["occurrence"] for v in db.entries()]==list(range(4))
            assert [v["arrival"] for v in db.entries()]==[4+case["arrival"].index(i) for i in range(4)]
            out.append(dict(slot=idx,order=case["arrival"],before=case["end"],
                            after=group["ordered_end"],receipt=db.j.verify(db.run)[1]))
            db.close()
    assert len(out)==96
    return dict(runs=out,ending_cue_diffs=[sum(v["before"][1]!=v["after"][1] for v in out),0],
                ending_streak_diffs=[sum(v["before"][0]!=v["after"][0] for v in out),0],
                positive=sum(v["after"][1]=="suggest_reuse" for v in out),early_prompts=0)

def abort(path,stage):
    seq=press_rows()
    db=Ordered(path,A,C,[s[0] for s in seq])
    db.deliver(*item(db,seq,1,3))
    db.deliver(*item(db,seq,0,4),hook=lambda s:os._exit(54) if s==stage else None)
    raise AssertionError("failure injection skipped")

def recovery(tmp):
    seq=press_rows()
    ids=[s[0] for s in seq]
    report={}
    for stage in ("queued","before","after"):
        path=tmp/stage
        p=subprocess.run([sys.executable,"-I","-B",__file__,"abort",str(path),stage])
        assert p.returncode==54
        db=Ordered(path,A,C,ids)
        assert db.summary()["committed"]==2 and db.summary()["prompt"]=="pending"
        assert db.deliver(*item(db,seq,0,5))=="duplicate"
        key,o=item(db,seq,2,6)
        reject(db.deliver,key,replace(o,owner=B))
        reject(db.deliver,key,replace(o,route=replace(o.route,units=("N","N"))))
        reject(db.deliver,key,replace(o,arrival=1))
        db.deliver(key,o)
        reject(db.deliver,key,replace(o,values=(2.,2.)))
        assert db.summary()["prompt"]=="suggest_reuse"
        report[stage]=db.j.verify(db.run)
        db.close()
        reject(Ordered,path,B,replace(C,observer="B"),ids)
    assert len(set(tuple(v) for v in report.values()))==1
    db=Ordered(tmp/"stale",A,C,ids)
    for n in range(3):db.deliver(*item(db,seq,n,4+n if n<2 else 100))
    assert db.summary()["streak"]==0 and db.entries()[-1]["reason"]=="stale"
    db.close()
    return report

def mixed(tmp,train,pair):
    ids=[r["trial"] for r in train]
    for mask in range(32):
        file=tmp/f"mix-{mask}"
        a=Archive(file,"A")
        for j,rec in enumerate(train):ingest(a,("A",),bool(mask&(1<<j)),rec)
        if mask==31:prior=assign(a,"A",.058,True)
        for row in pair:a.handle(row["observation"],True,lambda _:row["inference"])
        a=Archive(file,"A")
        before=a.rows()
        assert practice_only(a,"A",.058,False,ids) is None
        reject(practice_only,a,"B",.058,True,ids)
        if mask==31:
            reject(assign,a,"A",.058,True)
            assert practice_only(a,"A",.058,True,ids)==prior
        else:reject(practice_only,a,"A",.058,True,ids)
        assert a.rows()==before
    return dict(typed_view_matches=True,missing_refused=31,records=len(before),plan=prior)

def attention(tmp):
    path=tmp/"focus"
    f=Focus(path,A,6)
    reads=[]
    def observe(key,t,source,value,**kw):
        return f.receive(A,key,t,source,permit=True,quality=kw.pop("quality","clear"),
            read=lambda:reads.append(key) or value,**kw)
    assert observe("e",0,"s","ignored_data",busy=True)=="missed"
    f.close()
    f=Focus(path,A,6)
    assert observe("e",0,"s","changed attention")=="duplicate"
    assert f.recall_source(A,"e",permit=True) is None and "ignored_data" not in str(f.entries())
    assert f.receive(A,"p",1,"s",permit=True,mode="predict",expect="page")=="predicted"
    assert observe("b",2,"s","fragment",quality="blurred")=="uncertain"
    assert f.next_look(A,"b",permit=True,busy=True)=="defer"
    assert observe("c",3,"s","page",busy=True,mode="look_again",parent="b")=="deferred"
    assert f.next_look(A,"b",permit=True)=="look_again"
    assert observe("c",4,"s","page",mode="look_again",parent="b")=="noticed"
    assert f.recall_source(A,"c",permit=True)==dict(kind="archive_read",origin="c",value="page",at=4)
    assert not f.recall_source(B,"c",permit=True)
    assert f.receive(A,"d",5,"private",permit=False,read=lambda:1/0)=="forbidden"
    assert observe("u",6,"other","blur",quality="blurred")=="uncertain"
    assert f.next_look(A,"u",permit=True,continue_goal=False)=="abandon"
    assert f.receive(A,"x",7,"other",permit=True,mode="abandon",parent="u")=="abandoned"
    assert observe("u2",8,"other","no",mode="look_again",parent="u")=="abandoned"
    assert f.receive(A,"rev",9,"s",permit=False,mode="revoke")=="forbidden"
    assert observe("more",10,"s","no")=="forbidden" and not f.recall_source(A,"c",permit=True)
    reject(f.receive,B,"wrong",11,"q",permit=True)
    reject(f.receive,A,"b",11,"s",permit=True)
    assert reads==["e","b","c","u"] and f.balance()==2
    assert set(e["state"] for e in f.entries())==set(STATES)
    f.close()
    f=Focus(tmp/"limit",A,0)
    assert observe("nothing",0,"s","no")=="budget_exhausted" and not f.entries()
    f.close()
    return dict(states=STATES,reads=reads,remaining=2,miss_retry="duplicate",recall_is_sample=False)

def intentions(tmp):
    p=tmp/"notes"
    f=Focus(tmp/"evidence",A,12)
    mem=Cues(p,f)
    def event(t,action,ref=None,query=None):
        return mem.event(A,str(t),t,action,ref=ref,query=query,permit=True)
    def see(t,key,token="paper",**kw):
        return f.receive(A,key,t,"desk",permit=True,quality="clear",read=lambda:token,**kw)
    see(0,"start")
    event(0,"remember","start")
    event(1,"new","start")
    event(2,"activate")
    event(3,"shelve")
    event(4,"sleep")
    assert event(5,"search",query="paper")["hits"]==["0"] and mem.state()=="dormant"
    assert event(6,"cue","start")=="historical_only"
    see(7,"other","tree")
    assert event(7,"cue","other")["hits"]==[] and mem.state()=="dormant"
    see(8,"missed",busy=True)
    assert event(8,"cue","missed")=="no_evidence"
    assert f.next_look(A,"missed",permit=True)=="look_again"
    see(9,"new",mode="look_again",parent="missed")
    assert event(9,"cue","new")["hits"]==["0"] and mem.state()=="awakened"
    mem.close()
    f.close()
    f=Focus(tmp/"evidence",A,12)
    mem=Cues(p,f)
    assert event(9,"cue","new")=="duplicate"
    assert event(10,"cue","new")=="duplicate"
    event(11,"consider")
    event(12,"decline")
    see(13,"again")
    assert event(13,"cue","again")["after"]=="awakened"
    event(14,"consider")
    event(15,"revise",query="margin")
    event(16,"shelve")
    see(17,"old")
    assert event(17,"cue","old")["after"]=="shelved"
    see(18,"newer","margin")
    assert event(18,"cue","newer")["after"]=="awakened"
    event(19,"abandon")
    mem.close()
    mem=Cues(p,f)
    see(20,"late","margin")
    assert event(20,"cue","late")["after"]=="abandoned"
    reject(mem.event,B,"r",22,"search",permit=True,query="paper")
    reject(mem.event,A,"r",22,"activate",permit=True)
    assert mem.event(A,"r",22,"search",permit=False,query="paper")=="forbidden"
    rows=mem.entries()
    assert len([r for r in rows if r["kind"]=="cue" and r["after"]=="awakened"])==3
    assert [r["goal"] for r in rows if "goal" in r]==["paper","margin"]
    mem.close()
    f.close()
    return rows

def run():
    with TemporaryDirectory()as d:
        tmp=Path(d)
        training=[dict(trial=str(n),valid=True,index=dict(mm=x,uN=x*300),
                       middle=dict(mm=x,uN=x*500))for n,x in enumerate([.01,.02,.03,.04,.05])]
        pair=[dict(observation=dict(observed_by="A",source="world",trusted=True,event_id=f"E{i}"),
                   inference=dict(kind="synthetic"))for i in range(2)]
        res=dict(focus=attention(tmp),ordered=permutations_check(tmp),restart=recovery(tmp),
                 mixed=mixed(tmp,training,pair),timeline=intentions(tmp))
        assert res["ordered"]["ending_cue_diffs"]==[36,0]
        assert res["ordered"]["ending_streak_diffs"]==[72,0] and res["ordered"]["positive"]==24
        return dict(result="PASS_WITH_SCOPE",**res)

if __name__=="__main__":
    if not __debug__:raise ValueError("enable assertions")
    if len(sys.argv)>1:abort(Path(sys.argv[2]),sys.argv[3])
    print(json.dumps(run(),sort_keys=True,indent=2))
