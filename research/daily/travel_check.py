# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Relative motion tick counter. An offline check on a *candidate* correction.
Sealed examiner supplies observations, never the cause or final world result.
"""
from dataclasses import dataclass

from room import integer, DT
from streams import Route, Intake, Observation
from source_check import assess, Packet

PITCH = 5
MAX_MM = 80
COUNT = Route('fixture','external','relative-count','passive-roller','roller-axis',
              'stroke',('tick',),(1,),DT,'simulation')


def ticks(mm):
    """Signed, completed pitch intervals after a reset at the start of motion."""
    if type(mm) is not int:
        raise ValueError('integer fixture')
    return (1 if mm >= 0 else -1) * (abs(mm)//PITCH)


def interval(value):
    if not integer(value,-MAX_MM//PITCH,MAX_MM//PITCH):
        raise ValueError('counter range')
    a=value*PITCH
    return (max(-MAX_MM,a-(PITCH-1 if value<=0 else 0)),
            min(MAX_MM,a+(PITCH-1 if value>=0 else 0)))


@dataclass(frozen=True)
class Check:
    reason: str
    proposal: int | None = None
    bounds: tuple | None = None
    # This layer cannot promote comparison to knowledge of the true location.
    confirmed: bool = False


def screen(ctx,reports,hand,sight,counter,*,clock,can_view,can_read,distinct):
    decision=assess(ctx,reports,hand,sight,view_granted=can_view,clock=clock)
    if decision['control']=='defer':
        return Check(decision['reason'])
    if can_read is not True or distinct is not True:
        return Check('scope_or_common_origin')
    if (not isinstance(counter,Packet) or counter.book!=ctx.book
        or type(counter.revision) is not int or counter.revision!=ctx.version):
        return Check('wrong_or_missing_counter')
    obs=counter.sample
    if not isinstance(obs,Observation) or obs.route!=COUNT:
        return Check('different_path')
    if (not isinstance(obs.values,tuple) or len(obs.values)!=1
        or not integer(obs.values[0],-MAX_MM//PITCH,MAX_MM//PITCH)):
        return Check('bad_counter')
    intake=Intake(ctx.subject(),1,[COUNT])
    intake.pending=clock
    _,issues,seen=intake.accept(clock,[obs])
    if (issues or len(seen)!=1 or obs.sample!=clock-DT or obs.arrival!=clock-DT
        or obs.flags or obs.arrival_kind!='simulated' or obs.error_abs!=(0,)):
        return Check('bad_counter')
    lo,hi=interval(obs.values[0])
    estimate=decision['position_mm']-ctx.start_mm
    if not lo<=estimate<=hi:
        return Check('disagree',bounds=(lo,hi))
    # All motion consistent with the independent channel must support the
    # direction of correction. A bin never certifies a precise position.
    a,b=ctx.goal_mm-hi,ctx.goal_mm-lo
    v=decision['offer_mm']
    if v is None:
        label='within_interval' if -4<=a<=b<=4 else 'ambiguous'
        return Check(label,bounds=(lo,hi))
    if (4<a<=v<=b<=45) or (-45<=a<=v<=b<-4):
        return Check('candidate',proposal=v,bounds=(lo,hi))
    return Check('ambiguous',bounds=(lo,hi))
