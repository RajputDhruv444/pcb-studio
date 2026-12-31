"""Reconcile installed wheel records against the staged worker, before packaging."""

import base64
import csv
import hashlib
import json
import sys
import re
from email.parser import BytesParser
from pathlib import Path


def inventory(root):
    root = root.resolve()
    packages = {}
    owners = {}
    for info in sorted(root.glob("*.dist-info")):
        if info.is_symlink() or any(p.is_symlink() for p in info.rglob("*")):
            raise ValueError(f"Linked metadata: {info.name}")
        meta = BytesParser().parsebytes((info / "METADATA").read_bytes())
        name = meta["Name"].lower().replace("_", "-")
        if name in packages or name in {"pymupdf", "fitz"}:
            raise ValueError(f"Unexpected worker dependency: {name}")
        files = {}
        with (info / "RECORD").open(encoding="utf8", newline="") as stream:
            for rel, digest, size in csv.reader(stream):
                path = (root / rel).resolve()
                if not path.is_relative_to(root):
                    # pip --target moves console wrappers under the target root.
                    match = re.fullmatch(r"(?:\.\./)+(Scripts|bin)/([^/\\:]+)", rel)
                    if not match:
                        raise ValueError(f"Outside worker: {rel}")
                    path = (root / match[1] / match[2]).resolve()
                    if not path.is_relative_to(root):
                        raise ValueError(f"Outside worker: {rel}")
                if not digest and (path.suffix == ".pyc" or path == info / "RECORD"):
                    continue
                data = path.read_bytes()
                sha = hashlib.sha256(data).digest()
                encoded = base64.urlsafe_b64encode(sha).decode().rstrip("=")
                if digest != "sha256=" + encoded or int(size) != len(data):
                    raise ValueError(f"Record mismatch: {rel}")
                if path in owners:
                    raise ValueError(f"Duplicate ownership: {rel}")
                owners[path] = name
                files[path.relative_to(root).as_posix()] = sha.hex()
        if info / "METADATA" not in owners:
            raise ValueError(f"Unrecorded metadata: {name}")
        packages[name] = {
            "version": meta["Version"],
            "declared_license": meta["License-Expression"] or meta["License"],
            "links": meta.get_all("Project-URL", []),
            "files": files,
        }
    for path in root.rglob("*"):
        if path.suffix.lower() in {".dll", ".pyd", ".so", ".exe"} and path not in owners:
            raise ValueError(f"Unattributed binary: {path.name}")
    return packages


if __name__ == "__main__":
    result = inventory(Path(sys.argv[1]))
    for name, version in {"reportlab": "4.4.1", "pypdf": "7.4.2", "pyclipper": "1.3.0.post6"}.items():
        if result[name]["version"] != version:
            raise ValueError(f"Unexpected version of {name}")
    Path(sys.argv[2]).write_text(json.dumps(result, indent=2), encoding="utf8")
