# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Finite anonymous counterfactuals. No resident, action executor or outside service."""
from copy import deepcopy
from ledger import digest
from room import DT,require,C_J_K
from lab_day import BOOK,advance,conditions
from lab_inner import note,interest,DAY
from shelf import genesis,propose
from source_check import from_hand,from_sight,assess
from source_branch import prepare,rumours
from corroborate import visit,combine

RUN='lab/link-01'
CATALOG=[['red1','A',245],['red2','B',340]]
CASES=('connected','no_recall','no_history','new_surface','unsafe_transfer','refuse',
       'observer_leaves','no_balance','no_contact','no_power','no_body_cue','different_book',
       'signal_loss','no_view','no_authority','no_new_goal','touch_conflict','touch_loss300','touch_future','touch_repeat',
       'revoked_epoch','late_withdraw')


def cold_start(seed=RUN):
    return dict(seed=seed,checked=False,scene=genesis(CATALOG),past=None,episode=None,pending=None,ledger=[],
                goal=None,latest=None,available_mJ=120,heat_mJ=0,heard=[],history=[],waking=False)


def scoped(history,book,surface,form):
    # Failure to match does not erase the samples kept with the earlier source.
    return [r['sample'] for r in history if (r['book'],r['surface'],r['form'])==(book,surface,form)]


def see(scene,t,mode,seed):
    # New diagnostic sample, with an extra observation slot in this fixture.
    # Record the sample from the normal shelf and room permission paths.
    task=dict(op='inspect',object=BOOK,visible=True)
    a=propose(deepcopy(scene),'A',task,t,{('view','A',BOOK)},seed)
    require(a['reason']=='OBSERVED','no sight')
    obj=scene['books'][BOOK]
    w=visit(seed,t,BOOK,scene['bodies']['B']['rest_status'],
            lambda:dict(mm=obj['position_mm'],revision=obj['revision'],unit='mm'),mode)
    return a['data'],w


def cycle(x,row,case,pay,touch,adapt=None):
    require(case in CASES,'branch')
    s=x['scene']
    t=s['steps']
    if adapt and t>=96:
        row=adapt(t,s['bodies']['A']['rest_status'],None)
    require(t==row['t'] and s['bodies']['A']['rest_status']==row['prior']
            and s['room']['energy_mJ']==row['boundary']['heat_mJ']['before'],'clock or room divergence')
    prev=x['past']
    # Synthetic research thresholds. An absent sample prevents the new action.
    high=(prev is not None and prev['sleep_pressure']>=.5 and prev['melatonin_drive']>=1.)
    occupied=high and case!='no_body_cue'
    available=prev is not None and prev['muscle_activation']>=.1 and prev['ATP_J']>0
    older=x['episode'] if case!='no_recall' else None
    consent_track=s.get('inner',{}).get('A',{}).get('tracks',{}).get('other',{})
    cue_book='red2' if case=='different_book' else BOOK
    original=t==34
    offer=30 if original else None
    mode='leave' if case=='observer_leaves' else 'share'
    status=None
    second=t>=DAY and x['waking']
    access=case!='no_view' or not second
    sensor=None
    if second and not x['checked'] and not occupied and s['bodies']['A']['rest_status']=='awake':
        x['checked']=True
        if not older:
            status='no retrieval'
        elif cue_book!=older['book']:
            status='other object'
        elif not access or case=='refuse':
            status='no read'
        elif consent_track.get('version')!=older['question'] or consent_track.get('state') in ('dormant','dropped'):
            status='no opportunity'
        elif not pay(x['seed'],t,older['revision'],case):
            status='no credit'
        else:
            observed,w=see(s,t,'share',x['seed'])
            if w:
                x['heard'].append(dict(event=w['event'],seat='B',reading=w['reading']))
            # Only a scoped, new event can revive this previously unfinished goal.
            if (w and w['reading']['revision']==observed['revision']==older['revision']
                and w['reading']['mm']==observed['position_mm'] and older['book']==observed['object_id']
                and w['at']==t and older['when']<t and older['owner']=='A' and older['origin']=='observed'):
                residual=older['target']-observed['position_mm']
                sensor=dict(event=w['event'],revision=observed['revision'],mm=observed['position_mm'])
                if 4<abs(residual)<=45:
                    x['pending']=dict(at=t+1,delta=residual,revision=observed['revision'],receipt=w['event'])
                    status='reconsider'
    pending=x['pending']
    if second and case=='late_withdraw' and pending:
        access=False
    if pending and t==pending['at']:
        if access and not occupied and pending['revision']==s['books'][BOOK]['revision']:
            offer=pending['delta']
        x['pending']=None
    surface='new' if second and case in ('new_surface','unsafe_transfer') else 'original'
    gain=950 if surface=='new' else 550
    if pending and t==pending['at']:
        wanted='original' if case=='unsafe_transfer' else surface
        permitted=scoped(x['history'],BOOK,wanted,'M') if case!='no_history' else []
        # A separate active buffer is seeded from permitted traces. The archive stays intact.
        s['notebooks']['A']['samples']=deepcopy(permitted)
        s['notebooks']['A']['valid']=len(permitted)>=2
    # Distinct, prerecorded interlock input. Never reinterpret the micro-newtons
    # as the work source of the external slide bench.
    name=case[6:] if second and case.startswith('touch_') else 'normal'
    pad=touch[name]
    contact=available and pad['ready'] and not (second and case=='no_contact')
    # Independent 1 N sliding bench, 80 mm maximum input travel. Use a conservative
    # preflight so a bound cannot be exceeded even by an unanticipated travel.
    capacity=80 if case=='no_power' else 120
    if t==0:x['available_mJ']=capacity
    power=x['available_mJ']>=80
    consent=not (second and case=='no_authority')
    allowed=contact and power and consent
    f=conditions(gain=gain,offer=offer,access=access,permit=allowed,loaded=['A'] if occupied else [],
                 feedback='unavailable' if case=='signal_loss' and not second else 'OK')
    state,o=advance(s,f,x['seed'])
    if adapt and t>=96:
        row=adapt(t,row['prior'],state['bodies']['A']['rest_status'])
    require(row['boundary']==o['environment'] and row['after']==state['bodies']['A']['rest_status'],
            'driver incompatible with precomputed ODE interval')
    state['room']['energy_mJ']+=row['room_mJ']
    require(state['room']==row['room'],'non-conserving projection')
    x['scene']=state
    n=state['inner']['A']
    la=o['lab']['A']
    if la.get('body_op') in ('wake_alarm','wake_rest'):
        x['waking']=True
    if 'sleep' in la and 'world_fact' in la['sleep']:
        require(la['sleep']['world_fact'] is False,'dream leak')
    a=o['study'].get('A',{})
    moved=BOOK in o['object_deltas']
    obj=state['books'][BOOK]
    if moved:
        require(allowed and a['kind']=='practice_result','unauthorized movement')
        displacement=obj['position_mm']-s['books'][BOOK]['position_mm']
        cost=abs(displacement) # mJ for this externally powered 1 N test bench
        require(cost<=80 and x['available_mJ']>=cost,'work budget')
        x['heat_mJ']+=cost
        x['available_mJ']-=cost
        if a['evidence']:
            x['history'].append(dict(surface=surface,book=BOOK,form='M',sample=a['evidence']))
        if x['goal'] is None:
            x['goal']=s['seen']['A'][-1]['position_mm']+a['goal']
            x['latest']=dict(window=t,run=x['seed'],start=s['seen']['A'][-1],goal=a['goal'],measurement=a['evidence'])
        elif a['evidence']:
            x['final_check']=dict(window=t,run=x['seed'],start=s['seen']['A'][-1],goal=a['goal'],measurement=a['evidence'])
    verify=x.get('final_check')
    if verify and t==verify['window']+1:
        x['final_check']=None
        c=prepare(verify)
        if (not moved and access and row['prior']==row['after']=='awake' and contact and
                pay(x['seed'],t,c.version,case)):
            observed,w=see(state,t,'share',x['seed'])
            d=assess(c,rumours(c.start_mm),from_hand(c,verify['measurement']),
                     from_sight(c,observed),view_granted=True,clock=(t+1)*DT)
            result,_=combine(c,d,w,t,valid=True)
            if result=='consistent':
                x['heard'].append(dict(event=w['event'],seat='B',reading=w['reading']))
                sensor=dict(event=w['event'],revision=observed['revision'],mm=observed['position_mm'])
                status='within' if abs(x['episode']['target']-sensor['mm'])<=4 else 'outside'
                note(n,t,c.window,'observed',dict(object=BOOK,outcome=status,mm=sensor['mm']))
                x['episode']['outcome']=status
            else:
                status='unchecked'
    prevmove=x['latest']
    if prevmove and t==prevmove['window']+1:
        c=prepare(prevmove)
        x['latest']=None
        if not prevmove['measurement']:
            status='missing feedback'
        elif not access or row['prior']!='awake' or row['after']!='awake' or moved:
            status='no slot'
        elif not pay(x['seed'],t,c.version,case):
            status='no credit'
        else:
            observed,w=see(state,t,mode,x['seed'])
            d=assess(c,rumours(c.start_mm),from_hand(c,prevmove['measurement']),
                     from_sight(c,observed),view_granted=True,clock=(t+1)*DT)
            status,delta=combine(c,d,w,t,valid=True)
            if w:
                x['heard'].append(dict(event=w['event'],seat='B',reading=w['reading']))
                sensor=dict(event=w['event'],revision=observed['revision'],mm=observed['position_mm'])
            if delta is not None:
                record=note(n,t,c.window,'observed',dict(object=BOOK,mm=observed['position_mm'],delta=delta))
                question=interest(n,'other',t,'discrepancy') if case!='no_new_goal' else None
                x['episode']=dict(owner='A',origin='observed',when=t,book=BOOK,revision=c.version,
                     target=c.start_mm+c.goal_mm,trace=record['version'],question=question['version'] if question else None,shared_event=w['event'])
    require(x['heat_mJ']+x['available_mJ']==capacity,'bench ledger')
    fields=row['fields']
    x['past']={k:fields[k] for k in ('sleep_pressure','melatonin_drive','muscle_activation','ATP_J')}
    rec=dict(t=t,phase=row['after'],choice=la['choice'],sleep=la.get('sleep'),pressure_hold=occupied,
             accepted='accepted' in la,offer=offer,diagnosis=status,moved=moved,read=sensor,
             pad=pad['digest'],interlock=allowed,blocked=la.get('blocked'),
             revision=obj['revision'],mm=obj['position_mm'],drive=a.get('drive'),work_total_mJ=x['heat_mJ'],
             active_samples=len(state['notebooks']['A']['samples']),body_receipt=digest(row),
             room_mC=state['room']['energy_mJ']//C_J_K,book_receipt=state['tips'][BOOK])
    x['ledger'].append(rec)
    return rec
