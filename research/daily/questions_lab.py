# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Finite private hypotheses from locally observed changes. No task list, agenda or life history."""
from math import isfinite
from itertools import combinations
from ledger import digest
from room import integer,require

# Illustrative reader uncertainty for these anonymous offline probes only.
FIELDS={'heart_rate_bpm':('心率','bpm',.1),'proprioception_rad':('關節位置感','rad',.001),
        'sleep_pressure':('睡眠壓力','normalized',.001)}


def sample(owner,run,form,t,measures):
    return dict(viewer=owner,run=run,form=form,t=t,origin='own-sensor',
                fields={k:measures[k] for k in FIELDS if k in measures})


def changes(a,b):
    directions={}
    for field,(_,_,err) in FIELDS.items():
        x,y=a['fields'].get(field),b['fields'].get(field)
        if not all(type(u) in (float,int) and isfinite(u) for u in (x,y)):continue
        if abs(y-x)>2*err:directions[field]=1 if y>x else -1
    return directions


def candidates(a,b,viewer,run,form,now,*,open_to_it):
    if open_to_it is not True or not all(
        s['viewer']==viewer and s['run']==run and s['form']==form and s['origin']=='own-sensor'
        and integer(s['t'],0,now-1) for s in (a,b)):return []
    if b['t']!=a['t']+1:return []
    trend=changes(a,b)
    def phrase(k):return FIELDS[k][0]+('上升' if trend[k]>0 else '下降')
    ideas=[]
    for left,right in combinations(sorted(trend),2):
        source=[digest(a),digest(b)]
        identity=digest([run,viewer,form,left,right,source])
        ideas.append(dict(id=identity,scope=[viewer,run,form],sources=source,created=now,
            fields=[left,right],relation=trend[left]*trend[right],status='possible',
            question=f'再觀察時，{phrase(left)}會和{phrase(right)}一起出現嗎？',
            evidence=[],history=[]))
    return ideas


def choose(q,who,now,action,*,occupied=False):
    require(who==q['scope'][0] and now>=q['created'] and
            (not q['history'] or q['history'][-1]['at']<now),'owner or time')
    require(action in ('investigate','shelve','abandon') and q['status']!='abandon','closed')
    use='shelve' if action=='investigate' and occupied else action
    q['status']=use
    q['history'].append(dict(at=now,choice=use,conflict=occupied))
    return use


def observe(q,a,b,now):
    if q['status']!='investigate' or a['t']<q['history'][-1]['at'] or now<=b['t']:return False
    if any([v['viewer'],v['run'],v['form']]!=q['scope'] or v['origin']!='own-sensor'
           for v in (a,b)) or b['t']!=a['t']+1:return False
    if q['evidence'] and a['t']<=q['evidence'][-1]['last']:return False
    trend=changes(a,b)
    x,y=q['fields']
    reading='uncertain'
    if x in trend and y in trend:
        reading='compatible' if trend[x]*trend[y]==q['relation'] else 'counterexample'
    q['evidence'].append(dict(source=[digest(a),digest(b)],reading=reading,last=b['t'],at=now))
    return True

