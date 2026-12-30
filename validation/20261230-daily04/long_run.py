# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Comparative fixture. Conditions never name a chosen activity or supply an outcome."""
from pathlib import Path
import sys,tempfile,json,hashlib,lzma
from collections import Counter
sys.path[:0]=[str(Path(__file__).resolve().parents[2]/'research'/d)
              for d in ('daily','senses','experience')]
from lab_day import BOOK,Cycle,conditions,PEERS,DAY,advance,commons,private_view
from ledger import digest,canonical,Conflict
from retention import strength

CAT=[[BOOK,'A',245],['red2','B',340]]
BRANCH='lab/daily04'
if not __debug__:
    raise RuntimeError('assertions required')


def scenario(t):
    d,q=divmod(t,DAY)
    k=d%30
    distance=None
    if k not in range(9,18) and q in (32,49,62):
        distance=20 if (3*d+q//10)%2 else -20
    invite=list('BCD') if k in (3,4,5) and 34<=q<=46 else []
    pulse={}
    if q==(26+d%11):
        pulse['A']=('ambiguous','welcome','impact')[d%3]
    if q==82 and d%4==0:
        pulse['C']='impact'
    return conditions(budget=(0 if q==9 else 2 if q in (10,11,68,69) else 4),
        offer=distance,workshop=invite,exit=['D'] if t==5*DAY+37 else [],
        loaded=['A'] if q==32 and k%6==1 else [],
        report={'C':'S'} if t==39 else {},pulse=pulse,
        feedback='unavailable' if k in (6,7) else 'OK',calibration=(1 if t%2 else -1) if k==8 else None,
        gain=(850,550,950)[d//30],permit=k!=24,access=k!=20,
        screen=[0,500] if k==22 else [])


def snapshot(s):
    n=s['inner']['A']
    return dict(windows=s['steps'],slots=s['slots'],served=s['served'],work=n['work'].copy(),
        wear=s['books'][BOOK]['wear'],position_mm=s['books'][BOOK]['position_mm'],
        strength={l:strength(s['notebooks']['A'],BOOK,l,s['steps']) for l in ('lit','dim')},
        battery_J=s['room']['battery_J'],soil_mg=s['room']['soil_mg'],ink=s['panel']['remaining'],
        per_seat={p:dict(notes=m['notes'],nights=m['nights'],dreams=m['episodes'],
            recalled=m['remembered'],self_revisions=m['self_view']['version'],
            tracks={k:u['state'] for k,u in m['tracks'].items()}) for p,m in s['inner'].items()})


def check(db):
    totals=Counter()
    choices=Counter()
    authors=Counter()
    tracks=Counter()
    night={p:0 for p in PEERS}
    counts=Counter()
    last={p:0 for p in PEERS}
    src=set()
    spans=set()
    seen=set()
    head='ROOT'
    locked=False
    for r,h in db.rows:
        assert r['parent']==head and r['command']['action']=='NO_ACTION'
        head=h
        out=r['output']
        if 'gap_s' in r['input']:
            assert out['reason']=='OFFLINE_GAP' and 'lab' not in out
            totals['wall_gaps']+=1
            continue
        t=out['window']
        env=out['environment']
        heat=env['heat_mJ']
        assert heat['after']==heat['before']+heat['wall']+heat['sun']+heat['lamp']-heat['latent']
        plant=env['plant_state']
        assert plant['soil_mg']+plant['vapour_mg']==80000 and min(plant.values())>=0
        assert set(out['lab'])==set(out['scheduler']['resident_slot'])
        totals['starved']+=4-len(out['lab'])
        for p,v in out['lab'].items():
            a=v['choice']
            if a:
                assert a in v['options']
                choices[a]+=1
                if v['commitment']:
                    totals['while_committed_'+a]+=1
            if 'observation' in v:
                seen.add((p,t))
            if 'response' in v:
                src.add((p,t))
            if 'interpretation' in v:
                ref=v['interpretation']['source']
                assert ref<t and (p,ref) in src
                totals['labels']+=1
            if out['people'][p]['reason']=='OBSERVED':
                assert r['input']['access'] and r['input']['screen']==[]
                seen.add((p,t))
            if out['people'][p]['reason']=='REJECTED' and a=='inspect':
                totals['occluded']+=1
            for u in v['tracks']:
                tracks[u['track']+'/'+u['state']]+=1
            for u in v['entries']:
                assert u['version']==last[p]+1 and u['owner']==p
                if u['revises'] is not None:
                    assert u['revises']==last[p]
                last[p]+=1
                totals['note_'+u['kind']]+=1
            if 'blocked' in v:
                totals['blocked_'+v['blocked']]+=1
            for k in ('echo_recovered','unnoticed','rechecked','missed_signal','expired'):
                if k in v:
                    totals[k]+=1
            if v.get('echo_recovered'):
                assert locked
                locked=False
            if v.get('body_op')=='dream_sample':
                d=v['sleep']
                assert not d['world_fact'] and all((p,z['at']) in seen and z['at']<t for z in d['sources'])
                spans.add(d['end']-d['at'])
                night[p]+=1
                totals['dreams']+=1
            if 'awake' in v.get('sleep',{}):
                counts[str(night[p])]+=1
                totals['recalls']+=int(v['sleep']['recalled'])
                totals['alarm']+=int(v['body_op']=='wake_alarm')
                night[p]=0
        for k,z in out['workshop'].items():
            totals[z['kind']]+=1
            if z['kind']=='contribution':
                authors[k]+=1
                assert k==z['cell']['author'] and z['cell']['vote']<t
        if out['object_deltas']:
            assert not locked and r['input']['permit'] and r['input']['access']
            v=out['study']['A']
            totals['moves']+=1
            totals[v['learning']]+=1
            if v['evidence'] is None:
                locked=True
                assert not out['lab']['A']['within_band']
            else:
                seen.add(('A',t))
    s=db.state
    assert all(last[p]==s['inner'][p]['notes'] for p in PEERS)
    assert totals['wall_gaps']==2 and s['steps']==90*DAY and s['slots']==4*90*DAY-totals['starved']
    assert s['books'][BOOK]['wear']==totals['moves']
    assert min(totals['echo_recovered'],totals['unusable'],totals['occluded'],totals['conflict'],
               totals['note_dream'],totals['while_committed_idle'],totals['note_reflection'])>0
    assert len(authors)>1 and len(spans)>1 and counts['0'] and any(int(k)>1 for k in counts)
    assert all(tracks[k+'/sustained'] for k in ('self','other','shared'))
    return dict(choices=choices,events=totals,by_track=tracks,dreams_per_finished_sleep=counts,
                planned_spans=sorted(spans),authors=authors)


def run(root,export=None):
    path=Path(root)/'experiment.sqlite'
    assert not path.exists()
    db=Cycle(path,BRANCH,CAT)
    blocks=[]
    for t in range(90*DAY):
        if t and t%(30*DAY)==0:
            db.submit(db.run,len(db.rows),{'gap_s':28800})
        db.submit(db.run,len(db.rows),scenario(t))
        if (t+1)%(30*DAY)==0:
            blocks.append(snapshot(db.state))
    anchor=db.checkpoint()
    stats=check(db)
    raw=b''.join(canonical([row,h]).encode()+b'\n' for row,h in db.rows)
    db.close()
    del db
    with Cycle.restore(path,BRANCH,CAT,anchor) as restored:
        assert check(restored)==stats and snapshot(restored.state)==blocks[-1]
        assert raw==b''.join(canonical([row,h]).encode()+b'\n' for row,h in restored.rows)
    if export:
        target=Path(export)
        target.mkdir(exist_ok=False)
        blob=lzma.compress(raw,preset=5)
        for i in range(0,len(blob),520000):
            (target/('series.xz.%03d'%(1+i//520000))).write_bytes(blob[i:i+520000])
        (target/'anchor.json').write_text(json.dumps(anchor,sort_keys=True,indent=2)+'\n')
    return dict(cumulative=blocks,summary=stats,anchor=anchor,days=90,events=len(raw.splitlines()),
                raw_bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),offline=True,
                full_requirements='NOT_RUN',engineering='PASS_WITH_SCOPE',evidence='VERIFIED_OFFLINE')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as path:
        print(json.dumps(run(path,sys.argv[1] if len(sys.argv)>1 else None),indent=2,sort_keys=True))
