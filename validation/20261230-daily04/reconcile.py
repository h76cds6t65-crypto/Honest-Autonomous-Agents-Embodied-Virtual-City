# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Read-only reconciliation of the private replay. Return aggregates, never raw notes."""
import json,sys,lzma,hashlib
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from long_run import digest,BOOK,PEERS,DAY
from room import require


def summarize(raw,public):
    pin=public['anchor']
    require(hashlib.sha256(raw).hexdigest()==public['sha256'],'timeline hash')
    tail='ROOT'
    head='ROOT'
    counters=Counter()
    lines={p:dict(note=0,view=0,attended=set(),revisions={},heard=set()) for p in PEERS}
    windows=0
    wait=None
    lost=None
    recovered=None
    timelines=[]
    first_empty={}
    prior_attempt=None
    periods=[Counter() for _ in range(3)]
    credit=Counter()
    for i,b in enumerate(raw.splitlines()):
        r,h=json.loads(b)
        require(r['run']==pin['run'] and r['parent']==tail and i==r['step'] and
                h==digest([tail,r]),'journal sequence')
        tail=h
        out=r['output']
        if 'gap_s' in r['input']:
            continue
        t=out['window']
        require(windows==t,'simulation sequence')
        windows+=1
        period=periods[t//(DAY*30)]
        env=out['environment']
        for name,x in [('battery',env['device_state']['battery_J']),('soil',env['plant_state']['soil_mg'])]:
            if x==0:
                first_empty.setdefault(name,t)
        for p,v in out['lab'].items():
            log=lines[p]
            for u in v['revisions']:
                require(u['subject']==p and u['history']['previous']==log['view'] and
                        u['version']==log['view']+1 and u['active_avatar']=='M','self history')
                log['view']+=1
            for u in v['entries']:
                require(u['owner']==p and u['version']==log['note']+1 and u['at']==t,'note sequence')
                ref=u['revises']
                if ref is not None:
                    require(ref in log['revisions'] and log['revisions'][ref]==u['source'],'lost source')
                if u['kind']=='dream':
                    require(u['source'] in log['heard'],'invented dream')
                log['note']+=1
                log['revisions'][log['note']]=u['source']
            if v.get('body_op')=='dream_sample':
                log['attended'].add(t)
            if v.get('sleep',{}).get('recalled'):
                source=v['sleep']['fragment_of']
                require(source in log['attended'] and source<t,'foreign fragment')
                log['heard'].add(source)
        for p,v in out['workshop'].items():
            if v['kind']=='contribution':
                tile=v['cell']
                require(tile['id']==sum(credit.values())+1 and tile['author']==p and
                        tile['prior']==head and v['receipt']==digest(tile),'author chain')
                head=v['receipt']
                credit[p]+=1
                if sum(credit.values())==48:
                    first_empty['ink']=t
        a=out['lab'].get('A',{})
        if 'expired' in a:
            require(a['expired']==wait and wait['due']<t,'deadline')
            counters['expired']+=1
            wait=None
        if 'accepted' in a:
            require(wait is None,'overlapping commitment')
            wait=a['accepted']
            counters['taken']+=1
        if a.get('echo_recovered'):
            require(lost is not None and t>lost,'early repair')
            recovered=t
        if 'blocked' in a:
            require(wait and BOOK not in out['object_deltas'],'false commit')
            counters['blocked_trials']+=1
        if 'request_outcome' in a:
            require(wait==a['request_outcome'] and t<=wait['due'],'request mismatch')
            wait=None
            trial=out['study']['A']
            require(trial['sighting']<t and trial['sighting']>=t-3,'sighting time')
            if lost is not None:
                require(recovered is not None and recovered<=trial['sighting'],'unseen retry')
                timelines.append([lost,recovered,trial['sighting'],t])
                lost=recovered=None
            if trial['evidence'] is None:
                lost=t
                quality='lost'
            else:
                error=abs(trial['goal']-trial['evidence']['sensed'])
                quality='inside' if error<=4 else 'outside'
            require(a['within_band']==(quality=='inside'),'work mismatch')
            period[quality]+=1
            counters[quality]+=1
            now=a['revisions'][-1]['confidence']
            if prior_attempt=='shaken' and now=='tentative':
                counters['confidence_return']+=1
            prior_attempt=now
    require(tail==pin['tail'] and i+1==pin['records'] and windows==DAY*90,'incomplete')
    require(wait is None and lost is None and counters['taken']==sum(counters[k] for k in
            ('inside','outside','lost','expired')),'unsettled')
    require(credit==public['summary']['authors'] and counters['inside']==public['cumulative'][-1]['work']['closed'],
            'aggregate mismatch')
    return dict(work=counters,by_30_days=periods,first_depletion_zero_based_window=first_empty,
                loss_echo_sight_next_motion=timelines,attribution_tip=head,verified_records=i+1)


if __name__=='__main__':
    case=Path(__file__).resolve().parent
    blob=b''.join(p.read_bytes() for p in sorted(Path(sys.argv[1]).glob('series.xz.*')))
    print(json.dumps(summarize(lzma.decompress(blob),json.loads((case/'results.json').read_bytes())),
                     sort_keys=True,indent=2))
