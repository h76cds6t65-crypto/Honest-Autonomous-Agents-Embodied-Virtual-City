# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
from pathlib import Path
from unittest.mock import patch
import sys, json
from dataclasses import replace

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/'20261231-r103'))
import checks
from ledger import Conflict, digest
from episode_origin import Origin, ReviewTape

if not __debug__:
    raise RuntimeError('assertions required')


def exercise(xs, case, name='learn'):
    old = checks.schedule(xs, name)
    tape = ReviewTape('session', 'A', xs[0].form)
    events, allowed, blocked = [], {}, []
    for x in xs:
        i = x.t
        origin = None
        if x.pulse:
            first = 2 if case == 'relay' and i in (14,26) else i
            origin = Origin('session', 'A', x.form, first, 'onset-'+str(first))
            if i == 14:
                if case == 'other': origin = replace(origin, seat='B')
                if case == 'unrelated': origin = replace(origin, run='other')
                if case == 'future': origin = replace(origin, first=i+1)
                if case == 'missing': origin = None
                if case == 'wrong_form': origin = replace(origin, form='M' if x.form=='S' else 'S')
        accepted, e, why = tape.apply(x, old.get(i), origin)
        if accepted is not None: allowed[i] = accepted
        if why != 'unchanged': blocked.append([i, why])
        events.append(e)
    tag = tape.head
    try:
        tape.apply(xs[-1], None)
    except Conflict:
        assert tape.head == tag
    else:
        raise AssertionError('stale step accepted')
    assert checks.run(xs, allowed)[1] == events
    return allowed, events, dict(blocked=blocked, head=tape.head, weight=events[40]['output']['weight'])


def test(log=None):
    stats = {}
    for f in 'QSM':
        xs = checks.tape(f, log[f][0] if log else None)
        _, base = checks.run(xs, checks.training(xs))
        assert base[40]['output']['weight'] == 1
        tape = ReviewTape('session','A',f)
        for bad in [False, {}, 1, object()]:
            before=tape.head
            try: tape.apply(xs[0],bad)
            except Conflict: assert before==tape.head and tape.state.step==0
            else: raise AssertionError('malformed request')
        row = {}
        for name in ('reference','suppress','single','learn','retract','prefer','abandon','together'):
            _, frames, audit = exercise(xs,'independent',name)
            assert frames == checks.run(xs, checks.schedule(xs,name))[1]
            row[name] = audit
        for distortion in ('relay','other','unrelated','future','missing','wrong_form'):
            _, frames, audit = exercise(xs,distortion)
            assert audit['weight']==0 and len(audit['blocked'])==(2 if distortion=='relay' else 1)
            assert all(x['output']['protected']==y['output']['protected'] for x,y in zip(base,frames,strict=True))
            row[distortion] = audit
        stats[f] = row
    return stats


def linked(log, model, path, pads):
    import connection as c
    stats = test(log)
    # One previously observed seed where the optional menu affected the decision.
    seed = c.link.RUN + '/control/1'
    rows = log['M'][0]
    for a in log['adapted']:
        if a['seed']==1: rows = rows[:96]+a['rows']
    xs = checks.tape('M',rows)
    accepted = exercise(xs,'relay')[0]
    trials = {}
    for variant in ('reference','unaware','screened','retract'):
        name = 'learn' if variant in ('unaware','screened') else variant
        req = accepted if variant=='screened' else checks.schedule(xs,name)
        with patch.object(checks,'schedule',lambda *_:req):
            out = c.trial(log,model,path/variant,pads,name,seed=seed,rows=rows)
        trials[variant] = dict(choices=[v['world']['choice'] for v in out['trace']],
             weight=out['trace'][40]['record']['output']['weight'],world=out['summary'],
             other=digest([v['action_log']['other'] for v in out['trace']]),credits=out['balance']['paid'])
    a = trials['reference']
    assert trials['unaware']['choices'][40] != a['choices'][40]
    assert all(trials[k]['choices']==a['choices'] for k in ('screened','retract'))
    assert all(t['other']==a['other'] and t['world']['motions']==a['world']['motions']
               and t['credits']==a['credits'] for t in trials.values())
    return dict(controls=stats,trial=trials)


if __name__=='__main__':
    print('synthetic scopes', ','.join(test()))
