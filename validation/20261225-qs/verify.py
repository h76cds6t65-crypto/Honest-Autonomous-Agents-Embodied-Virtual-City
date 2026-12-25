# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Check the published aggregates only. No access to private assets required."""
from copy import deepcopy
import json
from pathlib import Path


def require(test, field):
    if not test:
        raise ValueError(field)


def verify(data):
    require(data["garment"] == "FAIL" and data["model_approval"] is False
            and data["agent_activation"] is False, "acceptance")
    a = data["privately_preserved"]
    require((a["archives"], a["members"], a["volumes"]) == (5, 343, 128), "intake")
    require(a["paired_opens"] == (a["principal_projects"] + a["intermediate_projects"])
            * len(a["engines"]) == 14 and a["loads"] == 28, "loads")
    require(data["sample_frames"] == [1, 12, 18, 24, 30, 36, 42, 48], "frames")
    q, s = data["Q"], data["S"]
    require(len(q) == 2 and len(s) == 3, "roles")
    for key, expected in [("claude-q-v53", 8), ("deepseek-q-v52", 9)]:
        tests = q[key]["pose_new_points_and_max_mm"]
        require(len(tests) == 19 and sum(x[0] > 0 for x in tests.values())
                == q[key]["affected"] == expected, "pose coverage")
        for count, depth in tests.values():
            require(type(count) is int and count >= 0 and 0 <= depth <= 30
                    and (count == 0) == (depth == 0), "depth")
    for block in s.values():
        require(block["frames"] == 48 and block["sliders"] == 20
                and block["reset_error_mm"] == 0, "S controls")
        pairs = block["on_samples"]
        for name in ("off48", "reported_on48", "reported_off48"):
            require(pairs.keys() == block[name].keys(), "metric mismatch")
        for row in pairs.values():
            require(len(row) == 8 and all(type(v) is int and v >= 0 for v in row), "count")
    whale = s["deepseek-s-v1"]
    require(whale["on_samples"] == whale["repeat_on_samples"]
            and len(whale["on_samples"]) == 7, "local repeat")
    require(whale["on_samples"]["navy skirt x petticoat"] == [0,0,0,0,54,70,79,119]
            and whale["reported_on48"]["navy skirt x petticoat"] == 0, "whale skirt")
    require(s["claude-s-v1"]["on_samples"]["overskirt x petticoat"] ==
            [0,0,0,0,0,209,219,359], "late crossings")
    require(s["gpt-s-v6"]["on_samples"]["tail frill x tail"] ==
            [0,0,201,424,424,424,424,424], "separate tail frill")
    ctrl = data["method_control_20261225"]
    require(ctrl["object"] == s["claude-s-v1"]["off48"] and
            ctrl["polygon"] == s["claude-s-v1"]["reported_off48"] and
            ctrl["object"]["hair x body"] - ctrl["polygon"]["hair x body"] == 2,
            "query method control")


def main():
    data = json.loads(Path(__file__).with_name("results.json").read_text(encoding="utf-8"))
    verify(data)
    changes = [
        (["model_approval"], True),
        (["sample_frames", 3], 25),
        (["Q","claude-q-v53","affected"], 0),
        (["S","deepseek-s-v1","repeat_on_samples","navy skirt x petticoat",7], 0),
        (["S","claude-s-v1","on_samples","overskirt x petticoat",7], 0),
        (["S","gpt-s-v6","on_samples","tail frill x tail",7], 0),
        (["method_control_20261225","polygon","hair x body"], 1127),
    ]
    for path, value in changes:
        candidate = deepcopy(data)
        node = candidate
        for part in path[:-1]:
            node = node[part]
        node[path[-1]] = value
        try:
            verify(candidate)
        except ValueError:
            continue
        raise RuntimeError("Missed negative control " + str(path))
    print("PASS | published aggregates and 7 negative controls | garment acceptance FAIL")


if __name__ == "__main__":
    main()
