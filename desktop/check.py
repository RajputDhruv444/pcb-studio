"""Exercise the packaged worker with only its shipped Python and CAD tools."""

import json, os, subprocess, tempfile, sys, base64
from pathlib import Path

root = Path(sys.argv[1]).resolve()
bin = root / "cad" / "bin"
env = dict(
    os.environ,
    PATH=str(bin) + ";" + os.environ["SystemRoot"] + "\\System32",
    STUDIO_TEST_STACK="1",
    PYTHONPATH=str(root / "worker"),
    PCB_HOME=str(root / "worker"),
    PCB_ROUTER=str(root / "router" / "freerouting-cli.exe"),
    KICAD9_3DMODEL_DIR=str(root / "cad/share/kicad/3dmodels"),
    KICAD9_DATA=str(root / "cad/share/kicad"),
    KICAD9_FOOTPRINT_DIR=str(root / "cad/share/kicad/footprints"),
    KICAD9_SYMBOL_DIR=str(root / "cad/share/kicad/symbols"),
)
env.pop("PYTHONHOME", None)


def report(t, v, trace):
    import traceback

    if isinstance(v, subprocess.TimeoutExpired):
        print("::error::" + repr((v.stderr or b"")[-1500:]))
    print(
        "::error::" + repr(traceback.format_exception(t, v, trace))[-2000:], flush=True
    )


sys.excepthook = report


def call(**request):
    print(
        "::notice::Worker "
        + str(request.get("action", "inspect"))
        + " "
        + str(request.get("count", "")),
        flush=True,
    )
    with tempfile.TemporaryDirectory() as name:
        path = Path(name)
        (path / "input.json").write_text(json.dumps(request))
        proc = subprocess.run(
            [
                str(bin / "python.exe"),
                "-s",
                "-X",
                "utf8",
                str(root / "worker/engine.py"),
            ],
            cwd=name,
            env=env,
            capture_output=True,
            timeout=1200 if request.get("action") == "installLab" else 120,
        )
        if proc.returncode:
            raise RuntimeError(str(proc.returncode) + repr(proc.stderr[-900:]))
        data = json.loads((path / "result.json").read_bytes())
        if "error" in data:
            raise ValueError(data["error"])
        if request.get("action") == "professional":
            import shutil

            folder = Path("native-fixture")
            folder.mkdir()
            for file in [
                "board.kicad_pro",
                "board.kicad_sch",
                "board.kicad_pcb",
                "basic.pcbstudio",
                "nets.xml",
                "report.json",
                "erc.json",
            ]:
                shutil.copyfile(path / file, folder / file)
        return data


env["PCB_DESKTOP_LAB"] = "1"


def verify_pack(pack):
    print(f"::notice::Installing {pack}", flush=True)
    assert call(action="installLab", pack=pack)["installed"] == pack
    if pack == "avr":
        for number in range(1, 7):
            compiled = call(
                action="compileAVR",
                example=number,
                source=Path("firmware/lab.c").read_text(),
            )
            assert compiled["hex"].strip().endswith(":00000001FF")
    elif pack == "esp":
        for cpu in ("esp32", "esp32s3"):
            sample = call(action="xtensa", cpu=cpu, step=0, sequence="999010", limit=37)
            assert sample["frames"] == [
                ">9:037",
                ">9:074",
                ">9:111",
                ">0:074",
                ">1:037",
                ">0:000",
            ]
    else:
        hdl = Path("logic/and.v").read_text().replace("a & b", "a ^ b")
        result = call(action="synthesize", hdl=hdl)
        assert result["vector"] == "0110" and "$enddefinitions" in result["vcd"]
    print(f"::notice::Windows {pack} execution passed", flush=True)
    if pack == "logic":
        adder = call(action="synthesize", hdl=Path("logic/adder.v").read_text())
        assert adder["vector"] == "0010100110010111" and len(adder["cells"]) == 5


failures = []
for pack in ("avr", "esp", "logic"):
    try:
        verify_pack(pack)
    except Exception as exc:
        failures.append(pack)
        print(f"::error::{pack} pack {str(exc)[:1000]}", flush=True)
if failures:
    raise RuntimeError(f"Windows execution failed for {failures}")
env.pop("PCB_DESKTOP_LAB")

assert len(call(action="library", key="Timer:NE555P")["pads"]) == 8
raw = (root / "ui/examples/bridge.kicad_pcb").read_text()
assert call(board=raw)["report"]["unconnected_items"]
for n in (1, 2, 4, 6, 8):
    result = call(board=raw, action="route", count=n)
    assert (
        len(result["layers"]) == max(n, 2)
        and result["tracks"]
        and not result["report"]["unconnected_items"]
    )
    assert not any(i["severity"] == "error" for i in result["report"]["violations"])
    if n == 1:
        assert all(t["layer"] == "F.Cu" and not t["hole"] for t in result["tracks"])
assert base64.b64decode(
    call(board=result["board"], action="pdf")["download"]
).startswith(b"%PDF")

if any(
    (bin / n).exists() for n in ("ngspice.dll", "libngspice-0.dll", "ngspice-0.dll")
):
    monitor = (root / "ui/examples/monitor.kicad_pcb").read_text()
    op = call(
        board=monitor, action="simulate", source="VIN", probe="OUT", mode="op", volts=5
    )
    assert abs(op["rows"][0][1] - 2.5) < 1e-6
    print("::notice::Windows ngspice divider passed")
else:
    print("::warning::No supported ngspice DLL found in the Windows CAD bin folder")

sheet = json.loads(Path(__file__).with_name("indicator.json").read_text())
generated = call(action="generate", sheet=sheet, auto=True, count=2)
assert generated["tracks"] and not generated["report"]["unconnected_items"]
assert not generated["report"]["schematic_parity"]
assert base64.b64decode(
    call(action="package", board=generated["board"], sheet=sheet)["download"]
).startswith(b"PK")

assert call(action="professional", sheet=sheet, board=generated["board"])["opens"] == 0
assert (
    call(
        action="hierarchy", sheet=sheet, board=generated["board"], children=["R1", "D1"]
    )["opens"]
    == 0
)
for tool in ["kicad", "eeschema", "pcbnew", "gerbview", "pcb_calculator"]:
    assert (bin / (tool + ".exe")).exists(), tool
subprocess.run(
    [
        str(bin / "kicad-cli.exe"),
        "pcb",
        "render",
        "-w",
        "480",
        "-h",
        "360",
        "-o",
        "proof.png",
        str(Path("native-fixture/board.kicad_pcb").resolve()),
    ],
    env=env,
    check=True,
    timeout=100,
)
assert Path("proof.png").read_bytes().startswith(b"\x89PNG")
import runpy

runpy.run_path("tests/assembly.py")["check_assembly"](
    bin / "kicad-cli.exe", Path("native-fixture/board.kicad_pcb"), env
)

for starter, pins in [("esp32", 39), ("esp32s3", 41)]:
    result = call(action=starter)
    assert result["pins"] == pins and result["erc"] > 0

indicator = (root / "ui/examples/indicator.kicad_pcb").read_text()
assert base64.b64decode(
    call(board=indicator, action="assembly")["download"]
).startswith(b"PK")
assert (
    len(
        call(
            board=indicator,
            action="drillProof",
            setup=dict(
                tool=1,
                x=100,
                y=100,
                z=10,
                safe=4,
                depth=1.8,
                limit=2,
                feed=60,
                rpm=9000,
            ),
        )["holes"]
    )
    == 6
)
gate = call(action="propose", description="and gate")
assert gate["sheet"]

pair = Path("examples/pair/pair.kicad_pcb").read_text()
pair_report = call(
    board=pair, action="pair", stem="DATA", minimum=31, maximum=32, skew=0.1
)["report"]
assert [v["type"] for v in pair_report["violations"]] == ["length_out_of_range"] * 2

for action in ("carrier32", "carrierS3"):
    result = call(action=action)
    assert result["ready"] and not result["erc"] and not result["opens"]

fanout = (root / "ui/examples/fanout.kicad_pcb").read_text()
matched = call(
    action="pair",
    board=fanout,
    stem="DATA",
    minimum=30,
    maximum=31,
    skew=0.01,
    paired=True,
    width=0.25,
    gap=0.25,
    uncoupled=2,
)
assert matched["board"] and not matched["report"]["violations"]
proof = call(
    action="mill",
    board=matched["board"],
    setup=dict(
        mode="front",
        tool=0.15,
        margin=4,
        safe=3,
        depth=0.08,
        step=0.08,
        feed=150,
        plunge=50,
        rpm=8000,
        x=100,
        y=80,
        z=8,
        limit=2,
    ),
)
assert len(proof["paths"]) == 2

model = call(action="assemblyView", board=generated["board"])
assert model["components"] == 3 and base64.b64decode(model["model"]).startswith(b"glTF")
assert call(action="audioS3")["opens"] == 0
