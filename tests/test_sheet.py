from fastapi.testclient import TestClient
from app import app
import base64, io, zipfile, json

client = TestClient(app)


def post(action, **kwargs):
    d = client.post("/api", json={"action": action, **kwargs}).json()
    assert not d.get("error"), d
    return d


from design import library

q = dict(
    version=1,
    id="test",
    w=55,
    h=40,
    parts=[
        dict(
            key="Device:R",
            ref="R1",
            value="470R",
            fp=library["Resistor"].replace("/", ":"),
            x=350,
            y=150,
            nets={"1": "VCC", "2": "ANODE"},
            angle=90,
        ),
        dict(
            key="Device:LED",
            ref="D1",
            value="Red",
            fp=library["LED"].replace("/", ":"),
            x=650,
            y=350,
            nets={"1": "GND", "2": "ANODE"},
            mirror=True,
        ),
        dict(
            key="Connector_Generic:Conn_01x02",
            ref="J1",
            value="5V",
            fp=library["Header"].replace("/", ":"),
            x=150,
            y=350,
            nets={"1": "VCC", "2": "GND"},
        ),
    ],
)


def test_capture():
    assert not [
        v for v in post("checkSheet", sheet=q)["issues"] if v["severity"] == "error"
    ]
    doc = post("sheet", sheet=q)
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(doc["download"]))) as z:
        assert z.read("sheet.pdf").startswith(b"%PDF")
        assert json.loads(z.read("sheet.json")) == q
        loaded = post("importSheet", source=z.read("board.kicad_sch").decode())["sheet"]
        assert {s["ref"]: s["nets"] for s in loaded["parts"]} == {
            s["ref"]: s["nets"] for s in q["parts"]
        }


def test_generate_package():
    d = post("generate", sheet=q, auto=True, count=2)
    assert d["tracks"] and not any(
        d["report"][k] for k in ["violations", "unconnected_items", "schematic_parity"]
    )
    # Both silk arcs and the fabrication arc must survive routing.
    assert d["board"].count("(fp_arc") >= 3
    exchange = post("exchange", board=d["board"])
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(exchange["download"]))) as files:
        assert (
            set(files.namelist())
            == {
                "body.step",
                "design.xml",
                "design.zip",
                "F.Cu.svg",
                "B.Cu.svg",
                "report.json",
            }
            and files.testzip() is None
        )
    data = post("package", board=d["board"], sheet=q)
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(data["download"]))) as z:
        assert json.loads(z.read("sheet.json")) == q and z.testzip() is None
        assert b"global_label" in z.read("board.kicad_sch")
    bad = json.loads(json.dumps(q))
    bad["parts"][0]["value"] = "100k"
    assert (
        "error"
        in client.post(
            "/api", json=dict(action="package", sheet=bad, board=d["board"])
        ).json()
    )


def test_invalid():
    for fields in [
        dict(
            action="importSheet",
            source='(kicad_sch (sheet (property "Sheetfile" "../other")))',
        ),
        dict(action="generate", sheet={**q, "parts": [q["parts"][0], q["parts"][0]]}),
        dict(action="symbol", key="../tmp:part"),
    ]:
        assert client.post("/api", json=fields).json()["error"]


def test_professional_handoff(tmp_path):
    import subprocess, sys
    from app import root

    generated = post("generate", sheet=q, auto=False)
    request = dict(action="professional", sheet=q, board=generated["board"])
    (tmp_path / "input.json").write_text(json.dumps(request))
    subprocess.run(
        [sys.executable, str(root / "engine.py")], cwd=tmp_path, check=True, timeout=120
    )
    result = json.loads((tmp_path / "result.json").read_bytes())
    assert result["ready"] and result["opens"] == 3
    assert (
        json.loads((tmp_path / "board.kicad_pro").read_bytes())["meta"]["filename"]
        == "board.kicad_pro"
    )
    assert json.loads((tmp_path / "basic.pcbstudio").read_bytes())["sheet"] == q
    assert not json.loads((tmp_path / "report.json").read_bytes())["schematic_parity"]
    assert (tmp_path / "board.kicad_sch").is_file()
    assert (tmp_path / "board.kicad_pcb").read_text() == generated["board"]
    stale = json.loads(json.dumps(q))
    stale["parts"][0]["nets"]["1"] = "OTHER"
    assert "error" in client.post("/api", json={**request, "sheet": stale}).json()
    import os, runpy

    runpy.run_path(str(root / "tests/assembly.py"))["check_assembly"](
        "kicad-cli",
        tmp_path / "board.kicad_pcb",
        dict(os.environ, KICAD9_3DMODEL_DIR=str(root / "models")),
    )


def test_native_module_starters(tmp_path):
    import subprocess, sys
    from app import root

    for action, pins in [("esp32", 39), ("esp32s3", 41)]:
        folder = tmp_path / action
        folder.mkdir()
        (folder / "input.json").write_text(json.dumps(dict(action=action)))
        subprocess.run(
            [sys.executable, str(root / "engine.py")],
            cwd=folder,
            check=True,
            timeout=120,
        )
        result = json.loads((folder / "result.json").read_bytes())
        assert result.get("pins") == pins and result["erc"] > 0, result
        assert not json.loads((folder / "report.json").read_bytes())["schematic_parity"]
        assert (folder / "board.kicad_pro").is_file()
        assert "keepout" in (folder / "board.kicad_pcb").read_text()
        assert "NOT FOR FABRICATION" in (folder / "DRAFT.txt").read_text()


def test_hierarchy(tmp_path):
    import subprocess
    from app import root
    from pypdf import PdfReader

    s = json.loads((root / "desktop/indicator.json").read_bytes())
    b = post("generate", sheet=s, auto=True, count=2)
    d = post("hierarchy", sheet=s, board=b["board"], children=["R1", "D1"])
    assert d["erc"] == d["opens"] == d["findings"] == 0
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(d["download"]))) as z:
        assert z.testzip() is None
        assert len(PdfReader(io.BytesIO(z.read("schematic.pdf"))).pages) == 2
        assert b'(pin "GND"' in z.read("board.kicad_sch")
        assert b'(hierarchical_label "VCC"' in z.read("circuit.kicad_sch")
        assert b"Studio_Device:R" in z.read("circuit.kicad_sch")
        assert len([n for n in z.namelist() if n.endswith(".kicad_mod")]) == 3
        assert json.loads(z.read("basic.pcbstudio"))["board"] == b["board"]
        after = post("inspect", board=z.read("board.kicad_pcb").decode())
        assert sorted(after["tracks"], key=json.dumps) == sorted(
            b["tracks"], key=json.dumps
        )
        z.extractall(tmp_path)
    subprocess.run(
        [
            "kicad-cli",
            "pcb",
            "drc",
            "--schematic-parity",
            "--exit-code-violations",
            "-o",
            "check.txt",
            "board.kicad_pcb",
        ],
        cwd=tmp_path,
        check=True,
    )
    for command, directory, count in [
        (["sym", "export", "svg", "-o", "symbols", "Studio_Device.kicad_sym"], "symbols", 2),
        (["fp", "export", "svg", "-o", "footprints", "--layers", "F.Cu,F.Silkscreen", "Studio.pretty"], "footprints", 3),
    ]:
        subprocess.run(["kicad-cli", *command], cwd=tmp_path, check=True)
        drawings = list((tmp_path / directory).glob("*.svg"))
        assert len(drawings) == count and all(b"<svg" in d.read_bytes() for d in drawings)
    for refs in [[], ["X1"], ["D1", "R1", "J1"]]:
        assert (
            "error"
            in client.post(
                "/api",
                json=dict(action="hierarchy", sheet=s, board=b["board"], children=refs),
            ).json()
        )
