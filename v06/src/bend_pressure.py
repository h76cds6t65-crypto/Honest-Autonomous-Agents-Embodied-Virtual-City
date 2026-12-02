"""Replay left-kidney compression during a forward bend in Blender, with an optional pelvic tilt."""
from pathlib import Path
import hashlib
import json
import math
import sys
import bpy
from mathutils import Vector

PROBE = "Q49 | Local pressure probe"
MOUNT = "Mount_C01"
FOLLOW = "Q49 | Follow kidney attachment during pressure"

def play_bending_trial(scene, pelvic_tilt=True):
    probe=scene.objects[PROBE]
    if previous:=probe.constraints.get(FOLLOW):
        probe.constraints.remove(previous)
    namespace={"__name__":"q49_embedded_demo"}
    text=bpy.data.texts["Q49 | 播放內皮試驗.py"].as_string()
    exec(compile(text,"Q49 embedded demo","exec"),namespace)
    namespace["play"](scene,"C01")
    mount=scene.objects[MOUNT]
    reference=mount.matrix_world.copy()
    before=probe.matrix_world.translation.copy()
    follow=probe.constraints.new(type="CHILD_OF")
    follow.name=FOLLOW
    follow.target=mount
    follow.inverse_matrix=reference.inverted()
    rig=scene.objects["RIG Dragon Q"]
    animation=rig.animation_data_create()
    title="Q49 | Forward bend and kidney pressure"+(" with pelvic tilt" if pelvic_tilt else "")
    if existing:=bpy.data.actions.get(title):
        animation.action=existing
        if existing.slots:
            animation.action_slot=existing.slots[0]
    else:
        angles=[("pelvis",8 if pelvic_tilt else 0),("spine.01",12),("spine.02",8)]
        for frame,fraction in [(1,0),(6,1),(17,1),(32,0),(40,0)]:
            for name,degrees in angles:
                bone=rig.pose.bones[name]
                bone.rotation_mode="XYZ"
                bone.rotation_euler=(math.radians(degrees*fraction),0,0)
                bone.keyframe_insert(data_path="rotation_euler",frame=frame,group=name)
        animation.action.name=title
    scene.frame_set(1)
    bpy.context.view_layer.update()
    assert (probe.matrix_world.translation-before).length<1e-5
    return reference

def measure_trial(folder,tilt):
    import numpy as np
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from verify import MODEL,WALL,mesh,measure,islands,bvh
    folder.mkdir(parents=True,exist_ok=True)
    frames=folder/"frames"
    if tilt:frames.mkdir(exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(MODEL),load_ui=False)
    sc=bpy.context.scene
    for ob in sc.objects:
        if ob.get("component_id")=="C01":kidney=ob
        elif ob.get("component_id"):ob.hide_viewport=True
    wall=sc.objects[WALL];mount=sc.objects[MOUNT];rig=sc.objects["RIG Dragon Q"]
    kidney.hide_set(False);wall.hide_set(False)
    reference=play_bending_trial(sc,tilt)
    dg=bpy.context.evaluated_depsgraph_get()
    state=[];last_hash=None
    for frame in range(1,41):
        sc.frame_set(frame)
        v,f,raw=mesh(kidney,dg,True)
        if frame==1:
            reps=islands(len(v),f)
            center=raw.mean(axis=0)
        sv,sf,_=mesh(wall,dg)
        signature=hashlib.blake2s(sv.tobytes()+sf.tobytes()).digest()
        if signature!=last_hash:
            tri=sv[sf];shell=sv,sf,bvh(sv,sf),tri.min(axis=1),tri.max(axis=1)
            last_hash=signature
        axis=np.asarray((mount.matrix_world.to_3x3()@reference.to_3x3().inverted()@Vector((0,1,0))).normalized())
        delta=np.linalg.norm(v-raw,axis=1)*1000
        bones={name:math.degrees(rig.pose.bones[name].rotation_euler.x) for name in ("pelvis","spine.01","spine.02")}
        row=dict(frame=frame,angles_deg=bones,
            raw_centroid_travel_mm=float(np.linalg.norm(raw.mean(axis=0)-center)*1000),
            max_mm=float(delta.max()),span_shortening_mm=float((np.ptp(raw@axis)-np.ptp(v@axis))*1000),
            probe_world_m=list(sc.objects[PROBE].matrix_world.translation))
        row.update(measure(v,f,shell,reps))
        if frame==10:row["bypassed"]=measure(raw,f,shell,reps)
        if tilt:
            registration=np.asarray(reference@mount.matrix_world.inverted())
            np.savez(frames/f"{frame:02}.npz",skin=sv.astype("f"),sf=sf,world=v.astype("f"),
                aligned=(v@registration[:3,:3].T+registration[:3,3]).astype("f"),
                delta=delta.astype("f"),f=f)
        state.append(row)
        if frame in (1,6,10,12,17,32,40):
            print("BEND",frame,round(row["max_mm"],6),round(row["raw_centroid_travel_mm"],6),
                  row["pairs"],row["outside_islands"],row.get("bypassed"),flush=True)
    held,first,last=state[9],state[11],state[-1]
    assert len(state)==40 and all(r["pairs"]==r["outside_islands"]==0 for r in state)
    assert held["bypassed"]["pairs"]>0 and held["max_mm"]>first["max_mm"]>last["max_mm"] and last["max_mm"]<.02
    assert held["span_shortening_mm"]>0 and abs(held["angles_deg"]["spine.01"]-12)<.001 and abs(first["angles_deg"]["spine.02"]-8)<.001
    assert abs(held["angles_deg"]["pelvis"]-(8 if tilt else 0))<.001
    assert (held["raw_centroid_travel_mm"]>.5 if tilt else held["raw_centroid_travel_mm"]<.001)
    result=dict(model_sha256=hashlib.sha256(MODEL.read_bytes()).hexdigest(),pelvic_tilt=tilt,frames=state)
    target=folder/"result.json"
    tmp=target.with_suffix(".partial");tmp.write_text(json.dumps(result,indent=1)+"\n");tmp.replace(target)
if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    if len(args)==3 and args[0]=="measure":
        measure_trial(Path(args[2]).resolve(),args[1]=="moving")
    else:
        play_bending_trial(bpy.context.scene)
