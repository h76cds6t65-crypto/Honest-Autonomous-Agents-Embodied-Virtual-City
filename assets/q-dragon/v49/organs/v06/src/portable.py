"""Build a portable Blender download, preserving relative libraries and model hashes."""
from argparse import ArgumentParser
from pathlib import Path
import hashlib
import json
import zipfile

V06=Path(__file__).resolve().parents[1]
ROOT=V06.parent
MODEL=V06/"systems/GPT_Dragon_Q_v49_SkinContainment_v06.blend"
OPEN="""# Q 型龍娘 v49｜內皮與器官總裝 v06

請先解壓縮整包，保留 v01 到 v06 的相對位置，在 Blender 5.2.3 開啟下列檔案。

`v06/systems/GPT_Dragon_Q_v49_SkinContainment_v06.blend`

104 件單體仍可分別開啟。要播放站姿下的左腎、心臟、肝臟壓放或蹲下轉身，可在總裝的文字編輯器選「Q49 | 播放內皮試驗.py」。要播放骨盆前傾與左腎同時受壓，在文字編輯器開啟附帶的 `v06/src/bend_pressure.py`，按 Alt+P，回到第 1 格播放。

[模型與驗證說明](v06/README.md) · [獨立部件索引](v05/Components.md) · [原始資料與署名](v01/ATTRIBUTION.md) · [完整專案及重測程式](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/tree/main/assets/q-dragon/v49/organs/v06)
"""

def digest(data):return hashlib.sha256(data).hexdigest()

def package(output,extract=None,manifest=None):
    rows=json.loads((ROOT/"v05/qa/inventory.json").read_text())
    libs={row["model"]:row["sha256"] for row in rows.values()}
    character="v01/systems/GPT_Dragon_Q_v49_With_Organs_v01.blend"
    libs[character]=digest((ROOT/character).read_bytes())
    assert len(libs)==105
    audit=V06/"qa/portable_readback.json"
    if audit.exists():assert json.loads(audit.read_text())["libraries"]==libs
    release=json.loads((V06/"qa/acceptance.json").read_text())
    assert digest(MODEL.read_bytes())==release["model_sha256"]
    extras=["v01/ATTRIBUTION.md","v01/src/component_geometry.json","v04/Sources.md","v05/Components.md","v05/README.md","v05/qa/inventory.json","v06/README.md","v06/src/demo.py","v06/src/bend_pressure.py"]
    files={name:ROOT/name for name in [*libs,*extras]}
    files[MODEL.relative_to(ROOT).as_posix()]=MODEL
    for directory,patterns in [(V06/"views",["*.png","*.mp4"]),(V06/"qa",["*.json"])]:
        for pattern in patterns:
            for path in directory.glob(pattern):files[path.relative_to(ROOT).as_posix()]=path
    files["credits/v48_ATTRIBUTION.md"]=ROOT.parents[1]/"v48/ATTRIBUTION.md"
    output.parent.mkdir(exist_ok=True,parents=True)
    temp=output.with_suffix(".part")
    index=[]
    with zipfile.ZipFile(temp,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
        for name,path in sorted(files.items()):
            data=path.read_bytes()
            if name in libs:assert digest(data)==libs[name],name
            archive.writestr(name,data)
            if manifest:
                h=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
                index.append(dict(path=name,mode="100644",type="blob",sha=h))
        archive.writestr("README.md",OPEN)
    with zipfile.ZipFile(temp) as archive:
        assert archive.testzip() is None
        assert sum(n.endswith(".blend") for n in archive.namelist())==106
        for name,h in libs.items():assert digest(archive.read(name))==h,name
        if extract:archive.extractall(extract)
    temp.replace(output)
    if manifest:
        manifest.write_text(json.dumps({"tree":index,"readme":OPEN},ensure_ascii=False))
    print("ZIP",output.stat().st_size,digest(output.read_bytes()),flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--extract",type=Path);p.add_argument("--manifest",type=Path)
    args=p.parse_args();package(args.output,args.extract,args.manifest)
