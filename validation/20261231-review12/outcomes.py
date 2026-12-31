# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Read-only review of source_01 vs link_01, then count trial outcomes.
Run in a fresh interpreter. Only the examiner reads archived ground truth and
anonymous sleep states. No new evidence or decisions enter an actor's state.
"""
from collections import Counter
from pathlib import Path
import json
import hashlib
import lzma
import sys
from unittest.mock import patch

if not __debug__:
    raise RuntimeError("Enable assertions")
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / '20261230-source01'))
from restore import extract
import source_branch as branch


def load_pinned(path, expected):
    raw = lzma.decompress(path.read_bytes())
    assert hashlib.sha256(raw).hexdigest() == expected, path.name
    return raw


def indexed(rows, field):
    result = {r[field]: r for r in rows}
    assert len(rows) == len(result) == 82
    return result


def check_wait(x, row, before):
    """Observe the original no-offer branch for all nine opportunities.
    A waking observer does not imply a grant, a new reading or a decision.
    A pre-existing sample is never extended past its original lifetime.
    """
    initial = row['phase']
    state, eye = branch.inspect(x)
    assert eye['position_mm'] == row['post']
    assert row['offered'] is None and initial != 'awake'
    times = []
    advance = branch.advance

    def watch(s, frame, seed):
        assert frame['offer'] is None
        times.append((s['steps'], s['bodies']['B']['rest_status']))
        return advance(s, frame, seed)

    with patch.object(branch, 'advance', watch):
        out = branch.after(x, state, row['offered'])
    assert branch.advance is advance
    assert [t for t, _ in times] == list(range(x['window'] + 2, x['window'] + 11))
    assert not out['executed'] and out['position_mm'] == row['post']
    assert out['steps'] == before['control']['hold']['steps']
    assert out['receipt'] == before['control']['hold']['receipt']
    return [t for t, phase in times if phase == 'awake']


def compare(pri):
    d = pri / 'research'
    raw = load_pinned(d / 'source_01/branches.jsonl.xz',
                      '79bd62f27f6d8114a303fe14ce7581a9a7ca515169b199d02b32e9fa97eee9df')
    sources = indexed([json.loads(r) for r in raw.splitlines()], 'prior_receipt')
    link = json.loads(load_pinned(d / 'link_01/records.json.xz',
                      '709352a1e5a6aea810fd4b985617f8c88f257d0e8d8f155a11e4a4500061c6f6'))
    checks = indexed(link['paired'], 'prior')
    original = indexed(extract(d / 'daily_04'), 'event')
    assert original.keys() == sources.keys() == checks.keys()
    losses, missed, offered, old, new = [], Counter(), Counter(), [], []
    # Reject a duplicate key even when it leaves 82 distinct events.
    try:
        indexed(list(original.values()) + [next(iter(original.values()))], 'event')
    except AssertionError:
        pass
    else:
        raise AssertionError('duplicate receipt accepted')
    directions = Counter()
    phase_later = Counter()
    for key, x in original.items():
        a, b = sources[key], checks[key]
        t = x['window']
        assert t == a['window'] == b['at']
        prior = a['control']['checked']
        now = b['clean']
        target = a['scoring_only']['target_mm']
        assert target == x['goal'] + x['start']['position_mm']
        assert a['scoring_only']['book_after_first_mm'] == now['post']
        assert now['phase'] == x['world']['bodies']['B']['rest_status']
        assert a['decision']['offer_mm'] == now['blind_offer']
        assert now['blind_offer'] is None or abs(now['blind_offer']) > 4
        if now['status'] == 'consistent':
            assert now['offered'] == now['blind_offer']
        else:
            assert now['status'] in ('no_feedback', 'no_authorized_check')
            assert now['offered'] is None and not now['executed']
        assert abs(target - now['post']) == a['control']['hold']['error_mm']
        old.append(prior['error_mm'])
        new.append(now['absolute_mm'])
        assert old[-1] == abs(prior['position_mm'] - target)
        assert len(b['pairs']) == int(x['measurement'] is not None)
        later = []
        if b['pairs']:
            pair = b['pairs'][0]
            directions[pair['delta']] += 1
            assert pair['slip']['projection'] == pair['drift']['projection']
            assert pair['slip']['phase'] == pair['drift']['phase'] == now['phase']
            if now['status'] == 'no_authorized_check':
                assert pair['drift']['status'] == pair['slip']['status'] == now['status']
                missed[now['phase']] += 1
                later = check_wait(x, now, a)
                phase_later['awake_at_least_once' if later else 'never_awake'] += 1
            else:
                assert now['status'] == 'consistent' and now['phase'] == 'awake'
        else:
            assert now['status'] == 'no_feedback'
        if now['blind_offer'] is not None:
            offered[now['status']] += 1
        if prior['executed'] != now['executed'] or old[-1] != new[-1]:
            assert prior['executed'] and not now['executed']
            assert old[-1] <= 4 < new[-1]
            assert now['status'] == 'no_authorized_check'
            assert abs(now['post'] - target) == new[-1]
            assert prior['confirmation']['position_mm'] == prior['position_mm']
            losses.append(dict(window=t, target_mm=target, prior_mm=prior['position_mm'],
                               gated_mm=now['post'], proposed_delta_mm=now['blind_offer'],
                               prior_error_mm=old[-1], gated_error_mm=new[-1],
                               prior_move_slot=len(prior['steps']), observer=now['phase'],
                               awake_at_later_slot_start=later))
    assert sum(directions.values()) == 79 and sum(missed.values()) == 34
    assert [v['window'] for v in losses] == [3698, 5797]
    assert sum(old) == 53 and sum(new) == 75
    assert sum(v <= 4 for v in old) == 79 and sum(v <= 4 for v in new) == 77
    assert sum(phase_later.values()) == 34
    assert all(not item['awake_at_later_slot_start'] for item in losses)
    return dict(events=len(original), change=losses, offers_by_status=offered,
                paired_shift_mm=directions, unavailable_at_check=missed,
                later_nine_slot_starts=phase_later,
                source_within_4=sum(v <= 4 for v in old), link_within_4=sum(v <= 4 for v in new),
                source_total_error_mm=sum(old), link_total_error_mm=sum(new))


def counts(rows):
    summary = Counter()
    for a in rows:
        records, calls, balance = a['records'], a['calls'], a['balance']
        end = records[-1]
        latest = [r for r in records if r['read'] and r['read']['revision'] == end['revision']]
        reached = abs(end['mm'] - a['summary']['goal']) <= 4
        assert bool(latest) == a['summary']['confirmed_last']
        assert all(r['read']['mm'] == end['mm'] for r in latest)
        assert len(calls) == balance['paid'] == len(set(balance['events']))
        assert balance['credits'] + balance['paid'] == 500 and balance['held'] == 0
        assert sum(c['delivered'] for c in calls) == len(a['witness'])
        assert len(calls) == len(set(c['t'] for c in calls))
        summary.update(dict(trials=1, slots_paid=balance['paid'],
            guest_samples=sum(c['reads'] for c in calls), shared=sum(c['delivered'] for c in calls),
            revision_observed=int(bool(latest)), within_4=int(reached),
            previously_observed_outside_goal=int(bool(latest) and not reached),
            at_goal_unconfirmed=int(not latest and reached)))
    return summary


def stages(pri):
    log = json.loads(load_pinned(pri / 'docs/review_12/trials.json.xz',
                      'bef43601019ed652a3a7d87ce5f50fbe2432d204f26cce6aa0aaf761f7a0e3c3'))
    eligible = [v for v in log['pairs'] if 't' in v]
    assert len(eligible) == 19
    totals = {k:counts([p[k] for p in eligible]) for k in ['normal','missing','declined']}
    for p in eligible:
        for k in ['missing','declined']:
            assert all(c['t'] < p['t'] for c in p[k]['calls'] if c['delivered'])
            assert p[k]['records'][-1]['mm'] == 261 and p[k]['summary']['goal'] == 275
    for k in ['no_slot_37', 'no_slot_99', 'decline_99', 'late_revoke_99', 'no_slot_104']:
        totals[k] = counts([log['fixed'][k]])
    assert totals['normal']['within_4'] == 13
    assert totals['missing'] == totals['declined']
    assert totals['missing']['slots_paid'] == 38 and totals['missing']['shared'] == 19
    assert totals['no_slot_104']['at_goal_unconfirmed'] == 1
    return totals


if __name__ == '__main__':
    pri = Path(sys.argv[1]).resolve()
    data = dict(comparison=compare(pri), diagnostics=stages(pri),
                evidence='VERIFIED_OFFLINE', coverage='PASS_WITH_SCOPE',
                controller_changed=False, retry_test='NOT_RUN', other_host='NOT_RUN')
    print(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2))
