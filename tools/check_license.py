# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Offline checks for the project license, legacy copies and component notices."""
import argparse
import hashlib
import json
from pathlib import Path

SOURCE = "https://github.com/the-shop/mitnc/blob/8dea197056e82416279401cd7223d6ff8ad0f198/LICENSE"
UPSTREAM = "0949c23956044756098dd944286457dcaceb2d894a81a5b9e5705468c3a9b35b"
FROZEN = "2090f6c6012b88de074e5c60de0a0fcd54bccae4b6250be747ebe0e90c9dfb71"
NOTICE = "Copyright (c) 2026 Anonymous human originator of 自成之境".encode()
IDENTIFIER = "LicenseRef-MITNC-1.1"
OLD = "LicenseRef-MITNC-1.0"
OLD_PATH = "LICENSES/LicenseRef-MITNC-1.0.txt"
INDEX = "rights/legacy-1.0.json"
INDEX_SHA = "318ea8d5df3362985aa656217cb849bb1d679423a09c672fee1e22939c997875"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_text(data, expected=UPSTREAM):
    require(data.count(NOTICE) == 1, "copyright notice")
    template = data.replace(NOTICE, b"Copyright (c) 2026 The Shop", 1)
    require(sha(template) == expected, "upstream mismatch")


def check_sources(root, previous, full):
    raw = (root / INDEX).read_bytes()
    require(previous["source_index"] == INDEX and
            sha(raw) == previous["source_index_sha256"] == INDEX_SHA, "legacy index")
    index = json.loads(raw)
    require(index["identifier"] == OLD and index["license"] == OLD_PATH and
            index["revision"] == previous["revision"], "legacy scope")
    files = index["sha256"]
    verified = 0
    for directory in ("research", "validation", "tools"):
        for path in (root / directory).rglob("*"):
            if path.suffix not in {".py", ".mjs", ".sh", ".c", ".cpp"} or not path.is_file():
                continue
            name = path.relative_to(root).as_posix()
            data = path.read_bytes()
            if sha(data) == files.get(name):
                verified += 1
                continue
            # The old header is only valid for the unchanged, indexed copies.
            for line in data.splitlines():
                if line.lstrip().startswith((b"#", b"//", b"/*", b"*")) and b"SPDX-License-Identifier:" in line:
                    require(OLD.encode() not in line, "review old header in " + name)
    if full:
        require(verified == len(files), "incomplete or changed historical source set")
    return verified, len(files)


def verify(root, full=False):
    data = (root / "LICENSE").read_bytes()
    legacy = (root / OLD_PATH).read_bytes()
    check_text(data)
    check_text(legacy, FROZEN)
    inv = json.loads((root / "rights/inventory.json").read_bytes())
    prev = inv["previous"]
    require(inv["identifier"] == IDENTIFIER and inv["classification"] == "source-available", "SPDX")
    require(inv["upstream"] == SOURCE and inv["upstream_tag"] == "v1.1" and
            inv["copyright_only"] is True, "upstream pin")
    require(inv["applied_sha256"] == sha(data) and inv["upstream_sha256"] == UPSTREAM, "license digest")
    require(prev["identifier"] == OLD and prev["license"] == OLD_PATH and
            prev["applied_sha256"] == sha(legacy) and prev["upstream_sha256"] == FROZEN, "legacy digest")
    require(sum(g["blobs"] for g in inv["groups"]) == inv["blobs"], "historical scope accounting")
    for name in ["README.md", "README_EN.md", "CONTRIBUTING.md", "RIGHTS.md", "AGENTS.md"]:
        text = (root / name).read_text(encoding="utf-8")
        require(IDENTIFIER in text and "(LICENSE)" in text and "(MITNC-1.0)](LICENSE)" not in text, name)
    for name in ["LICENSE_REGISTRY.md", "START_HERE_EN.md", "START_HERE_ZH-TW.md",
                 "docs/v2.09/PUBLICATION_SCOPE.md", "v1.85_EN.md", "CHANGELOG.md"]:
        require("MITNC-1.1" in (root / name).read_text(encoding="utf-8"), name)
    require(OLD_PATH in (root / "RIGHTS.md").read_text(encoding="utf-8"), "legacy link")
    require(len(inv["third_party"]) >= 4, "component notices")
    for entry in inv["third_party"]:
        notice = root / entry["notice"]
        require(notice.is_file(), entry["notice"])
        if entry["notice"].startswith("assets/"):
            require(sha(notice.read_bytes()) == entry["notice_sha256"], entry["notice"])
    matched, total = check_sources(root, prev, full)
    controls = (data[:-1], data.replace(b"Excluded Party", b"Party", 1),
                data.replace(NOTICE, b"Anon"), data.replace(b"MITNC", b"MIT", 1),
                data.replace(IDENTIFIER.encode(), OLD.encode()), legacy)
    for sample in controls:
        try:
            check_text(sample)
        except ValueError:
            continue
        raise ValueError("corruption control escaped")
    print(f"PASS | MITNC-1.1, 1.0, notices and links | {matched}/{total} original source copies"
          f" | {len(controls)} negative controls")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="require all original 1.0 source copies at migration")
    verify(Path(__file__).resolve().parents[1], parser.parse_args().full)
