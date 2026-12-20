# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Verify the pinned upstream bytes, repository attribution and scope links."""
import hashlib
import json
from pathlib import Path

UPSTREAM = "2090f6c6012b88de074e5c60de0a0fcd54bccae4b6250be747ebe0e90c9dfb71"
NOTICE = "Copyright (c) 2026 Anonymous human originator of 自成之境".encode()
IDENTIFIER = "LicenseRef-MITNC-1.0"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_text(data):
    require(data.count(NOTICE) == 1, "copyright notice")
    template = data.replace(NOTICE, b"Copyright (c) 2026 The Shop", 1)
    require(hashlib.sha256(template).hexdigest() == UPSTREAM, "upstream mismatch")


def verify(root):
    data = (root / "LICENSE").read_bytes()
    check_text(data)
    inv = json.loads((root / "rights/inventory.json").read_bytes())
    require(inv["identifier"] == IDENTIFIER, "SPDX")
    require(inv["applied_sha256"] == hashlib.sha256(data).hexdigest(), "license digest")
    require(inv["upstream_sha256"] == UPSTREAM, "source digest")
    require(sum(g["blobs"] for g in inv["groups"]) == inv["blobs"], "scope accounting")
    for name in ["README.md", "README_EN.md", "CONTRIBUTING.md", "RIGHTS.md"]:
        s = (root / name).read_text(encoding="utf-8")
        require(IDENTIFIER in s and "(LICENSE)" in s, name)
    for entry in inv["third_party"]:
        require((root / entry["notice"]).is_file(), entry["notice"])
    for sample in (data[:-1], data.replace(b"Excluded Party", b"Party", 1),
                   data.replace(NOTICE, b"Anon"), data.replace(b"MITNC", b"MIT", 1)):
        try:
            check_text(sample)
        except ValueError:
            continue
        raise ValueError("corruption control escaped")
    print("PASS | pinned MITNC-1.0, scope and links, 4 negative controls")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parents[1])
