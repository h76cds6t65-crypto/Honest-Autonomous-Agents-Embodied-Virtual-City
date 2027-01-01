# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Public synthetic checks and summary accounting. No access to the private trial data."""
from pathlib import Path
import sys, json
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import probe
from source_check import Context, VISION, TRAVEL, Packet, Observation, DT
from travel_check import screen, ticks, COUNT


def example(motion, common_error, roller_error, distinct=True):
    ctx = Context("check", "A", "red1", 2, 7, 200, 20)
    end = (ctx.window + 1) * DT

    def channel(route, t, value, error):
        return Packet(ctx.book, ctx.version, Observation(
            ctx.subject(), route, 1, t, t, (value,), error_abs=(error,), arrival_kind="simulated"))

    apparent = motion + common_error
    hand = channel(TRAVEL, end, apparent, 0.5)
    sight = channel(VISION, end + DT, 200 + apparent, 0.5)
    roller = channel(COUNT, end, ticks(motion + roller_error), 0)
    result = screen(ctx, probe.rumours(200), hand, sight, roller,
                    clock=end + DT, can_view=True, can_read=True, distinct=distinct)
    return result, (ctx, hand, sight, roller)


if __name__ == "__main__":
    # All three report a short movement. An unreported common error is indistinguishable.
    first, readings = example(14, 0, 0)
    biased, same = example(20, -6, -6)
    assert first == biased and readings == same and first.proposal == 6
    assert not first.confirmed
    assert example(20, -6, 0)[0].reason == "disagree"
    assert example(14, 0, 0, None)[0].proposal is None
    assert example(20, -6, -6, False)[0].proposal is None
    report = json.loads((here / "results.json").read_bytes())
    assert probe.check_rejections(*readings) == report["denial_types"]
    assert json.loads(json.dumps(probe.controls())) == report["unit"]
    arms = report["arms"]
    assert len(arms) == 9 and sum(row["n"] for row in arms.values()) == 714
    for name, row in arms.items():
        assert sum(row["reasons"].values()) == row["n"] == row["paid"]
        assert 0 <= row["moves"] <= row["offers"] <= row["n"]
        assert row["inside"] - row["original_inside"] + row["newly_outside"] <= row["moves"]
    assert arms["clean"]["inside"] == 79 and arms["clean"]["n"] == 82
    assert arms["changed_motion"]["inside"] == 56
    assert arms["shared_offset"]["reasons"] == {"disagree": 79}
    assert arms["all_offset"]["newly_outside"] == 53
    print("PASS | synthetic examples, 20 refusals and summary. Known common error reproduced.")
