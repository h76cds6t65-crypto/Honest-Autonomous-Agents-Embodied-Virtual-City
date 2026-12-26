# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Compare archived counts. No scene, model execution or network access."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from verify import require, verify


def check(base, extra):
    verify(base)
    require(base["Q"].keys() == extra["Q"].keys() and
            base["S"].keys() == extra["S"].keys(), "models")
    total = shared = 0
    expected = {"sit_95": 440, "sit_100": 950, "knee_bend_120": 682,
                "sit_one_leg": 69, "sit_one_leg_R": 68}
    for key, details in extra["Q"].items():
        poses = base["Q"][key]["pose_new_points_and_max_mm"]
        parts = details["bloomers_points_and_max_mm"]
        require(details["matching_poses"] == len(poses) == 19, "pose count")
        require(parts == {p: [n, 1.3] for p, n in expected.items()}, "shared piece")
        for p, (points, depth) in parts.items():
            require(points <= poses[p][0] and depth <= poses[p][1], "piece exceeds pose")
        n = sum(v[0] for v in poses.values())
        require(n == details["total_point_poses"], "pose total")
        total += n
        shared += sum(v[0] for v in parts.values())
    require((shared, total) == (4418, 4899), "Q totals")

    delivered = common = absent = added = 0
    different = {"on": 0, "off": 0}
    for key, details in extra["S"].items():
        test = base["S"][key]
        for mode in different:
            reference = test["reported_" + mode + "48"]
            observed = ({k: v[-1] for k, v in test["on_samples"].items()}
                        if mode == "on" else test["off48"])
            missing = {k for k, v in reference.items() if v is None}
            require(missing == ({"tail frill x tail"} if key == "gpt-s-v6" else set()),
                    "unreported value must remain null")
            overlap = set(reference) - missing
            require(len(overlap) == details["overlap"] and
                    len(missing) == details["only_probe"], "S scope")
            changed = {k: [reference[k], observed[k]] for k in overlap
                       if reference[k] != observed[k]}
            require(changed == details["different_" + mode], "S mismatch table")
            different[mode] += len(changed)
        require(details["reported_pairs"] == details["only_delivery"] + len(overlap)
                and details["only_delivery"] >= 0, "coverage")
        delivered += details["reported_pairs"]
        common += details["overlap"]
        absent += details["only_delivery"]
        added += details["only_probe"]
    require((delivered, common, absent, added) == (46, 18, 28, 1), "S totals")
    require(different == {"on": 3, "off": 1}, "S deltas")
    return shared, total, common, delivered, different


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    raw = (root / "results.json").read_bytes()
    base = json.loads(raw)
    extra = json.loads((root / "recheck.json").read_bytes())
    require(sha256(raw).hexdigest() == extra["results_sha256"], "base hash")
    shared, total, common, delivered, diff = check(base, extra)
    for path, value in [
        (["Q", "claude-q-v53", "bloomers_points_and_max_mm", "sit_100", 0], 0),
        (["S", "deepseek-s-v1", "different_on", "ribbon x small bows", 0], 196),
        (["S", "claude-s-v1", "only_delivery"], 6),
        (["S", "gpt-s-v6", "only_probe"], 0)
    ]:
        bad = deepcopy(extra)
        cursor = bad
        for part in path[:-1]:
            cursor = cursor[part]
        cursor[path[-1]] = value
        try:
            check(base, bad)
        except ValueError:
            continue
        raise RuntimeError("accepted mutated data " + str(path))
    print(f"PASS | Q shared {shared}/{total} | S common {common}/{delivered}"
          f" | differences {diff} | 4 negative controls | garment FAIL")
