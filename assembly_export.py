"""Resolve only shipped, checksum-qualified component models."""

import base64
import hashlib
import json
import struct
import os
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED


def export(board, cli, *, interactive=False):
    folder = Path(__file__).resolve().parent / "models"
    if os.name == "nt":
        folder = Path(os.environ["KICAD9_DATA"]) / "3dmodels"
    trusted = {}
    for line in (folder / "SHA256SUMS.txt").read_text().splitlines():
        digest, name = line.split("  ")
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Model checksum mismatch")
        trusted["${KICAD9_3DMODEL_DIR}/" + name] = Path(name).stem
    expected = {}
    for part in board.GetFootprints():
        ref = part.GetReference()
        models = list(part.Models())
        if len(models) != 1 or models[0].m_Filename not in trusted:
            raise ValueError(f"{ref} needs one supported local STEP model")
        if not re.fullmatch("[A-Za-z]+[0-9]+", ref) or ref in expected:
            raise ValueError("Unique annotated references required")
        expected[ref] = trusted[models[0].m_Filename]
    if not expected:
        raise ValueError("Assembly requires components")
    os.environ["KICAD9_3DMODEL_DIR"] = str(folder)
    if interactive:
        cli(
            "export",
            "glb",
            "--include-tracks",
            "--include-pads",
            "--include-zones",
            "--include-silkscreen",
            "--include-soldermask",
            "-o",
            "assembly.glb",
        )
        model = Path("assembly.glb")
        if not 20 < model.stat().st_size <= 32000000:
            raise ValueError("Assembly exceeds 32 MB interactive limit")
        data = model.read_bytes()
        magic, version, size, length, kind = struct.unpack_from("<4sIII4s", data)
        if (magic, version, size, kind) != (b"glTF", 2, len(data), b"JSON"):
            raise ValueError("Invalid GLB header")
        doc = json.loads(data[20 : 20 + length])
        if any(
            "uri" in item for key in ("buffers", "images") for item in doc.get(key, [])
        ):
            raise ValueError("External resources are unsupported")
        missing = set(expected) - {n.get("name") for n in doc["nodes"]}
        if missing:
            raise ValueError("Missing GLB components: " + ", ".join(sorted(missing)))
        return dict(model=base64.b64encode(data).decode(), components=len(expected))
    cli("export", "step", "-o", "assembly.step")
    data = Path("assembly.step").read_bytes()
    refs = set(re.findall(rb"NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[^']*','(.*?)',", data))
    for ref, model in expected.items():
        if ref.encode() not in refs or model.encode() not in data:
            raise ValueError(f"Missing {ref} or {model} in STEP")
    cli("render", "--rotate", "40,0,20", "-w", "960", "-h", "640", "-o", "proof.png")
    if not Path("proof.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Invalid KiCad render")
    with ZipFile("assembly.zip", "w", ZIP_DEFLATED) as out:
        out.write("assembly.step")
        out.write("proof.png")
    return dict(download=base64.b64encode(Path("assembly.zip").read_bytes()).decode())
