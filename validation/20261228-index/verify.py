# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Verify the reported scope and arithmetic. Does not require or reconstruct a private mesh."""
import json
from copy import deepcopy
from pathlib import Path

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def check(data):
    d, f, c = (data[k] for k in ("desk", "frame25", "cup"))
    t = data["contact_tolerance_mm"]
    require(t == .01 and data["fps"] == 30, "measurement definition")
    require(data["geometry"] == "PASS_WITH_SCOPE" and data["evidence"] == "VERIFIED_OFFLINE", "evidence")
    require(not data["phase_one_complete"] and not data["adopted"], "adoption")
    require(data["physical_grasp"] == data["continuous_collision"] == "NOT_RUN", "scope")
    require(data["added_deform_bones"] == 14 and d["matched_frames"] == 141 and d["arm_control_frames"] == 49, "coverage")
    expected = [[[64+i*12,67+i*12],[124,127]] for i in range(5)]
    expected[0].insert(0,[18,32])
    require(d["tip_spans"] == expected and d["palm_spans"] == [[11,39],[59,131]], "contact schedule")
    a,b,e = d["index_min_mm_at_11_25_39"]
    require(a>t and 0<=b<=t and e>t and abs(a-e)<.01 and d["control_index_min_mm_at_25"]>t, "tap")
    require(0<=d["index_slide_vertex_mm"][0]<=d["index_slide_vertex_mm"][1]<=t, "slide heights")
    require(abs(d["index_slide_mm"]-40)<.01 and min(d["index_slide_triangle_mm2"])>0, "slide")
    require(len(d["distal_min_contact_triangle_mm2"])==5 and min(d["distal_min_contact_triangle_mm2"])>0, "whole faces")
    require(len(d["wide_others_max_mm_first49"])==4 and all(0<=x<.01 for x in d["wide_others_max_mm_first49"]), "coupling")
    require(all(0<=d[k]<.01 for k in ("inactive_distal_max_mm","four_other_max_mm_first49","index_return_error_f39_mm","palm_label_max_mm_first49")), "drift")
    require(d["wrist_head_max_mm"]==d["palm_patch_max_mm"]==0, "support")
    require(d["palm_label_max_mm"]>2.6 and d["max_above_tolerance_in_thumb_zone"]==501 and d["palm_label_count"]==3678, "retain palm overlap")
    require(d["hand_local_self_pairs"]==[1760,1770] and d["baseline_local_self_pairs"]==[1762,1768], "retain hand failures")
    require(d["surface_labels"]==[8,8,8,10,10], "retain original labels")
    require(d["body_slab_triangles"]==d["inter_distal_pairs"]==d["hand_cup_pairs"]==0, "desk crossings")
    require(f["avatar_meshes"]==82 and f["slab_triangles"]==0 and f["matched_sleeve_counts"]==44, "scene sample")
    require(f["clothing"]=="FAIL" and f["counts"]==dict(body=212, self=47670, between=5968), "sleeve failures")
    require(c["frames"]==29 and c["matched_mesh_samples"]==29*5 and c["thumb_near"]==[[11,19]], "handle coverage")
    a,b,e = c["thumb_gap_mm_at_1_15_29"]
    require(a==e and a>t and 0<=b<=t and len(c["other_fingers_min_mm"])==4 and min(c["other_fingers_min_mm"])>49, "one sided only")
    require(c["body_slab_triangles"]==c["hand_cup_pairs"]==0 and c["handle_boundary_edges"]==20, "handle boundary")
    require(10<c["travel_mm"]<11 and c["excess_travel_mm"]==15 and c["excess_crossings"]==162, "overtravel control")

if __name__ == "__main__":
    actual=json.loads(Path(__file__).with_name("results.json").read_text())
    check(actual)
    cases=[("desk","tip_spans",[]), ("desk","index_slide_vertex_mm",[-.001,.001]),
           ("desk","four_other_max_mm_first49",1), ("desk","palm_label_max_mm",0),
           ("frame25","clothing","PASS"), ("cup","other_fingers_min_mm",[0]*4),
           ("cup","excess_crossings",0), ("cup","matched_mesh_samples",144)]
    for group,key,bad in cases:
        fixture=deepcopy(actual)
        fixture[group][key]=bad
        try:
            check(fixture)
        except ValueError:
            continue
        raise AssertionError(key)
    print("PASS | public summary and 8 mutation controls only | clothing FAIL | no physical grasp")
