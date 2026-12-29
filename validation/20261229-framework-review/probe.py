# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline review only. No controllers, external calls or resident state."""
from itertools import permutations
from pathlib import Path
from statistics import fmean
import json
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "research" / name) for name in ("experience", "senses")]
from practice import Context, Routine
from access import assign, ingest
from bridge import Archive, Conflict
from ledger import Journal

def outcome(rows, order):
    scope = Context("A", "M", "index+middle", "original", "balance")
    routine = Routine(scope)
    trace = []
    for i in order:
        key, forces, valid = rows[i]
        assert routine.record(key, scope, forces, valid)
        assert not routine.record(key, scope, forces, valid)
        trace.append([routine.streak, routine.suggest(scope, True)])
    return trace

def ordering(report, tmp):
    original = sorted((r for r in report["press"]["held"]["trials"] if r["mode"] == "history"),
                      key=lambda r: r["total_mm"])
    assert [r["trial"] for r in original] == [f"held_history{i}" for i in range(3)]
    clean = [(r["trial"], r["measured_uN"], True) for r in original]
    assert outcome(clean, range(3))[-1] == [3, "suggest_reuse"]
    # Chronology is stipulated for this diagnostic, not a claim about the original solves.
    # Three observations with one inserted invalid sample in each possible position.
    groups = []
    for slot in range(4):
        rows = clean.copy()
        rows.insert(slot, ("offline_gap", [], False))
        reference = outcome(rows, range(4))[-1]
        assert reference[0] == 3-slot
        cases = []
        for order in permutations(range(4)):
            observed = outcome(rows, order)
            # Isolate the existing journal's ordering guarantee. These are dummy no-op frames.
            # Persist no effect. Accept only a consecutive prefix, as a separate comparator.
            log = Journal(tmp / f"journal-{slot}-{''.join(map(str,order))}.db")
            try:
                for i in order:
                    event = dict(run="diagnostic", step=i, command=dict(at=dict(step=i), apply_step=i+1),
                                 input_id=rows[i][0])
                    try:
                        log.put(event)
                    except Conflict as exc:
                        assert str(exc) == "gap"
                        break
                prefix = log.verify("diagnostic")[0]
            finally:
                log.close()
            assert (prefix == 4) == (order == (0,1,2,3))
            cases.append(dict(arrival=list(order), end=observed[-1],
                              cue_diff=observed[-1][1] != reference[1], journal_prefix=prefix))
        groups.append(dict(invalid_slot=slot, ordered_end=reference,
                           cue_changes=sum(c["cue_diff"] for c in cases),
                           streak_changes=sum(c["end"][0] != reference[0] for c in cases),
                           cases=cases))
    return groups

def archives(tmp, training, pair):
    """Test the supported single-type inputs, then the proposed multi-type boundary."""
    masks = []
    for mask in range(32):
        file = tmp / str(mask)
        store = Archive(file, "A")
        for n, item in enumerate(training):
            seen = bool(mask & (1 << n))
            assert ingest(store, ("A",), seen, item) == ("recorded" if seen else "ignored")
        store = Archive(file, "A")
        assert len(store.rows()) == mask.bit_count() and assign(store, "A", .058, False) is None
        try:
            result = assign(store, "A", .058, True)["mode"]
        except ValueError as exc:
            result = str(exc)
        masks.append(result)
    assert masks == ["none"] + ["incomplete history"]*30 + ["history"]
    path = tmp / "types"
    archive = Archive(path, "A")
    for row in training:
        assert ingest(archive, ("A",), True, row) == "recorded"
    prior = assign(archive, "A", .058, True)
    for item in pair:
        # Previously computed candidate only. Never derive actions.
        assert archive.handle(item["observation"], True, lambda _: item["inference"]) == "recorded"
    archive = Archive(path, "A")
    before = archive.rows()
    assert len(before) == 7
    try:
        combined = assign(archive, "A", .058, True)
        mixed = "same" if combined == prior else "changed"
    except (KeyError,ValueError) as exc:
        mixed = type(exc).__name__ + "/" + str(exc)
    assert before == archive.rows()
    assert assign(archive, "A", .058, False) is None
    # The same owner with a separate store for each type is a positive control.
    control = Archive(tmp / "31", "A")
    assert assign(control, "A", .058, True) == prior
    late = Archive(tmp / "attention", "A")
    e = training[0]
    first = ingest(late, ("A",), False, e)
    assert not late.rows()
    late = Archive(tmp / "attention", "A")
    retry = ingest(late, ("A",), True, e)
    again = ingest(late, ("A",), True, e)
    assert len(late.rows()) == 1
    return dict(subsets=masks, single=prior["mode"], mixed=mixed, rows_after=len(before),
                retry_changed_attention=[first, retry, again], without_task=None)

def comparison(fixed):
    rows = fixed["groups"]["same"]["pairs"]
    primary = [r for r in rows if r["total_mm"] in (.054,.064,.071)]
    extra = [r for r in rows if r not in primary]
    def summary(rr):
        return {k:fmean(r[k+"_uN"] for r in rr) for k in ("frozen","fitted")}
    assert len(primary)==3 and len(extra)==2
    return dict(original_three=summary(primary), additional_two=summary(extra),
                all_five=summary(rows), transfer_three=summary(fixed["groups"]["transfer"]["pairs"]))

def run():
    load = lambda name: json.loads((HERE.parent/"20261229-experience"/name).read_bytes())
    training = [dict(trial=str(n), valid=True, index=dict(mm=d,uN=d*300),
                     middle=dict(mm=d,uN=d*500)) for n,d in enumerate([.01,.02,.03,.04,.05])]
    pair = [dict(observation=dict(observed_by="A", source="world", trusted=True, event_id=f"E{i}"),
                 inference=dict(kind="synthetic")) for i in range(2)]
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        return dict(kind="offline_diagnostic", not_a_frequency_estimate=True,
                    order=ordering(load("results.json"),tmp), archive=archives(tmp, training, pair),
                    fixed_post_hoc_uN=comparison(load("fixed.json")))

if __name__ == "__main__":
    if not __debug__:
        raise ValueError("enable assertions")
    print(json.dumps(run(),sort_keys=True,indent=2))
