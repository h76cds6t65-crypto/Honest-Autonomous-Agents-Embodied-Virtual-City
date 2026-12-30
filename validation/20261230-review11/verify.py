# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline paired checks. Input is a private or locally regenerated Daily 04 timeline."""
import sys,json,tempfile,lzma,hashlib
from pathlib import Path
from copy import deepcopy
from collections import Counter
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parents[1]/'research'/part) for part in ('daily','experience','senses')]
from ledger import Conflict,digest
from streams import Identity
from lab_boundaries import Lineage,Rooms,Window,Sources
from lab_perspective import partition,before,vocabulary,candidates,facets,Profile,Accord
from lab_inner import DAY,react,initial
if not __debug__:
    raise RuntimeError('assertions required')


def reject(fn,*args,**kwargs):
    try:
        fn(*args,**kwargs)
    except Conflict:
        return
    raise AssertionError(fn)


def observations(source):
    report=json.loads((here.parent/'20261230-daily04/results.json').read_bytes())
    raw=lzma.decompress(b''.join(f.read_bytes() for f in sorted(source.glob('series.xz.*'))))
    assert hashlib.sha256(raw).hexdigest()==report['sha256']
    stream=(json.loads(l) for l in raw.splitlines())
    a=partition(stream,report['anchor'])
    assert sum(len(m['reflections']) for m in a.values())==103
    assert sum(len(m['reviews']) for m in a.values())==96
    return a


def ident(a,p):
    return Identity(a['origin'],p,'M','lab-review','v1')


def lineage(a):
    actor=ident(a,'A')
    first=before(a,DAY*30-1)
    second=before(a,DAY*60-1)
    with tempfile.TemporaryDirectory() as tmp:
        name=Path(tmp)/'history'
        db=Lineage(name,actor)
        start=db.pin()
        pin=db.commit(actor,start,first,'fixture-1')
        db.close()
        reject(Lineage,name,actor,start)
        reject(Lineage,name,ident(a,'C'),pin)
        db=Lineage(name,actor,pin)
        reject(db.commit,actor,pin,first,'fixture-2')
        reject(db.commit,actor,pin,dict(second,owner='B'),'fixture-2')
        reject(db.commit,actor,pin,dict(second,origin='other'),'fixture-2')
        end=db.commit(actor,pin,second,'fixture-2')
        reject(db.commit,actor,pin,a,'fixture-1')
        assert db.entries()[0]['evidence']==digest(first) and end['count']==2
        db.close()
        db=Lineage(name,actor,end)
        assert db.pin()==end and db.entries()[1]['prior']==pin['tip']
        db.close()
    return dict(versions=end['count'],earlier_retained=True,carrier_change='synthetic',stale='rejected')


def housing(a):
    who=ident(a,'A')
    other=ident(a,'D')
    rooms=Rooms()
    assert len(rooms.neighbours)==4 and not rooms.visits
    reject(Window,rooms,'B',who,['book'],grantor='B')
    reject(rooms.edit,'C','B','A','offer')
    rooms.edit('B','B','A','offer')
    reject(rooms.edit,'B','B','A','accept')
    reject(Window,rooms,'B',who,['book'],grantor='B')
    rooms.edit('A','B','A','accept')
    reject(Window,rooms,'B',who,['private notes'],grantor='B')
    reject(Window,rooms,'B',who,['book'],grantor='A')
    calls=[]
    def read(obj):
        calls.append(obj)
        return 202 if len(calls)==1 else 182
    w=Window(rooms,'B',who,['book'],grantor='B')
    try:
        reject(w.look,other,'x',1,['book'],read)
        assert w.look(who,'x',1,['book','tile'],read)=='ask'
        assert w.look(who,'z',2,['tile'],read)=='forbidden'
        assert w.look(who,'n',3,['book'],read,visible=None)=='forbidden'
        assert not calls
        assert w.look(who,'one',4,['book'],read)=='noticed'
        assert w.look(who,'one',4,['book'],read)=='duplicate'
        notes=Sources(w)
        for i,mode in enumerate(('hypothesis','possible','fantasy')):
            notes.record(who,mode,('stays','moves','flies')[i],5+i,['one'])
        reject(notes.record,who,'revision','invented',8,['one'])
        reject(notes.record,who,'observed','flies',9,['one'])
        reject(notes.versions,other)
        assert w.look(who,'two',10,['book'],read,parent='one')=='noticed'
        notes.record(who,'revision','changed',11,['one','two'])
        saved=notes.versions(who)
        assert not any(z['world_fact'] for z in saved)
        assert [x['value'] for x in w.focus.entries()]==[202,182]
        assert saved[0]['text']=='stays' and saved[-1]['prior']==digest(saved[-2])
        saved.clear()
        assert len(notes.versions(who))==4
        w.revoke('B')
        assert w.look(who,'x',12,['book'],read)=='forbidden'
    finally:
        w.close()
    for operation in ('revoke','alone','leave'):
        w=Window(rooms,'B',who,['book'],grantor='B')
        rooms.edit('A' if operation=='leave' else 'B','B','A',operation)
        rooms.edit('B','B','A','offer')
        rooms.edit('A','B','A','accept')
        assert w.look(who,'again',13,['book'],read)=='forbidden'
        w.close()
    assert calls==['book','book']
    return dict(space=dict(rooms=4,stale_handles=3,preloaded_friendships=0),
        joint=dict(read_calls=len(calls),ambiguous='ask',forbidden_reads=0),
        origin=dict(samples=2,private_versions=4,fabricated_facts=0))


def histories(by):
    a=by['A']
    c=by['C']
    base=before(a,DAY-1)
    assert not candidates(base)
    v=vocabulary(a,'A',[8,6])
    reject(vocabulary,a,'B',[8,6])
    reject(vocabulary,dict(a,reviews=a['reviews']+c['reviews']),'A',[8,6])
    assert v==vocabulary(dict(a,reviews=a['reviews']*2),'A',[8,6])
    assert v['reading']=='uncertain' and len(v['counts'])>=2
    assert vocabulary(base,'A',[8,6])['reading']=='uncertain'
    for actor,item in by.items():
        assert item['owner']==actor
    p=Profile('A')
    options=candidates(a)
    assert 'self' in options and len(options)>=2
    reject(p.edit,'A',base,'open',topic='self')
    for topic in sorted(options)[:2]:
        p.edit('A',a,'open',topic=topic)
    k=sorted(options)[0]
    reject(p.edit,'A',a,'reframe',topic=k,text='unexpected')
    p.edit('A',a,'question',topic=k)
    p.edit('A',a,'reframe',topic=k,text='Which earlier observations are still useful?')
    for topic in list(p.topics):
        p.edit('A',a,'abandon',topic=topic)
    assert set(p.topics.values())=={'abandon'} and len(p.history)==6
    cold=facets(base)
    long=facets(a)
    assert not cold['longitudinal'] and long['longitudinal']
    setback=next(t for t,value in a['attempts'] if value is False)
    n=before(a,setback)
    later=before(a,setback+DAY)
    p=Profile('A')
    reject(p.edit,'B',n,'prefer',form='S')
    reject(p.edit,'A',n,'describe',score=100)
    p.edit('A',n,'describe',ability='negative',comfort='positive',connection='unsure',feeling='mixed')
    p.edit('A',n,'prefer',form='S')
    same=deepcopy(p)
    hold=deepcopy(p)
    p.edit('A',n,'temporary',form='Q')
    reject(p.edit,'A',n,'restore')
    hold.edit('A',n,'temporary',form='Q')
    hold.edit('A',later,'keep')
    p.edit('A',later,'restore')
    assert p.preferred==same.preferred=='S' and hold.preferred=='Q'
    assert same.temporary is None and cold['reported_preference'] is None
    assert not any('active_avatar' in x for x in p.history)
    return dict(concept=dict(linked={k:len(x['reviews']) for k,x in by.items()},
            first_day=vocabulary(base,'A',[8,6]),last_day=v,all_bins={k:[vocabulary(x,k,[8,m]) for m in (4,6)] for k,x in by.items()}),
        themes=dict(initial=0,available=sorted(options),concurrent=2,versions=6,after_abandon=0),
        growth=dict(first_day=cold,last_day=long,preference=[z['preferred'] for z in p.history],
                    alternate=[same.preferred,hold.preferred],actual_form_changed=False))


def agree():
    pair=Accord('A','B')
    pair.change('A','propose',0)
    reject(pair.change,'A','accept',1)
    pair.change('B','accept',1)
    old=pair.public()
    pair.reflect('B','caution')
    assert old==pair.public()
    pair.change('B','pause',2)
    reject(pair.change,'A','resume',3)
    reject(pair.change,'A','propose',3)
    pair.change('B','resume',3)
    pair.change('B','propose',4)
    reject(pair.change,'A','accept',3)
    pair.change('A','decline',5)
    assert pair.live==1
    pair.change('B','exit',6)
    reject(pair.change,'A','propose',7)
    assert pair.live is None and pair.public()['versions'][:2]==old['versions']
    return dict(mood_alone_changed_commitment=False,after_refusal=1,after_exit=None,events=7)


def run(folder):
    by=observations(folder)
    report=dict(lineage=lineage(by['A']))
    report.update(housing(by['A']))
    report.update(histories(by))
    report.update(accord=agree())
    assert len(report)==8
    return report


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=2,sort_keys=True))
