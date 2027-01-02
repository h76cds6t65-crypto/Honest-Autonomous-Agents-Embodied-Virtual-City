# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Optional follow-up on anonymous unassigned wake observations only."""
from copy import deepcopy
from questions_lab import sample,candidates,choose,observe
from lab_inner import initial,interest,selection
from ledger import digest,Conflict


def test(sim):
    source=sim['baseline']
    timeline={r['t']:r for r in source['records']}
    rows=source['trial']['records']
    run=source['trial']['history'][0]['sample']['source'][0]
    assert rows[98]['sleep']['recalled'] and not rows[98]['sleep']['world_fact']
    def read(t):
        assert rows[t]['phase']=='awake'
        return sample('A',run,'M',t,timeline[t]['fields'])
    a,b=read(98),read(99)
    def ask(u,v,ok=True):return candidates(u,v,'A',run,'M',100,open_to_it=ok)
    q=ask(a,b)
    assert not ask(a,b,False) and not ask(a,a) and not ask(a,dict(b,fields=a['fields']))
    for k,v in [('viewer','B'),('form','Q'),('origin','dream'),('run','other'),('t',100)]:
        assert not ask(a,dict(b,**{k:v}))
    menu=[interest(initial('A'),k,100,'comparison')['question'] for k in ('self','other','shared')]
    assert len(q)==3 and len({e['id'] for e in q+ask(a,b)})==3
    assert all(e['question'] not in menu for e in q)
    # Treat a queued commitment as a reason to delay. The original bench trace is read-only.
    assert choose(q[0],'A',100,'investigate',occupied=True)=='shelve'
    assert choose(q[1],'A',100,'investigate')=='investigate'
    choose(q[2],'A',100,'abandon')
    try:choose(q[2],'A',101,'investigate')
    except Conflict:pass
    else:raise AssertionError('revived')
    try:choose(q[0],'B',101,'abandon')
    except Conflict:pass
    else:raise AssertionError('owner')
    choose(q[0],'A',106,'investigate')
    for e in q[:2]:
        assert observe(e,read(107),read(108),109)
        assert not observe(e,read(107),read(108),110)
        assert not observe(e,read(108),read(109),110)
        assert not observe(e,dict(read(109),origin='dream'),read(110),111)
        assert observe(e,read(109),read(110),111)
    assert not observe(q[2],read(109),read(110),111)
    options={'idle':'no obligation','rest':'pause','explore':q[0]['question']}
    choices=[selection(options,initial('A'),'A',t,run) for t in range(106,112)]
    return dict(ideas=q,context=[a,b],fixture_choices=choices),dict(created=len(q),
        reserved=1,not_created_if_unwilling=0,abandoned=1,followed=2,readings=[
        v['reading'] for e in q for v in e['evidence']],independent_decisions=False)
