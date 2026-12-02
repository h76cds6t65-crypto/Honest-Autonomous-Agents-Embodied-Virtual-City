"""Open the portable assembly after extracting it into a new root and evaluate its native models."""
import hashlib,json,sys
from pathlib import Path
import bpy
def readback(model,target):
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False)
    scene=bpy.context.scene;root=model.parents[2]
    organs={o['component_id']:o for o in scene.objects if 'component_id' in o}
    assert len(organs)==104
    for ob in organs.values():ob.hide_set(False)
    wall=scene.objects['Q49 | Inner skin'];wall.hide_set(False)
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    sizes={}
    for k,obj in sorted(organs.items()):
        ev=obj.evaluated_get(dg);m=ev.to_mesh();sizes[k]=[len(m.vertices),len(m.polygons)];ev.to_mesh_clear()
        assert min(sizes[k])>0,k
    ev=wall.evaluated_get(dg);m=ev.to_mesh();wall_size=len(m.vertices);ev.to_mesh_clear();assert wall_size>80000
    files={}
    for lib in bpy.data.libraries:
        p=Path(bpy.path.abspath(lib.filepath,library=lib.parent)).resolve()
        assert p.is_relative_to(root) and lib.filepath.startswith('//') and p.exists() and not lib.is_missing
        files[p.relative_to(root).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    assert len(files)==105
    images=[]
    for image in bpy.data.images:
        if image.source not in ('FILE','TILED','SEQUENCE','MOVIE'):continue
        p=Path(bpy.path.abspath(image.filepath,library=image.library))
        images.append(dict(name=image.name,packed=bool(image.packed_files),available=bool(image.packed_files) or p.is_file()))
    actions=sorted(a.name for a in bpy.data.actions if a.name.startswith(('Q49 pressure |','Q49 skeleton |')))
    assert len(actions)==4 and bpy.data.texts.get('Q49 | 播放內皮試驗.py')
    example=bpy.data.texts['Q49 | 播放內皮試驗.py'].as_string()
    assert example.strip()==(Path(__file__).resolve().parent/'demo.py').read_text().strip()
    assert abs(scene['q49_skin_target_mm']-2)<1e-5 and abs(scene['q49_voxel_mm']-1.5)<1e-5
    result=dict(demo_script_sha256=hashlib.sha256(example.encode()).hexdigest(),blender=bpy.app.version_string,model=model.name,model_sha256=hashlib.sha256(model.read_bytes()).hexdigest(),
                wall_vertices=wall_size,libraries=files,images=images,actions=actions,components=sizes)
    target.write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n')
    print('READBACK',len(files),len(sizes),wall_size,[(i['name'],i['available']) for i in images],flush=True)


def read_systems(root, target):
    inventory = json.loads((root / "v05/qa/inventory.json").read_text())
    expected = json.loads((root / "v05/qa/systems.json").read_text())
    models = {row["model"]: key for key, row in inventory.items()}
    reports = {}
    for name, record in sorted(expected.items()):
        path = root / "v05/systems" / name
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
        loaded = set()
        for link in bpy.data.libraries:
            file = Path(bpy.path.abspath(link.filepath, library=link.parent)).resolve()
            assert link.filepath.startswith("//") and file.is_relative_to(root), (name, link.filepath)
            assert file.is_file() and not link.is_missing, (name, file)
            key = models.get(file.relative_to(root).as_posix())
            if key:
                loaded.add(key)
        assert loaded == set(record["ids"]), (name, loaded.symmetric_difference(record["ids"]))
        reports[name] = {"components": len(loaded), "libraries": len(bpy.data.libraries),
                         "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    assert len(reports) == 12
    target.write_text(json.dumps(reports, indent=2) + "\n")
    print("Read back twelve v05 assemblies", flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    if args[0] == "--systems":
        read_systems(Path(args[1]).resolve(), Path(args[2]).resolve())
    else:
        readback(Path(args[0]).resolve(), Path(args[1]).resolve())
