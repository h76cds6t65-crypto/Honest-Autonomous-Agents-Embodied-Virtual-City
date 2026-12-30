# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Optional offline workshop. A proposal carries no real-world privileges."""
from ledger import digest
from room import require,PEERS,integer

INK=48

def empty():
    return dict(version=0,proposal=None,accepted={},departed=[],remaining=INK,
                tiles=[],head='ROOT',charter=None)


def leave(panel,who,at):
    require(who in PEERS,'seat')
    if who not in panel['departed']:
        panel['departed'].append(who)
    panel['accepted'].pop(who,None)
    if len(panel['accepted'])<2:
        panel['charter']=None
    return dict(actor=who,at=at,kind='left',retained=panel['version'])


def eligible(panel,who,offered):
    return (offered and who not in panel['departed'] and
            who not in panel['accepted'] and panel['remaining']>0)


def permission(panel,who,t):
    return (panel['charter'] is not None and who in panel['accepted'] and
            t>panel['charter']['at'] and t>panel['accepted'][who] and panel['remaining']>0)


def ratify(panel,who,at,proposal):
    require(eligible(panel,who,True) and proposal==panel['proposal'] and
            proposal is not None and proposal['at']<at,'stale or duplicate vote')
    panel['accepted'][who]=at
    if not panel['charter'] and len(panel['accepted'])>=2:
        panel['charter']=dict(at=at,rule='one tile per revision',members=sorted(panel['accepted']))
    return dict(kind='opt_in',actor=who,at=at)


def commit(panel,who,at,version,observed):
    require(permission(panel,who,at),'no current consent')
    require(integer(version,0,INK) and version==panel['version'],'revision conflict')
    require(observed['at']==at and observed['source']=='room' and
            integer(observed['light'],0,1400),'no public measurement')
    cell=dict(id=version+1,prior=panel['head'],author=who,at=at,
              light=observed['light'],tone=min(5,observed['light']//80),
              vote=panel['accepted'][who],charter=panel['charter']['at'])
    panel['tiles'].append(cell)
    panel['head']=digest(cell)
    panel['remaining']-=1
    panel['version']+=1
    return dict(kind='contribution',cell=cell.copy(),receipt=panel['head'])


def settle(panel,t,open_to,actions,light,exits):
    """All departures precede votes. A contested revision costs neither side ink."""
    result={p:leave(panel,p,t) for p in sorted(exits)}
    if open_to and panel['proposal'] is None:
        panel['proposal']=dict(at=t,topic='room light sampler')
    for p in sorted(actions):
        if p not in exits and actions[p]=='join':
            require(p in open_to,'not invited')
            result[p]=ratify(panel,p,t,panel['proposal'])
    writers=[]
    for p in sorted(actions):
        if actions[p]!='compose' or p in exits:
            continue
        if p not in open_to or not permission(panel,p,t):
            result[p]=dict(kind='not_authorized')
        else:
            writers.append(p)
    if len(writers)==1:
        p=writers[0]
        result[p]=commit(panel,p,t,panel['version'],dict(source='room',at=t,light=light))
    else:
        for p in writers:
            result[p]=dict(kind='conflict')
    require(len(panel['tiles'])==panel['version']==INK-panel['remaining'],'ink accounting')
    return result
