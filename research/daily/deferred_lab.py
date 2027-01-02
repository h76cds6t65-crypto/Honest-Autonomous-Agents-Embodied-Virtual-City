# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Finite invitation transcript for anonymous book trials. No transport or identity service."""
from ledger import digest, Conflict


def ticket(run, book, rev, start, generation=0):
    if (not run or not book or type(rev) is not int or rev<1 or type(start) is not int or
            start<0 or type(generation) is not int or generation<0):
        raise Conflict('scope')
    scope=[run,'M','A','B',book,rev,start,generation]
    return dict(scope=scope, key=digest(scope), through=start+9, status='unknown',
                last=start-1, history=[], used=None, closed=None)


def signal(q, issued, kind, *, author='B', nonce=None):
    return dict(thread=q['key'], author=author, to='A', issued=issued, kind=kind,
                nonce=nonce or digest([q['key'],author,issued,kind]))


def collect(q, now, batch, *, revision, awake, willing):
    """All arrivals at a barrier precede use. A later barrier can only revoke an open use."""
    start=q['scope'][6]
    if type(now) is not int or now<q['last'] or now<start:
        raise Conflict('backward clock')
    q['last']=now
    names={r['msg']['nonce']:r['msg'] for r in q['history']}
    got=set()
    for m in batch:
        if (type(m) is not dict or set(m)!={'thread','author','to','issued','kind','nonce'}
            or m['thread']!=q['key'] or m['to']!='A' or type(m['issued']) is not int
            or not start<=m['issued']<=now or type(m['nonce']) is not str or not m['nonce']
            or type(m['kind']) is not str):
            continue
        tag=m['kind']
        if not (m['author']=='B' and tag in ('busy','withdrawn','declined','offer')
                or m['author']=='scheduler' and tag=='no_slot'):
            continue
        if m['nonce'] in names:
            if m!=names[m['nonce']]:
                got.add('conflict')
                q['history'].append(dict(received=now,msg=m.copy(),collision=True))
            continue
        names[m['nonce']]=m
        q['history'].append(dict(received=now,msg=m.copy()))
        if tag in ('withdrawn','declined') or m['issued']==now:
            got.add(tag)
    if q['closed'] is not None:
        return False
    cause=next((v for v in ('withdrawn','declined','conflict') if v in got),None)
    if now>q['through']:cause='expired'
    if type(revision) is not int or revision!=q['scope'][5]:cause='stale'
    if cause is None and got & {'busy','no_slot'}:
        if now!=start or len(got)>1:cause='conflict'
        else:q['status']=next(iter(got))
    if cause:
        q.update(status=cause,closed=now)
        return False
    fresh=q['scope'][7]>0 and now==start and q['status']=='unknown'
    delayed=now==start+1 and q['status'] in ('busy','no_slot')
    if ('offer' in got and (fresh or delayed) and q['used'] is None
            and awake is True and willing is True):
        q.update(used=now,status='permitted_once')
        return True
    return False


def renew(old, now, rev, *, initiated_by, willing):
    """Independent proposal after a completed barrier. No implicit invitation retry."""
    run,_,_,_,book,_,_,generation=old['scope']
    if (old['closed'] is None or now<=old['last'] or initiated_by!='B' or willing is not True
            or now>old['through']):
        return None
    q=ticket(run,book,rev,now,generation+1)
    q['through']=old['through']
    return q


def cancel_open(x, q, receipt, accepted_at):
    """Only the outstanding task that this disclosure caused may be cancelled."""
    if q['closed'] is None or q['scope'][0]!=x['seed']:return
    if receipt and (x.get('pending') or {}).get('receipt')==receipt:
        x['pending']=None
    n=x['scene']['inner']['A']
    if accepted_at is not None and n['request'] and n['request']['start']==accepted_at:
        n['request']=None

