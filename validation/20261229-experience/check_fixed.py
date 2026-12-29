# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Recompute the post hoc comparison from the published per-trial outcomes."""
import json
from pathlib import Path
from statistics import fmean

def verify(main, extra):
    assert extra["post_hoc"] is True and extra["frozen_per_mille"] == 609
    solves = extra["additional_solves"]
    assert len(solves) == 6
    fixed = {}
    for row in solves:
        assert row["mode"] == "frozen" and row["per_mille"] == 609
        assert row["peak_final48_uN"] == 0
        group = row["trial"][:-1]
        fixed[group, row["total_mm"]] = row
    assert len(fixed) == 6
    for group, key in (("same", "held"), ("transfer", "transfer")):
        source = list(main["press"][key]["trials"])
        expected = [.054, .064, .071]
        if group == "same":
            source.extend(main["link"]["unique"].values())
            expected = [.054, .058, .064, .069, .071]
        history = sorted((s for s in source if s["mode"] == "history"), key=lambda s: s["total_mm"])
        assert [s["total_mm"] for s in history] == expected
        pairs = []
        for record in history:
            d = record["total_mm"]
            ratio = record["per_mille"]
            control = record if ratio == 609 else fixed.pop((group, d))
            pair = {"fitted_per_mille": ratio, "total_mm": d}
            for name, item in (("fitted", record), ("frozen", control)):
                x, y = item["actual_uN"]
                pair[name + "_uN"] = abs(x - y)
                pair[name + "_work_nJ"] = item["positive_work_nJ"]
            pairs.append(pair)
        means = {name: fmean(r[name] for r in pairs) for name in pairs[0]
                 if name.endswith(("_uN", "_nJ"))}
        assert extra["groups"][group] == {"means": means, "pairs": pairs}
    assert not fixed

if __name__ == "__main__":
    if not __debug__:
        raise ValueError("enable assertions")
    here = Path(__file__).resolve().parent
    verify(*(json.loads((here / f).read_bytes()) for f in ("results.json", "fixed.json")))
    print("PASS_WITH_SCOPE | 8 paired outcomes, 6 additional solves, 2 reused")
