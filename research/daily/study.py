# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""P-02 offline counterfactuals. A script supplies all decisions and experimental permissions."""
from copy import deepcopy
from ledger import digest, Conflict
from shelf import Shelf, window, label, rights
from room import PEERS, require, integer
from retention import (MODEL, blank, context, predict, slide, sense, update, strength,
                       compete, correct, candidates)


def movement(b,p,now,distance,travel,gates):
    return dict(op='motion',evidence=dict(subject=p,sample=now,channels=['motor'],
                expected_mm=distance,measured_mm=travel,motor_intent='reach',permit=None),
                change=dict(id=b['object_id'],revision=b['revision'],op='move',
                from_mm=b['position_mm'],to_mm=b['position_mm']+travel,
                wear_delta=1,invitation=None,gates=gates))


def request(s,n,p,t,visible):
    """Read only this participant's archive. Return either an offer, a choice or a test plan."""
    now=s['steps']
    light=context(s)
    op=t.get('op')
    require(s['bodies'][p]['rest_status']=='awake','sleep gate')
    if op=='rating':
        require(integer(t.get('value'),0,100),'rating')
        n['reports'].append(dict(at=now,rating=t['value']))
        return dict(kind=op)
    oid=t.get('object')
    require(label(oid) and oid in visible,'view denied')
    if op=='file':
        name=t.get('name')
        require(label(name) and name!='habit' and name not in n['goals'] and
                t.get('purpose') in ('read','place'),'intent')
        n['goals'][name]=dict(object=oid,purpose=t['purpose'],state='filed',resume=now)
        return dict(kind='filed',name=name)
    if op=='cue':
        return dict(kind=op,proposal=compete(n,s['seen'][p],oid,visible,light,now,
                                             t.get('load'),t.get('seed')))
    if op=='practice':
        require(t.get('assent') in ('free','instructed'),'no assent')
    elif op=='choose':
        cue=n['cue']
        require(cue is not None and cue['at']+1==now and cue['object']==oid and
                cue['context']==light,'expired cue')
        require(cue['claim'].get('source',oid) in visible,'source revoked')
        choice=t.get('choice')
        if choice=='refuse':
            return dict(kind='refused',cue_at=cue['at'])
        name=t.get('name')
        require(name in cue['candidates'] and name in candidates(n,oid,light,now),'unavailable')
        if name!='habit':
            goal=n['goals'][name]
            if choice in ('defer','abandon'):
                goal.update(state='deferred' if choice=='defer' else 'abandoned',resume=now+2)
                return dict(kind=goal['state'],name=name)
            require(choice=='adopt','choice')
            if goal['purpose']=='read':
                return dict(kind='reinspect',name=name)
        require(choice=='adopt','no adoption')
        require(n['valid'],'calibration required')
        # A choice is distinct from a motor permission or valid observation.
    else:
        raise Conflict('unknown exercise')
    recent=next((r for r in reversed(s['seen'][p]) if r['object_id']==oid),None)
    require(recent is not None and 0<now-recent['at']<=3,'fresh sight required')
    distance=t.get('distance')
    drive=predict(n['samples'],now,distance)
    return dict(kind='planned',object=oid,drive=drive,goal=distance,
                assent=t.get('assent') if op=='practice' else 'free',
                context=light,sighting=recent['at'],revision=recent['revision'],
                choice=t.get('name') if op=='choose' else None)


def episode(previous,frame,run):
    notes=previous.get('notebooks') or {p:blank() for p in PEERS}
    core={k:v for k,v in previous.items() if k!='notebooks'}
    if 'gap_s' in frame:
        s,out=window(core,frame,run)
        # A time gap cannot supply practice, memory or a new choice.
        s['notebooks']=deepcopy(notes)
        for n in s['notebooks'].values():
            n['cue']=None
        return s,out
    require(set(frame)=={'scene','exercise','bench'},'study envelope')
    scene=deepcopy(frame['scene'])
    acl=rights(core,scene['rights'])
    trials=frame['exercise']
    require(type(trials) is dict and set(trials)<=set(PEERS) and
            not set(trials).intersection(scene['tasks']), 'ownership')
    notes=deepcopy(notes)
    now=previous['steps']
    reports={}
    # Eligibility is determined from the same rotation as the daily allocator.
    require(integer(scene['budget'],0,len(PEERS)),'unknown budget')
    eligible={PEERS[(previous['slots']+i)%len(PEERS)] for i in range(scene['budget'])}
    # A removed sight permission invalidates outstanding choices, never the archive.
    for p,n in notes.items():
        if n['cue'] is not None:
            q=n['cue']
            if any(('view',p,oid) not in acl for oid in (q['object'],q['claim'].get('source',q['object']))):
                n['cue']=None
    for p,t in sorted(trials.items()):
        if p not in eligible:
            reports[p]=dict(kind='blocked',reason='COMPUTE_STARVED')
            continue
        if type(t) is not dict:
            raise Conflict('proposal')
        visible={g[2] for g in acl if g[:2]==('view',p)}
        tentative=deepcopy(notes[p])
        try:
            decision=request(previous,tentative,p,t,visible)
            if decision['kind']=='planned':
                oid=decision['object']
                b=previous['books'][oid]
                require(b['holder']==p and b['revision']==decision['revision'],'stale sight')
                rig=frame['bench']
                require(rig.get('enabled') is True and rig.get('status')=='OK','bench unavailable')
                travel=slide(decision['drive'],rig.get('coupling'))
                scene['tasks'][p]=movement(b,p,now,decision['goal'],travel,rig.get('gates'))
            elif decision['kind']=='reinspect':
                scene['tasks'][p]=dict(op='inspect',object=t['object'],visible=True)
        except Conflict as err:
            reports[p]=dict(kind='blocked',reason=str(err))
            continue
        notes[p]=tentative
        reports[p]=decision

    s,out=window(core,scene,run)
    s['prior_light']=out['environment']['daylight_W_m2']
    for p,r in reports.items():
        n=notes[p]
        if r['kind']=='reinspect':
            require(out['people'][p]['reason']=='OBSERVED','missing new sight')
            r['correction']=correct(n,out['people'][p]['data'])
        elif r['kind']=='planned':
            d=out['object_deltas'].get(r['object'])
            if not d or d['actor']!=p or out['people'][p]['reason']!='MOTION':
                r.update(kind='blocked',reason=out['object_issues'].get(p,'no receipt'))
                continue
            motor=out['people'][p]['data']
            measure=sense(run,p,now,motor['measured_feedback_mm'],frame['bench'].get('feedback'))
            if measure is not None:
                measure.update(goal=r['goal'],drive=r['drive'],tip=d['tip'])
            change=update(n,r['object'],r['context'],now,measure,motor['control_origin'],r['assent'])
            r.update(kind='practice_result',evidence=measure,learning=change,
                     revision_after=d['book']['revision'],
                     habit=strength(n,r['object'],r['context'],now))
    s['notebooks']=notes
    out['study']=reports
    return s,out


class Study(Shelf):
    def __init__(self,path,branch,catalog):
        require(type(branch) is str and branch.startswith('lab/') and len(branch)>4,'lab branch')
        super().__init__(path,'lab/'+digest([MODEL,branch]),catalog)

    def prepare(self,frame):
        i=len(self.rows)
        state,out=episode(self.state if i else self.seed,frame,self.run)
        event=dict(run=self.run,step=i,parent=self.tail,input=frame,output=out,
                   state_digest=digest(state),command=dict(at=dict(step=i),
                   action='NO_ACTION',apply_step=i+1))
        return state,event
