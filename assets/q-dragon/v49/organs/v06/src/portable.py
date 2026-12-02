"""Build a portable Blender download, preserving relative libraries and model hashes."""
from argparse import ArgumentParser
from pathlib import Path
import hashlib
import json
import posixpath
import re
import zipfile

V06=Path(__file__).resolve().parents[1]
ROOT=V06.parent
MODEL=V06/"systems/GPT_Dragon_Q_v49_SkinContainment_v06.blend"
OPEN="""# Q 型龍娘 v49｜內皮與器官總裝 v06

請先解壓縮整包，保留 v01 到 v06 的相對位置，在 Blender 5.2.3 開啟下列檔案。

`v06/systems/GPT_Dragon_Q_v49_SkinContainment_v06.blend`

104 件單體仍可分別開啟。`v05/systems/` 另含十個分系統、僅器官的總裝及上一版角色總裝。骨架內皮與局部壓放請開啟上方的 v06。要播放站姿下的左腎、心臟、肝臟壓放或蹲下轉身，可在總裝的文字編輯器選「Q49 | 播放內皮試驗.py」。要播放骨盆前傾與左腎同時受壓，在文字編輯器開啟附帶的 `v06/src/bend_pressure.py`，按 Alt+P，回到第 1 格播放。

[模型與驗證說明](v06/README.md) · [獨立部件索引](v05/Components.md) · [原始資料與署名](v01/ATTRIBUTION.md) · [完整專案及重測程式](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/tree/main/assets/q-dragon/v49/organs/v06)
"""

def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(path.read_text())


def check_document_links(archive):
    names = set(archive.namelist())
    directories = {str(p) for name in names for p in Path(name).parents}
    for name in sorted(names):
        if not name.endswith(".md"):
            continue
        for link in re.findall(r"\]\(([^)]+)\)", archive.read(name).decode()):
            if "://" in link or link.startswith("#"):
                continue
            path = posixpath.normpath(posixpath.join(posixpath.dirname(name), link.split("#")[0]))
            assert path in names or path in directories, (name, link)


def package(output, extract=None, manifest=None):
    inventory = read_json(ROOT / "v05/qa/inventory.json")
    hashes = {row["model"]: row["sha256"] for row in inventory.values()}
    character = "v01/systems/GPT_Dragon_Q_v49_With_Organs_v01.blend"
    hashes[character] = sha256((ROOT / character).read_bytes())
    assert len(hashes) == 105
    readback = V06 / "qa/portable_readback.json"
    if readback.exists():
        assert read_json(readback)["libraries"] == hashes

    main_path = MODEL.relative_to(ROOT).as_posix()
    hashes[main_path] = read_json(V06 / "qa/acceptance.json")["model_sha256"]
    previous_systems = read_json(ROOT / "v05/qa/systems.json")
    assert len(previous_systems) == 12
    previous_audit = V06 / "qa/portable_systems.json"
    measured_systems = read_json(previous_audit) if previous_audit.is_file() else {}
    for name in previous_systems:
        relative = "v05/systems/" + name
        hashes[relative] = (measured_systems[name]["sha256"] if measured_systems
                            else sha256((ROOT / relative).read_bytes()))

    documents = ["v01/ATTRIBUTION.md", "v01/src/component_geometry.json", "v04/Sources.md",
                 "v05/Components.md", "v05/README.md", "v05/views/Tissue_Multiview_v05.pdf",
                 "v05/views/Tissue_Overview_v05.png", "v06/README.md", "v06/src/demo.py",
                 "v06/src/bend_pressure.py"]
    files = {name: ROOT / name for name in [*hashes, *documents]}
    files["credits/v48_ATTRIBUTION.md"] = ROOT.parents[1] / "v48/ATTRIBUTION.md"
    for pattern in ("v05/qa/*.json", "v06/qa/*.json", "v06/views/*.png", "v06/views/*.mp4"):
        for path in ROOT.glob(pattern):
            files[path.relative_to(ROOT).as_posix()] = path

    output.parent.mkdir(exist_ok=True, parents=True)
    temp = output.with_suffix(".part")
    index = []
    with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
        for name, path in sorted(files.items()):
            data = path.read_bytes()
            if name in hashes:
                assert sha256(data) == hashes[name], name
            archive.writestr(name, data)
            if manifest:
                header = b"blob " + str(len(data)).encode() + b"\0"
                git_id = hashlib.sha1(header + data).hexdigest()
                index.append({"path": name, "mode": "100644", "type": "blob", "sha": git_id})
        archive.writestr("README.md", OPEN)

    with zipfile.ZipFile(temp) as archive:
        assert archive.testzip() is None
        assert sum(n.endswith(".blend") for n in archive.namelist()) == len(hashes) == 118
        for name, expected in hashes.items():
            assert sha256(archive.read(name)) == expected, name
        check_document_links(archive)
        if extract:
            archive.extractall(extract)
    temp.replace(output)
    if manifest:
        manifest.write_text(json.dumps({"tree": index, "readme": OPEN}, ensure_ascii=False))
    print("ZIP", output.stat().st_size, sha256(output.read_bytes()), flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--extract", type=Path)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    package(args.output, args.extract, args.manifest)
