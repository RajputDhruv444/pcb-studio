"""Per-user Windows lab packs. Download only on explicit desktop request."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import tarfile
import urllib.request

# Upstream GitHub release asset digests and compressed byte counts.
PACKS = {
    "avr": [
        (
            "ZakKemble/avr-gcc-build/releases/download/v16.1.0-1/avr-gcc-16.1.0-x64-windows.zip",
            165907043,
            "de4aad501ee42b63d5d262e45470924cd2654f6bc437f0299875efa6b8d8d0fe",
        )
    ],
    "esp": [
        (
            "espressif/crosstool-NG/releases/download/esp-16.2.0_20261109/xtensa-esp-elf-16.2.0_20261109-x86_64-w64-mingw32.zip",
            247066147,
            "8de83704fdcf58189e337cbc63a1167a3c3cc078e193efa7fdc113bdf000c337",
        ),
        (
            "espressif/qemu/releases/download/esp-develop-9.2.2-20261109/qemu-xtensa-softmmu-esp_develop_9.2.2_20261109-x86_64-w64-mingw32.tar.xz",
            36362200,
            "1ffa852b5f80ac6d51cdfac463658323c27a22b94c0d7e74b58065b00b2bf25f",
        ),
    ],
    "logic": [
        (
            "YosysHQ/oss-cad-suite-build/releases/download/2026-12-31/oss-cad-suite-windows-x64-20261231.tgz",
            566570471,
            "862eb1356830079e789673d58fcb4d82433fd23c8417a885860c1d05e60e314b",
        )
    ],
}
TOOLS = {
    "avr": ("avr-gcc", "avr-objcopy"),
    "esp": ("xtensa-esp32-elf-gcc", "xtensa-esp32s3-elf-gcc", "qemu-system-xtensa"),
    "logic": ("yosys", "iverilog", "vvp"),
}


def folder(pack):
    root = Path(os.environ["LOCALAPPDATA"]) / "PCB Studio" / "Lab"
    return root / (pack + "-" + "-".join(a[2][:12] for a in PACKS[pack]))


def locate(base, name):
    paths = list(base.rglob(name + ".exe"))
    paths.sort(key=lambda p: (p.parent.name != "bin", len(p.parts)))
    if not paths:
        raise ValueError(f"Missing {name} in Windows pack")
    return paths[0]


def executable(name):
    pack = next(k for k, tools in TOOLS.items() if name in tools)
    base = folder(pack)
    manifest = base / "tools.json"
    if not manifest.is_file():
        raise ValueError(f"Install the {pack} tools in this workspace first")
    path = (base / json.loads(manifest.read_text())[name]).resolve()
    if (
        not path.is_relative_to(base.resolve())
        or path.name != name + ".exe"
        or not path.is_file()
    ):
        raise ValueError(f"Invalid {pack} installation")
    return path


def environment(exe):
    env = dict(
        PATH=str(exe.parent) + os.pathsep + os.defpath,
        LANG="C",
        TMPDIR=str(Path.cwd()),
        HOME=str(Path.cwd()),
    )
    if os.name == "nt":
        system = os.environ["SystemRoot"]
        env.update(
            SystemRoot=system,
            WINDIR=system,
            TMP=str(Path.cwd()),
            TEMP=str(Path.cwd()),
            PATH=os.pathsep.join(
                map(
                    str,
                    [
                        exe.parent,
                        exe.parent.parent / "lib",
                        exe.parent.parent / "bin",
                        Path(system) / "System32",
                    ],
                )
            ),
        )
    return env


def download(asset, dest):
    remote, size, digest = asset
    sha = hashlib.sha256()
    with (
        urllib.request.urlopen("https://github.com/" + remote, timeout=60) as response,
        dest.open("xb") as f,
    ):
        while data := response.read(1024 * 1024):
            if f.tell() + len(data) > size:
                raise ValueError("Oversized tool archive")
            f.write(data)
            sha.update(data)
        if f.tell() != size or sha.hexdigest() != digest:
            raise ValueError("Tool archive failed integrity verification")


def install(pack):
    if os.name != "nt" or pack not in PACKS:
        raise ValueError("Select a supported Windows lab pack")
    final = folder(pack)
    if not final.exists():
        final.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=final.parent) as job:
            stage = Path(job) / "pack"
            stage.mkdir()
            for asset in PACKS[pack]:
                file = Path(job) / Path(asset[0]).name
                download(asset, file)
                if file.name.endswith(".tar.xz"):
                    # Windows Server 2022 bsdtar cannot decode XZ.
                    with tarfile.open(file, "r:xz") as archive:
                        for member in archive:
                            if not (member.isdir() or member.isfile()) or not (
                                stage / member.name
                            ).resolve().is_relative_to(stage.resolve()):
                                raise ValueError("Unsafe tool archive entry")
                            archive.extract(member, stage)
                else:
                    result = subprocess.run(
                        [
                            Path(os.environ["SystemRoot"]) / "System32/tar.exe",
                            "-xf",
                            file,
                            "-C",
                            stage,
                        ],
                        timeout=360,
                        capture_output=True,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                    )
                    if result.returncode:
                        raise ValueError(result.stderr.decode(errors="replace")[-500:])
            paths = {n: str(locate(stage, n).relative_to(stage)) for n in TOOLS[pack]}
            (stage / "tools.json").write_text(json.dumps(paths))
            stage.rename(final)
    for name in TOOLS[pack]:
        executable(name)
    return {"installed": pack}
