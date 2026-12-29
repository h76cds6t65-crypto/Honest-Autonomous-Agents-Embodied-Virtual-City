# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Reduce scripted evidence. All control and observation sources are experimental."""
from focus import Focus
from streams import Identity
from room import PEERS, require, integer

ORIGINS = {'motor': 'SELF', 'spinal': 'REFLEX', 'impact': 'EXTERNAL',
           'override': 'OWNER_TAKEOVER'}


def observation(run, actor, step, source, busy):
    who = Identity(run, actor, 'M', 'anonymous-fixture', '1')
    # Reuse the existing attention gate. Only its result goes into the atomic day receipt.
    f = Focus(':memory:', who, 1)
    try:
        return f.receive(who, str(step), step, source, permit=True,
                         busy=busy, quality='clear', read=lambda: source)
    finally:
        f.close()


def motion(e, actor, step):
    require(type(e) is dict and set(e) == {'channels', 'expected_mm', 'measured_mm',
            'motor_intent', 'permit', 'subject', 'sample'}, 'unknown motion evidence')
    require(e['subject'] == actor and type(e['sample']) is int and
            e['sample'] == step and integer(e['measured_mm'], -500, 500),
            'unknown feedback')
    channels = e['channels']
    require(type(channels) is list and len(channels) == 1 and
            type(channels[0]) is str and channels[0] in ORIGINS, 'ambiguous origin')
    origin = ORIGINS[channels[0]]
    intent = e['motor_intent']
    expected = e['expected_mm']
    if origin == 'SELF':
        require(type(intent) is str and intent in ('reach', 'transfer', 'modify')
                and integer(expected, -500, 500), 'missing motor intent')
    else:
        require(intent is None and expected is None, 'misattributed intent')
    if origin == 'OWNER_TAKEOVER':
        require(e['permit'] == 'lab-override/' + actor + '/' + str(step),
                'missing takeover grant')
    else:
        require(e['permit'] is None, 'unexpected grant')
    return dict(control_origin=origin, motor_intent=intent,
                expected_feedback_mm=expected, measured_feedback_mm=e['measured_mm'],
                voluntary=origin == 'SELF', evidence=channels[0])


def rest(body, op, tick, recall):
    """The sleep marker is a state proxy. Light is deliberately not a transition."""
    state = body['rest_status']
    require(recall is None or (type(recall) is bool and op in ('wake_alarm','wake_rest')), 'recall evidence')
    if op == 'settle':
        require(state == 'awake', 'not awake')
        body.update(rest_status='drowsy', sleep_proxy=1, arousal_source=None)
    elif op == 'sleep':
        require(state == 'drowsy', 'sleep phase')
        body.update(rest_status='asleep', sleep_proxy=2, candidate=None)
    elif op == 'dream_sample':
        require(state == 'asleep', 'not asleep')
        body['candidate'] = dict(origin='dream_proxy', at=tick, world_fact=False)
    elif op in ('wake_alarm', 'wake_rest'):
        require(state == 'asleep', 'not asleep')
        body.update(rest_status='awake', sleep_proxy=0, arousal_source=op,
                    last_recall=None)
        body['last_recall'] = body['candidate'] if recall is True else None
        require(recall is not True or body['last_recall'] is not None, 'no dream sample')
        body['candidate'] = None
    elif op == 'resume':
        require(state == 'drowsy', 'not drowsy')
        body.update(rest_status='awake', sleep_proxy=0, arousal_source='resume')
    else:
        raise ValueError('unknown rest signal')
    return dict(rest_status=body['rest_status'], sleep_proxy=body['sleep_proxy'],
                arousal_source=body['arousal_source'], validity_domain='scripted-phase',
                sample=(op == 'dream_sample'))


def deliver(state, now, grants):
    # Transport may run without the recipient being scheduled. A reply takes its own hop.
    deliveries = {}
    for key, v in state['invites'].items():
        pair = v['sender'] + v['target']
        if v['revoked'] is not None:
            continue
        if pair not in grants:
            v['revoked'] = now
            deliveries[key] = 'revoked'
        elif v['delivery'] is None:
            v['delivery'] = now
            deliveries[key] = 'delivered'
        elif v['pending'] is not None:
            v['reply'] = dict(value=v.pop('pending'), at=now)
            v['pending'] = None
            deliveries[key] = 'reply'
    return deliveries


def social(state, actor, op, key, target, now, grants, run):
    box = state['invites']
    require(type(key) is str and key.isascii() and key.isalnum(), 'invitation ID')
    if op == 'send':
        require(target in PEERS and actor != target and actor + target in grants
                and key not in box, 'send denied')
        book = state['book']
        require(book['owner'] == actor == book['holder'], 'not available')
        box[key] = dict(sender=actor, target=target, invitation='loan',
                        book=book['object_id'], revision=book['revision'], sent=now,
                        delivery=None, attention=None, consent=None, decision=None,
                        pending=None, reply=None, revoked=None, used=None)
        return 'sent'
    require(key in box and box[key]['target'] == actor, 'unavailable')
    v = box[key]
    require(v['revoked'] is None and v['delivery'] is not None, 'unavailable')
    if op in ('miss', 'notice'):
        require(v['attention'] is None, 'already attended')
        result = observation(run, actor, now, key, op == 'miss')
        if result == 'noticed':
            v['attention'] = now
        return result
    require(v['attention'] is not None and v['attention'] < now, 'not noticed')
    if op == 'exit':
        require(v['consent'] == 'accept', 'no active acceptance')
    else:
        require(op in ('accept', 'decline') and v['consent'] is None, 'invalid choice')
    v.update(consent=op, decision=now, pending=op)
    return op


def transfer(state, actor, change, move, now):
    """Discrete object ledger. Only a bounded fixture measurement can change its pose."""
    b = state['book']
    require(type(change) is dict and set(change) == {'id','revision','op','invitation',
            'from_mm','to_mm','wear_delta','gates'}, 'unknown transfer')
    require(change['id'] == b['object_id'] and type(change['revision']) is int and
            b['revision'] == change['revision'] and b['holder'] == actor,
            'stale or not held')
    gates = change['gates']
    require(type(gates) is dict and set(gates) == {'permission','reach','contact',
            'force','material'} and all(v is True for v in gates.values()), 'precondition')
    start, end = change['from_mm'], change['to_mm']
    require(integer(start,0,500) and start == b['position_mm'] and integer(end,0,500)
            and end - start == move['measured_feedback_mm'] and
            integer(change['wear_delta'],0,10), 'unverified displacement or wear')
    op, key = change['op'], change['invitation']
    if op != 'lend':
        require(key is None, 'unexpected loan')
    if op == 'lend':
        require(move['motor_intent'] == 'transfer' and type(key) is str and
                key in state['invites'], 'missing loan')
        v = state['invites'][key]
        require(v['sender'] == actor == b['owner'] and v['revision'] == b['revision']
                and v['book'] == b['object_id'] and v['revoked'] is None and
                v['used'] is None and v['consent'] == 'accept' and v['reply']
                and v['reply']['value'] == 'accept' and v['reply']['at'] <= now,
                'no current consent')
        v['used'] = now
        b['holder'] = v['target']
    elif op == 'return':
        require(move['motor_intent'] == 'transfer' and b['holder'] != b['owner'],
                'not borrowed')
        b['holder'] = b['owner']
    elif op == 'modify':
        require(actor == b['owner'] and move['motor_intent'] == 'modify', 'not owner')
        b['geometry_version'] += 1
    else:
        require(op == 'move', 'unknown operation')
    b['position_mm'] = end
    b['revision'] += 1
    b['wear'] += change['wear_delta']
    b['origin'] = move['control_origin']
    b['updated'] = now
    return b.copy()
