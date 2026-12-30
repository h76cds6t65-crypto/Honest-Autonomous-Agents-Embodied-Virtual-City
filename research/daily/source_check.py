# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Adjudicate a bounded shelf claim; no world access, scoring key or action endpoint."""
from dataclasses import dataclass,replace
from ledger import digest
from room import integer,require,DT
from streams import Observation,Intake,Route,Identity
from retention import ROUTE,MODEL

# Post-move position and hand travel use different read paths, but share one simulator.
VISION=Route('eye','external','position','shelf-read','shelf-read','desk',
             ('mm',),(1,),0,'simulation')
TRAVEL=replace(ROUTE,max_age=DT)  # cached once, never a second fresh travel sample


@dataclass(frozen=True)
class Context:
    run:str
    viewer:str
    book:str
    version:int
    window:int
    start_mm:int
    goal_mm:int

    def __post_init__(self):
        require(type(self.run) is str and self.run and self.viewer in ('A','B','C','D')
                and type(self.book) is str and self.book and integer(self.version,1,2**63-1)
                and integer(self.window,0,10**7) and integer(self.start_mm,0,500)
                and integer(self.goal_mm,-45,45) and self.goal_mm!=0,'scope')

    def subject(self):
        return Identity(self.run,self.viewer,'M','anonymous-study',MODEL)


@dataclass(frozen=True)
class Report:
    key:str
    author:str
    value:int
    parents:tuple=()


def resolve(posts):
    """Transport IDs never mint a new origin. Relay ancestry retains all root authors.
    The trusted fixture sets author IDs. No real-world attestation is implied.
    """
    catalog={}
    for m in posts:
        require(isinstance(m,Report) and type(m.key) is str and m.key and
                m.author in ('B','C','D') and integer(m.value,0,500)
                and type(m.parents) is tuple and all(type(p) is str for p in m.parents)
                and len(set(m.parents))==len(m.parents),'invalid message')
        require(m.key not in catalog or catalog[m.key]==m,'conflicting retry')
        catalog[m.key]=m
    require(0<len(catalog)<=64,'bounds')
    origins={}
    pending=set(catalog)
    while pending:
        ready=sorted(k for k in pending if all(p in origins for p in catalog[k].parents))
        require(ready,'unknown parent or cycle')
        for k in ready:
            m=catalog[k]
            roots=set().union(*(origins[p] for p in m.parents)) if m.parents else {m.author}
            origins[k]=sorted(roots)
            pending.remove(k)
    groups={}
    for k,m in catalog.items():
        for source in origins[k]:
            groups.setdefault(source,set()).add(m.value)
    alternatives=sorted({p.value for p in catalog.values()})
    return dict(unique_messages=len(catalog),roots=sorted(groups),lineage=origins,
                conflicting_roots=sorted(k for k,s in groups.items() if len(s)>1),
                alternatives_mm=alternatives,confirmed=False)


@dataclass(frozen=True)
class Packet:
    book:str
    revision:int
    sample:Observation


def from_hand(ctx,e):
    if e is None:
        return None
    end=(ctx.window+1)*DT
    obs=Observation(ctx.subject(),TRAVEL,1,end,end,(e['sensed'],),arrival_kind='simulated',
                    error_abs=(e['quantization_mm'],))
    require(tuple(e['source'])==obs.event and e['window']==ctx.window and
            e['unit']=='mm' and e['goal']==ctx.goal_mm,'wrong hand provenance')
    return Packet(ctx.book,ctx.version,obs)


def from_sight(ctx,seen,*,shared=False):
    if seen is None:
        return None
    require(seen['origin']=='world_observation','not a new observation')
    ts=(seen['at']+1)*DT
    route=replace(VISION,shared=TRAVEL.shared) if shared else VISION
    obs=Observation(ctx.subject(),route,1,ts,ts,(seen['position_mm'],),
                    arrival_kind='simulated',error_abs=(0.5,))
    return Packet(seen['object_id'],seen['revision'],obs)


def assess(ctx,posts,hand,eye,*,view_granted,clock):
    """Require two compatible channels distinct from hearsay. Do not give the observer
    the omniscient book receipt. Retain the old interpretation even on correction.
    """
    incoming=resolve(posts)
    base=dict(scope=digest(vars(ctx)),heard=incoming,
              previous='unverified',offer_mm=None,position_mm=None,control='defer')
    def stop(reason):
        return dict(base,reason=reason)
    due=(ctx.window+2)*DT
    if view_granted is not True:
        return stop('not_authorized')
    if type(clock) is not int or clock!=due:
        return stop('old_or_early')
    if eye is None:
        return stop('no_new_sight')
    for p in (eye,hand):
        if p is None:
            return stop('no_feedback')
        if p.book!=ctx.book or type(p.revision) is not int or p.revision!=ctx.version:
            return stop('wrong_object_version')
    m,v=hand.sample,eye.sample
    if m.route.shared==v.route.shared or m.route.source==v.route.source:
        return stop('same_path')
    if (m.route,v.route)!=(TRAVEL,VISION):
        return stop('unregistered_channel')
    # Use the common time, routing, validity and unit checker. No hidden update on rejection.
    batch=Intake(ctx.subject(),1,[TRAVEL,VISION])
    batch.pending=clock
    _,issues,fresh=batch.accept(clock,[m,v])
    if issues or len(fresh)!=2:
        return stop('invalid_sample')
    if m.sample!=due-DT or v.sample!=due or any(x.arrival_kind!='simulated' or
            x.error_abs!=(0.5,) or x.flags for x in (m,v)):
        return stop('unknown_time_or_error')
    if not integer(v.values[0],0,500) or not integer(m.values[0],-500,500):
        return stop('outside_fixture')
    # Initial book coordinate is the discrete pre-move observation. Both subsequent
    # channels are integer mm. Even a 1 mm discrepancy is deferred, not rounded away.
    post=v.values[0]
    if ctx.start_mm+m.values[0]!=post:
        return stop('channel_conflict')
    residual=ctx.start_mm+ctx.goal_mm-post
    status='supported' if incoming['alternatives_mm']==[post] else 'corrected'
    result=dict(base,reason=status,position_mm=post,remaining_mm=residual,
                sources=[list(m.event),list(v.event)],control='hold')
    if abs(residual)>4:
        if abs(residual)>45:
            return stop('outside_action_range')
        result.update(offer_mm=residual,control='offer')
    return result


# Additional synthetic instrument, deliberately outside the historical 04 archive.
# These fixed graduations share the same observation transform as the book. They
# constrain the transform; they do not count as two more witnesses to a book move.
RULER=(50,450)
MARKS=Route('eye','external','reference','shelf-read','shelf-read','desk',
            ('mm','mm'),(1,1),0,'simulation')


def referenced(ctx,posts,hand,eye,marks,*,view_granted,clock,reference_access):
    trial=assess(ctx,posts,hand,eye,view_granted=view_granted,clock=clock)
    if trial['control']=='defer':
        return trial
    def halt(reason):
        return dict(scope=trial['scope'],heard=trial['heard'],previous='unverified',
                    offer_mm=None,position_mm=None,control='defer',reason=reason)
    if reference_access is not True or marks is None:
        return halt('missing_reference')
    port=Intake(ctx.subject(),1,[MARKS])
    port.pending=clock
    _,issues,fresh=port.accept(clock,[marks])
    if (issues or not fresh or marks.sample!=eye.sample.sample or marks.flags or
        marks.arrival_kind!='simulated' or marks.error_abs!=(0.5,0.5) or
        any(type(v) is not int for v in marks.values)):
        return halt('invalid_reference')
    if marks.values!=RULER:
        return halt('reference_mismatch')
    return dict(trial,reference=list(marks.event))


def expectation(ctx,trial,past):
    """A competing hypothesis, never a third sensor. A mismatch can mean changed
    coupling, not dishonest reporting. Only the pre-move private sample buffer is used.
    """
    from retention import predict,slide,compatible
    require(trial['scope']==digest(vars(ctx)),'foreign decision')
    if trial['control']=='defer':
        return dict(state='unresolved',offer_mm=None)
    times=[t['window'] for t in past]
    require(len(past)<=3 and times==sorted(set(times)) and all(
        integer(t['window'],0,ctx.window-1) and t['unit']=='mm' and t['quantization_mm']==0.5
        and integer(t['drive'],-80,80) and t['drive'] and integer(t['sensed'],-80,80)
        and t['source']==list(Observation(ctx.subject(),TRAVEL,1,(t['window']+1)*DT,
                (t['window']+1)*DT,(t['sensed'],)).event) for t in past),'invalid history')
    u=predict(past,ctx.window,ctx.goal_mm)
    lo,hi=sorted([slide(u,500),slide(u,1000)])
    y=trial['position_mm']-ctx.start_mm
    if not lo<=y<=hi:
        status='outside_envelope'
    elif not past:
        status='no_prior'
    elif not compatible(past,dict(drive=u,sensed=y)):
        status='possible_change'
    else:
        status='consistent'
    return dict(state=status,drive_mm=u,range_mm=[lo,hi],
                offer_mm=trial['offer_mm'] if status=='consistent' else None)


STRIP=Route('shelf','external','segment','shelf-strip','shelf-strip','desk',
            ('index',),(1,),0,'simulation')


def section_check(ctx,posts,hand,eye,packet,*,view_granted,clock,strip_access,pitch):
    """Additional simulated shelf contact. A cell cannot independently determine position.
    No use of learned history or hidden gain. Unknown is distinct from a successful repair.
    """
    a=assess(ctx,posts,hand,eye,view_granted=view_granted,clock=clock)
    if a['control']=='defer':
        return a
    def stop(reason):
        return dict(scope=a['scope'],heard=a['heard'],previous='unverified',offer_mm=None,
                    position_mm=None,control='defer',reason=reason)
    if strip_access is not True or packet is None:
        return stop('no_strip')
    if not integer(pitch,1,500) or packet.book!=ctx.book or type(packet.revision)!=int or packet.revision!=ctx.version:
        return stop('wrong_strip')
    m=packet.sample
    registered=replace(STRIP,name='segment-'+str(pitch))
    port=Intake(ctx.subject(),1,[registered])
    port.pending=clock
    _,issues,fresh=port.accept(clock,[m])
    if (issues or not fresh or m.sample!=clock or m.flags or m.arrival_kind!='simulated'
            or m.error_abs!=(0,) or not integer(m.values[0],0,500//pitch)):
        return stop('invalid_strip')
    if a['position_mm']//pitch!=m.values[0]:
        return stop('different_section')
    return dict(a,section=list(m.event))
