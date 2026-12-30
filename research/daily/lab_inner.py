# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Bounded, synthetic alternatives for an offline comparison. No lived identities."""
from ledger import digest
from room import integer,require

DAY=96
TRACKS=('self','other','shared')
PEER_BIAS=dict(A=0,B=1,C=0,D=1)  # synthetic cohort assignment


def draw(seed,p,t,key,n):
    # Named draws keep unrelated branches aligned in paired controls.
    return int(digest([seed,p,t,key])[:12],16)%n


def initial(p):
    return dict(tracks={},pressure=0,fast=0,slow=0,pending=None,interpretation=None,
                thoughts={},dream=None,fragment=None,wake_hint=None,rest_start=None,
                disposition=PEER_BIAS[p],miss=None,check=None,last_read=None,lock=None,
                insight=None,samples_ok=0,repair_at=None,diagnosis=None,request=None,
                recent=[],notes=0,note=None,nights=0,episodes=0,remembered=0,
                self_view=dict(subject=p,scope='own',active_avatar='M',preferred=None,
                    version=0,history=None,possibilities=[],capability='unknown',
                    limitation=None,awareness=None,confidence='uncertain',tentative=True),
                work=dict(accepted=0,closed=0,attempts=0,declined=0,missed_deadline=0),
                last_choice=None)


def revise(n,t,reason,**fields):
    # Preferences are private descriptions. Identity, permissions and actual form are not writable.
    require(fields and set(fields)<={'preferred','capability','limitation','confidence',
                                    'awareness','possibilities','tentative'},'fixed boundary')
    if 'preferred' in fields:
        require(fields['preferred'] in ('Q','S','M',None),'preference')
    old=n['self_view']
    item=dict(old,**fields)
    item.update(version=old['version']+1,history=dict(at=t,reason=reason,previous=old['version']))
    n['self_view']=item
    return item.copy()


def note(n,t,source,kind,interpretation,ref=None):
    require(kind in ('observed','reflection','dream','gap_in_attention','hypothesis'),'origin')
    require(integer(source,0,t),'private source')
    if ref is not None:
        require(n['note'] is not None and n['note']['version']==ref,'stale note')
    n['notes']+=1
    n['note']=dict(version=n['notes'],at=t,source=source,kind=kind,reading=interpretation,
                   revises=ref,owner=n['self_view']['subject'])
    return n['note'].copy()


def interest(n,track,t,origin):
    require(track in TRACKS,'track')
    old=n['tracks'].get(track,{})
    count=1 if old.get('state')=='dropped' else old.get('count',0)+1
    state='question' if count==1 else ('exploring' if count<4 else 'sustained')
    question={'self':'Does daylight vary with the sky?',
              'other':'Can a marked book reach the requested band?',
              'shared':'Can several observations make a pattern?'}[track]
    entry=dict(track=track,question=question,at=t,used=t,count=count,state=state,
               origin=origin,version=old.get('version',0)+1)
    n['tracks'][track]=entry
    return entry.copy()


def neglect(n,t):
    changes=[]
    for track,entry in n['tracks'].items():
        age=t-entry['used']
        status='dropped' if age>=7*DAY else 'dormant' if age>=2*DAY else None
        if status and status!=entry['state']:
            entry.update(at=t,state=status,version=entry['version']+1,origin='unused')
            changes.append(entry.copy())
    return changes


def react(n,t,pulse):
    """Two dimensionless proxy responses. Interpret only an earlier response."""
    prev=n['pending']
    n['pending']=None
    old=n['interpretation']
    fast=max(0,n['fast']-2)
    slow=max(0,n['slow']-1)
    if old and 0<t-old['at']<=3 and old['reading']=='caution':
        fast=max(0,fast-1)  # short-lived regulation, never removes a new response
    out={}
    if prev:
        require(prev['at']<t,'reaction must precede label')
        ctx=prev['context']
        options={'impact':['caution','uncertain'],'welcome':['curiosity','uncertain'],
                 'ambiguous':['caution','curiosity','uncertain']}[ctx]
        label=options[0] if len(options)==2 and prev['fast']>=4 else 'uncertain'
        n['interpretation']=dict(at=t,source=prev['at'],reading=label,alternatives=options,
                                 origin='hypothesis',seen_before=n['thoughts'].get(ctx,0))
        n['thoughts'][ctx]=n['thoughts'].get(ctx,0)+1
        out['interpretation']=n['interpretation'].copy()
    if pulse:
        require(pulse in ('impact','welcome','ambiguous'),'signal')
        # Fixed orienting floor. The deep bias is fixed for this run.
        # Repeated familiar stimuli change only the slower component.
        learned=min(2,n['thoughts'].get(pulse,0)//3)
        fast=min(20,fast+8)
        slow=min(32,slow+6+n['disposition']-learned)
        n['pending']=dict(at=t,fast=fast,context=pulse)
        out['response']=dict(at=t,fast=fast,slow=slow,unit='proxy',reflex='orient',bias=n['disposition'],habituation=learned)
    n.update(fast=fast,slow=slow)
    return out


def rhythm(n,p,t,phase,seed):
    """Return a daily/1 body operation and an optional tagged dream record."""
    if phase=='drowsy':
        n['rest_start']=t
        n['nights']+=1
        n['dream']=n['fragment']=None
        return dict(op='sleep'),None
    if phase=='asleep':
        n['pressure']=max(0,n['pressure']-2)
        d=n['dream']
        if d and t>=d['end']:
            n['dream']=None
        if (n['pressure']<=3 and not n['dream']) or n['fast']>=8:
            f=n['fragment']
            recall=bool(f and draw(seed,p,t,'accessible',4)!=0)
            wake=dict(op='wake_alarm' if n['fast']>=8 else 'wake_rest',recall=recall)
            details=dict(awake=t,since=n['rest_start'],recalled=recall,
                         interrupted=n['dream'] is not None,origin='rest')
            if recall:
                n['remembered']+=1
                n['wake_hint']=dict(at=t,from_dream=f['at'],expires=t+5)
                details.update(fragment_of=f['at'],world_fact=False)
            n['dream']=n['fragment']=None
            return wake,details
        if not n['dream'] and n['recent'] and draw(seed,p,t,'dream',24)==0:
            i=draw(seed,p,t,'trace',len(n['recent']))
            links=[n['recent'][i]]
            if len(n['recent'])>1:
                links.append(n['recent'][i-1])
            require(all(k['at']<t and k['owner']==p for k in links),'foreign dream')
            n['episodes']+=1
            d=dict(at=t,end=t+1+draw(seed,p,t,'span',4),sources=links,origin='dream',
                   world_fact=False,blend=[e['kind'] for e in links])
            n['dream']=n['fragment']=d
            return dict(op='dream_sample'),d.copy()
        return None,None
    require(phase=='awake','phase')
    n['pressure']=min(100,n['pressure']+1)
    if n['pressure']>=66 or (n['pressure']>=55 and n['slow']>=4):
        return dict(op='settle'),None
    return None,None


def propose(n,t,light,can_join,can_write,readable,loaded):
    # Motives remain distinct. Absence of a choice is permitted.
    ways={'idle':'no obligation','rest':'pause'}
    if loaded or n['fast']>=7:
        return ways
    label=n['interpretation']
    if label and 0<=t-label['at']<=3 and label['reading']=='caution':
        return dict(rest='regulate',idle='wait')
    if n['wake_hint'] and t<=n['wake_hint']['expires']:
        ways['reflect']='dream fragment'
    question=n['tracks'].get('self',{})
    if question.get('state') in ('exploring','sustained') and light>=100 and t-question['used']>=12:
        ways['explore']='resume question'
    if t%4==0:
        ways['play']='recreation'
    if n['note'] and n['note']['kind'] in ('hypothesis','gap_in_attention') and t>n['note']['at']:
        ways['reflect']='reconsider'
    if can_join:
        ways['join']='shared invitation'
    if can_write:
        ways['compose']='shared commitment'
    if n['request'] and n['request']['due']>=t:
        if n['lock'] is not None or not readable:
            ways['defer']='evidence missing'
        elif n['diagnosis'] in ('needs_recheck','invalidated'):
            ways['inspect']='check changed conditions'
        elif n['last_read'] is not None and 0<t-n['last_read']<=3:
            ways['move']='other commitment'
        else:
            ways['inspect']='observe before work'
    if light>=100 and (t%8==0 or not n['tracks'].get('self') or
            (label and label['reading']=='curiosity' and t==label['at'])):
        ways['explore']='self question'
    return ways


def selection(options,n,p,t,seed):
    """A finite counterfactual rule. No user-facing policy, optimization or global utility."""
    def coin(key,k):return draw(seed,p,t,key,k)
    if 'reflect' in options and coin('reflect',3)!=0:
        return 'reflect'
    if n['pressure']>49 and coin('pause',3):
        return 'rest'
    if 'join' in options and coin('accept',3):
        return 'join'
    if 'compose' in options and coin('workshop',3):
        return 'compose'
    if 'inspect' in options or 'move' in options:
        if coin('commitment',4) and (n['self_view']['confidence']!='shaken' or coin('reconsider',2)):
            return 'inspect' if 'inspect' in options else 'move'
    if 'defer' in options:
        return 'defer'
    if 'explore' in options and coin('investigate',3+int(n['insight'] is not None and t-n['insight']<=DAY)):
        return 'explore'
    if 'play' in options and coin('break',2):
        return 'play'
    return 'rest' if coin('nothing',4)==0 else 'idle'
