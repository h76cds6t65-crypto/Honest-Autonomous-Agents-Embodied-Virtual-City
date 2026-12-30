# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""A finite counterfactual extension to archived daily/4 snapshots. No actor service."""
from copy import deepcopy
from room import require,boundary,DT
from study import episode
from lab_day import conditions,advance,BOOK,result
from source_check import Context,Report,from_hand,from_sight,assess
from ledger import digest
from lab_inner import note


def prepare(x):
    eye=x['start']
    return Context(x['run'],'A',eye['object_id'],eye['revision']+1,x['window'],
                   eye['position_mm'],x['goal'])


def rumours(mm,n=3):
    # Immutable untrusted report IDs scoped to one trial. Test a relayed echo.
    posts=[Report('claim','B',mm)]
    for i in range(1,n):
        posts.append(Report(str(i),'CD'[i%2],mm,(posts[-1].key,)))
    return posts


def inspect(x,probe='clear'):
    """Reserve the next quarter hour for a diagnostic observation. Use the original
    visibility, permission, sleep and scheduling gates. No tasks assigned to other seats.
    The synthetic screen is supplied as an experimental condition.
    """
    require(probe in ('clear','revoked','screen','unavailable','decline','no_slot'),'probe')
    old=x['world']
    t=old['steps']
    require(t==x['window']+1,'wrong fork')
    access=probe!='revoked'
    screen={'screen':[0,500],'unavailable':None}.get(probe,[])
    tasks={}
    if access and probe not in ('no_slot','decline'):
        clear=screen is not None and (not screen or not
               screen[0]<=old['books'][BOOK]['position_mm']<=screen[1])
        tasks['A']=dict(op='inspect',object=BOOK,visible=clear)
    scene=dict(boundary=boundary(t),tasks=tasks,budget=0 if probe=='no_slot' else 4,
               rights=[['view','A',BOOK]] if access else [])
    s,o=episode(old,dict(scene=scene,exercise={},bench={}),x['run'])
    observed=o['people']['A']
    seen=observed['data'] if observed['reason']=='OBSERVED' else None
    n=s['inner']['A']
    if tasks:
        result(n,'A',t,s,o,dict(choice='inspect'))
    else:
        n['last_read']=None
    require(not o['object_deltas'] and s['books']==old['books'],'read changed book')
    require((seen is not None)==(probe=='clear'),'unexpected observation')
    return s,seen


def after(x,s,offer,*,permit=True,access=True,limit=9):
    # The comparison rule can only offer a task. The unmodified daily/4 fixture can
    # decline, rest, wait or act. The original conditions remain bound to its snapshot.
    require(limit==9,'use original deadline')
    require(s['inner']['A']['request'] is None and s['steps']==x['window']+2,'not ready')
    state=s
    steps=[]
    confirmation=None
    for offset in range(limit):
        f=conditions(gain=x['gain'],offer=offer if offset==0 else None,
                     permit=permit,access=access)
        prior=state
        state,out=advance(state,f,x['run'])
        log=out['lab']['A']
        step=dict(at=out['window'],proposal=log['choice'],accepted='accepted' in log,
                  declined=log.get('declined',False),blocked=log.get('blocked'),
                  performed=BOOK in out['object_deltas'])
        steps.append(step)
        if step['performed']:
            require(offer and permit and access and out['study']['A']['goal']==offer,'unexpected action')
            # A fresh post-action check on a disposable copy. Never offer a third action.
            r=out['study']['A']
            y=dict(run=x['run'],world=state,window=out['window'],start=prior['seen']['A'][-1],
                   goal=offer,measurement=r['evidence'])
            ctx=prepare(y)
            _,read=inspect(y)
            confirmation=assess(ctx,rumours(ctx.start_mm),from_hand(ctx,r['evidence']),
                                from_sight(ctx,read),view_granted=access,clock=(ctx.window+2)*DT)
            break
    return dict(confirmation=confirmation,steps=steps,receipt=state['tips'][BOOK],position_mm=state['books'][BOOK]['position_mm'],
                executed=any(a['performed'] for a in steps),accepted=steps[0]['accepted'])


def follow(x):
    ctx=prepare(x)
    guard=digest(x)
    s,seen=inspect(x)
    posts=rumours(ctx.start_mm)
    m=from_hand(ctx,x['measurement'])
    v=from_sight(ctx,seen)
    decision=assess(ctx,posts,m,v,view_granted=True,clock=(ctx.window+2)*DT)
    # Preserve proposal-time belief separately. The counterfactual itself supplies the new
    # relative request, never consent. Both evidence and diagnosis accompany the audit.
    local=deepcopy(s['inner'][ctx.viewer])
    prior=note(local,ctx.window,ctx.window,'hypothesis',dict(claims=decision['heard']['alternatives_mm']))
    revision=note(local,ctx.window+1,ctx.window,'reflection',
                  dict(position_mm=decision['position_mm'],reason=decision['reason']),prior['version'])
    # Deliberately poor control: credit a repeated report that the book never moved.
    # Retain the original feedback lock in every arm, including this control.
    naive=ctx.goal_mm if s['inner']['A']['lock'] is None else None
    branches={k:after(x,s,d) for k,d in [('echo',naive),('hold',None),('checked',decision['offer_mm'])]}
    if decision['offer_mm'] is not None:
        for k,permit,access in [('withdraw_use',False,True),('withdraw_sight',True,False)]:
            item=after(x,s,decision['offer_mm'],permit=permit,access=access)
            require(not item['executed'],'withdrawal')
            branches[k]=item
    require(guard==digest(x),'history mutated')
    # Score after the forks. The assessor never gets this block, or the state or target key.
    target=ctx.start_mm+ctx.goal_mm
    old=x['world']['books'][BOOK]
    truth=dict(target_mm=target,book_after_first_mm=old['position_mm'],revision=old['revision'])
    for outcome in branches.values():
        outcome['error_mm']=abs(target-outcome['position_mm'])
    return dict(window=ctx.window,prior_receipt=x['event'],claim_mm=ctx.start_mm,
                travel_mm=m.sample.values[0] if m else None,view_mm=v.sample.values[0],
                private_versions=[prior,revision],decision=decision,control=branches,scoring_only=truth)
