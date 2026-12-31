# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""R-103. Pure transitions over finite, examiner-supplied anonymous tapes.

No actor or credentials. The caller authenticates the tape against the pinned
archive before supplying samples. Returns local display and optional activity
constraints, never a command, permission, identity, emotion or world fact.
"""
from dataclasses import asdict, dataclass, replace
from math import isfinite

from ledger import digest, Conflict

# Hypotheses in discrete opportunities, NOT durations calibrated on a body.
SPAN = 2
BATCH = 3
LIMIT = 2
PLANS = ('omit_play', 'omit_explore', 'quiet')
PULSES = ('ambiguous', 'impact', 'welcome')
PROTECTED = ('core', 'privacy', 'identity', 'refusal', 'cost', 'event', 'permission',
             'sleep_pressure', 'reflex', 'memory', 'relationship', 'rights', 'approval')


@dataclass(frozen=True)
class Reading:
    seat: str
    form: str
    t: int
    phase: str
    pulse: str | None
    fast: int
    slow: int
    prior: str | None
    pressure: float | None
    melatonin: float | None

    def check(self):
        if self.seat not in ('A','B','C','D') or self.form not in ('Q','S','M'):
            raise Conflict('unknown scope')
        if type(self.t) is not int or not 0 <= self.t < 112:
            raise Conflict('outside tape')
        if self.phase not in ('awake', 'asleep', 'drowsy') or self.pulse not in (None, *PULSES):
            raise Conflict('source')
        if any(type(v) is not int or not 0 <= v <= n for v,n in ((self.fast,20),(self.slow,32))):
            raise Conflict('bad reflex')
        if self.pulse is not None and self.fast < 8:
            raise Conflict('missing orienting response')
        if self.t == 0:
            if (self.prior,self.pressure,self.melatonin) != (None,None,None):
                raise Conflict('no previous interval')
        elif (type(self.prior) is not str or len(self.prior) != 64
              or any(c not in '0123456789abcdef' for c in self.prior)
              or any(type(v) not in (int,float) or not isfinite(v) or v < 0
                     for v in (self.pressure,self.melatonin))):
            raise Conflict('previous interval unavailable')

    def key(self):
        return digest(['lab/r103/reading',asdict(self)])


@dataclass(frozen=True)
class Change:
    seat: str
    form: str
    t: int
    op: str
    ref: str
    value: str = ''
    origin: str = 'fixture_self'
    reason: str = 'sandbox'


@dataclass(frozen=True)
class State:
    seat: str
    form: str
    step: int = 0
    active: str = ''
    roots: tuple = ()        # immutable (sample, kind, step) of separate onsets
    masked: tuple = ()       # one suppress request per onset, even if ended early
    until: int = -1          # exclusive
    evidence: tuple = ()     # (root, preference), one vote per recovered episode
    withdrawn: tuple = ()
    plan: str = ''
    status: str = 'empty'
    revision: int = 0
    history: str = 'ROOT'


def level(s, kind):
    # Fold non-overlapping groups of distinct reviewed episodes. A single
    # opposing event cannot erase a previously acquired inclination.
    by_key = {key: cue for key,cue,_ in s.roots}
    count, last, strength = 0, None, 0
    for key, direction in s.evidence:
        if key in s.withdrawn or by_key[key] != kind:
            continue
        count = count+1 if last == direction else 1
        last = direction
        if count == BATCH:
            strength = max(-LIMIT,min(LIMIT,strength+direction))
            count = 0
    return strength


def edit(s, x, req):
    """Exactly one optional request for this window. No field-name writes."""
    if req is None:
        return s,'none'
    if type(req) is not Change:
        raise Conflict('malformed request')
    if (req.seat != s.seat or req.form != s.form or type(req.t) is not int
            or req.t != x.t or req.origin != 'fixture_self'):
        return s,'denied_scope'
    if any(type(v) is not str for v in (req.op,req.ref,req.value,req.reason)) or not req.reason.strip():
        return s,'denied_input'
    op, ref, val = req.op, req.ref, req.value
    if op in PROTECTED:
        return s,'protected'
    if x.phase != 'awake' or x.t == 0:
        return s,'unavailable'
    if op in ('hide','show'):
        if not s.active or ref != s.active or val:
            return s,'no_matching_onset'
        if op == 'show':
            if s.until <= x.t:
                return s,'not_hidden'
            return replace(s,until=x.t),'restored'
        if ref in s.masked:
            return s,'no_extension'
        return replace(s,masked=s.masked+(ref,),until=x.t+SPAN),'hidden'
    if op in ('review','retract'):
        roots = {k:t for k,_,t in s.roots}
        if ref not in roots or roots[ref] >= x.t or ref == s.active:
            return s,'no_completed_onset'
        used = {k for k,_ in s.evidence}
        if op == 'retract':
            if ref not in used or ref in s.withdrawn or val:
                return s,'not_current'
            return replace(s,withdrawn=s.withdrawn+(ref,)),'retracted'
        if ref in used:
            return s,'duplicate_source'
        if val not in ('keep_space','seek_activity'):
            return s,'outside_range'
        direction = 1 if val == 'keep_space' else -1
        return replace(s,evidence=s.evidence+((ref,direction),)),'reviewed'
    if op not in ('create','revise','pause','resume','abandon','restore'):
        return s,'unsupported'
    if ref != x.key():
        return s,'wrong_window'
    allowed = {'create':('empty','abandoned'), 'revise':('active','paused'),
               'pause':('active',),'resume':('paused',),'abandon':('active','paused'),
               'restore':('abandoned',)}
    if s.status not in allowed[op]:
        return s,'invalid_transition'
    if (op in ('create','revise') and val not in PLANS) or (op not in ('create','revise') and val):
        return s,'outside_range'
    status = {'pause':'paused','abandon':'abandoned','revise':s.status}.get(op,'active')
    return replace(s,plan=val or s.plan,status=status,revision=s.revision+1),op


def step(s, x, req=None):
    x.check()
    if (x.seat,x.form,x.t) != (s.seat,s.form,s.step):
        raise Conflict('scope, gap or stale reading')
    # Repeated samples of one unresolved response are one source. Only an
    # observed return of *both* components to zero can rearm the episode.
    if x.fast == x.slow == 0:
        s = replace(s,active='',until=-1)
    elif x.pulse and not s.active and x.phase == 'awake' and x.t > 0:
        key = x.key()
        s = replace(s,active=key,roots=s.roots+((key,x.pulse,x.t),))
    before = s
    s,status = edit(s,x,req)
    kind = s.roots[-1][1] if s.active else None
    bias = level(s,kind) if kind else 0
    masked = bool(s.active and x.t < s.until)
    # L-II only acts on expression. L-III can suggest a voluntary pause
    # in a familiar context. L-IV can independently set aside a pastime.
    omitted = set()
    if s.status == 'active':
        if s.plan in ('omit_play','quiet'):
            omitted.add('play')
        if s.plan in ('omit_explore','quiet'):
            omitted.add('explore')
    if bias > 0 and x.slow >= (3 if bias == 1 else 1):
        omitted.update(['explore','play'])
    if bias < 0:
        # Revising an optional suggestion never restores a forbidden option.
        hint = 'consider_activity'
    elif bias > 0:
        hint = 'consider_pause'
    else:
        hint = 'none'
    raw = dict(prior=x.prior,pressure=x.pressure,melatonin=x.melatonin,fast=x.fast,slow=x.slow,
               high=None if not x.t else (x.pressure>=.5 and x.melatonin>=1.))
    output = dict(status=status,reading=x.key(),protected=raw,expression=0 if masked else x.fast,
                  hidden=masked,kind=kind,weight=bias,hint=hint,omit=sorted(omitted),
                  plan=s.plan,plan_state=s.status,revision=s.revision,
                  changed=s!=before,root=s.active,until=s.until)
    record = dict(step=x.t,input=asdict(x),request=asdict(req) if req else None,
                  output=output,previous=s.history)
    s = replace(s,step=x.t+1,history=digest(record))
    return s,record


def restrict(options, output):
    """Filter optional pastimes only. No new activity, access or obligation."""
    return {k:v for k,v in options.items()
            if k not in ('play','explore') or k not in output['omit']}
