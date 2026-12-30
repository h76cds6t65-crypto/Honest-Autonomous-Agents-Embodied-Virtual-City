# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Small, bounded lab estimators. No personal histories or actuator endpoints."""
from fractions import Fraction as F
from random import Random
from room import require, integer
from streams import Identity, Route, Observation, Intake

DAY = 96
MODEL = 'shelf-practice-1'
ROUTE = Route('right_hand','proprio','travel','slide-fixture','slide-fixture',
              'desk',('mm',),(1,),0,'simulation')


def blank():
    return dict(samples=[],valid=True,habits={},goals={},cue=None,
                claims=[],corrections=[],reports=[],last=None)


def context(previous):
    return 'lit' if previous.get('prior_light',0)>=100 else 'dim'


def predict(samples, now, distance):
    """Travel command in mm. The plant, test labels and self-rating are unavailable."""
    require(integer(distance,-45,45) and distance,'distance')
    if not samples:
        return distance
    x2=sum(t['drive']**2 for t in samples)
    xy=sum(t['drive']*t['sensed'] for t in samples)
    age=max(0,now-samples[-1]['window']-DAY)
    weight=F(DAY,DAY+age)
    gain=1+weight*(F(xy,x2)-1)
    return max(-80,min(80,round(distance/gain)))


def slide(drive, coupling):
    """Simulation-only effective travel, per thousand. No friction/force claim."""
    require(integer(coupling,500,1000),'unknown surface')
    return round(F(drive*coupling,1000))


def sense(run,p,now,travel,status):
    who=Identity(run,p,'M','anonymous-study',MODEL)
    t=(now+1)*900
    sample=Observation(who,ROUTE,1,t,t,(travel,),status=status,
                       arrival_kind='simulated',error_abs=(0.5,))
    port=Intake(who,1,[ROUTE])
    port.pending=t
    observations,issues,fresh=port.accept(t,[sample])
    if issues or not fresh:
        return None
    return dict(source=list(sample.event),sensed=observations[ROUTE.key].values[0],
                window=now,unit='mm',quantization_mm=0.5)


def strength(notes, oid, light, now):
    item=notes['habits'].get(oid,{}).get(light)
    if not item:
        return 0
    # Lazy elapsed simulation time. Wall outages add no unobserved use or disuse.
    return max(0,item['level']-(now-item['at'])//DAY)


def compatible(samples,record):
    """Can one positive gain explain every observation within ±0.5 mm rounding?"""
    intervals=[]
    for row in list(samples)+[record]:
        u,y=row['drive'],row['sensed']
        if not u:
            return False
        intervals.append(sorted((F(2*y-1,2*u),F(2*y+1,2*u))))
    return max(lo for lo,hi in intervals)<=min(hi for lo,hi in intervals)


def update(notes,oid,light,now,record,source,assent):
    """Only accepted, self-originated practice contributes. Tests never train."""
    if record is None or source!='SELF' or assent not in ('free','instructed'):
        return 'unusable'
    surprise=abs(record['sensed']-record['goal'])>4
    if notes['samples'] and (surprise or not compatible(notes['samples'],record)):
        # Missing the requested distance alone does not identify a surface change.
        reason='needs_recheck' if compatible(notes['samples'],record) else 'invalidated'
        notes['valid']=False
        notes['samples']=[]
        return reason
    notes['samples']=(notes['samples']+[record])[-3:]
    notes['valid']=len(notes['samples'])>=2
    if assent=='free':
        new=min(6,1+strength(notes,oid,light,now))
        notes['habits'].setdefault(oid,{})[light]=dict(level=new,at=now)
    return 'learned' if notes['valid'] else 'calibrating'


def recall(rows, oid, visible, now, load, seed):
    """One accessible trace per object competes. Missing recall cannot erase the archive."""
    require(integer(load,0,3) and integer(seed,0,100000),'cue condition')
    latest={r['object_id']:r for r in rows if r['object_id'] in visible and
            r['object_id'][:3]==oid[:3] and r['at']<now}
    rng=Random(f'{seed}/{now}/{oid}')
    scores=[]
    for k,r in sorted(latest.items()):
        age=now-r['at']
        activation=(66 if k==oid else 48)-min(90,age//5)-load*14
        activation-=4*(len(latest)-1)
        scores.append((activation+rng.randint(-25,25),k))
    if not scores or max(scores)[0]<20:
        return dict(kind='none')
    score,source=max(scores)
    r=latest[source]
    # Never consult current position/holder or the hidden surface in this function.
    return dict(kind='partial' if score<39 else 'hypothesis',source=source,
                source_at=r['at'],source_revision=r['revision'],
                guess_mm=None if score<39 else r['position_mm'])


def candidates(notes,oid,light,now):
    choices=[]
    for k,t in sorted(notes['goals'].items()):
        if t['object']==oid and t['state']!='abandoned' and t['resume']<=now:
            choices.append(k)
    if strength(notes,oid,light,now)>=3 and notes['valid']:
        choices.append('habit')
    return choices


def compete(notes,seen,oid,visible,light,now,load,seed):
    require(oid in visible,'no cue access')
    claim=recall(seen,oid,visible,now,load,seed)
    choices=candidates(notes,oid,light,now)
    if load==3:
        choices=[]
    record=dict(at=now,object=oid,context=light,claim=claim,candidates=choices)
    notes['cue']=record
    notes['claims'].append(record)
    return record


def correct(notes,observed):
    r=notes['cue']
    require(r is not None and observed['object_id']==r['object'] and observed['at']>r['at'],
            'new observation required')
    require(not any(v['claim_at']==r['at'] for v in notes['corrections']),'already checked')
    h=r['claim']
    if h['kind']!='hypothesis':
        result='new_reading'
    elif h['source']!=r['object']:
        result='wrong_object'
    elif h['source_revision']!=observed['revision']:
        result='old_revision'
    else:
        result='confirmed'
    correction=dict(claim_at=r['at'],observed_at=observed['at'],result=result,
                    observed_mm=observed['position_mm'],revision=observed['revision'])
    notes['corrections'].append(correction)
    return correction
