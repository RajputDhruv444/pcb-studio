from fastapi.testclient import TestClient
from app import app, root

client = TestClient(app)
board = (root / "examples/bridge.kicad_pcb").read_text()


def call(raw=board, **kwargs):
    data = client.post("/api", json=dict(board=raw, **kwargs)).json()
    assert "parts" in data, data
    return data


def test_import():
    d = call()
    assert (
        d["board"] == board
        and len(d["parts"]) == 2
        and len(d["report"]["unconnected_items"]) == 1
    )
    assert client.post("/api", json={"board": "../bad"}).json()["error"]


import pytest


@pytest.mark.parametrize("count", [1, 2, 4, 6, 8])
def test_route(count):
    d = call(action="route", count=count)
    assert len(d["layers"]) == max(count, 2)
    assert not d["report"]["violations"] and not d["report"]["unconnected_items"]
    assert d["tracks"] and all(
        t["width"] == (0.8 if t["hole"] else 0.4) and t["net"] == "SIGNAL"
        for t in d["tracks"]
    ), d["tracks"]
    if count == 1:
        assert all(t["layer"] == "F.Cu" and not t["hole"] for t in d["tracks"])
    assert sorted(p["at"] for p in d["parts"]) == [[55, 62], [85, 62]]


@pytest.mark.parametrize("mirror", [False, True])
def test_pdf(mirror):
    import base64, pymupdf

    d = client.post(
        "/api", json=dict(board=board, action="pdf", mirror=mirror, outline=True)
    ).json()
    doc = pymupdf.open(stream=base64.b64decode(d["download"]), filetype="pdf")
    page = doc[0]
    unit = 72 / 25.4
    assert page.rect.width / unit == pytest.approx(210, abs=0.01)
    paths = page.get_drawings()
    circles = [r["rect"] for r in paths if abs(r["rect"].width / unit - 1) < 0.01]
    assert len(circles) == 2
    assert abs(circles[0].x0 - circles[1].x0) / unit == pytest.approx(30, abs=0.01)
    assert (circles[0].x0 < circles[1].x0) != mirror
    assert any(
        abs(r["rect"].width / unit - 40) < 0.01
        and abs(r["rect"].height / unit - 25) < 0.01
        for r in paths
    )


led = (root / "examples/indicator.kicad_pcb").read_text()


def test_placement():
    a = call(led, action="edit", op="lock", ref="J1")
    b = call(a["board"], action="edit", op="place")
    assert next(f for f in b["parts"] if f["ref"] == "J1")["at"] == [26, 34]
    assert {pad["net"] for f in b["parts"] for pad in f["pads"]} == {
        "VCC",
        "LED_A",
        "GND",
    }
    assert len(b["report"]["unconnected_items"]) == 3
    assert not call(b["board"], action="route")["report"]["unconnected_items"]


def test_create():
    d = call("", action="new", w=50, h=30)
    d = call(
        d["board"],
        action="edit",
        op="add",
        kind="Resistor",
        ref="R1",
        value="100",
        at=[30, 30],
    )
    d = call(d["board"], action="edit", op="pin", ref="R1", pin="1", net="GND")
    assert any(a["net"] == "GND" for a in d["parts"][0]["pads"])


def test_package():
    import io, base64, zipfile

    assert "error" in client.post("/api", json=dict(board=led, action="package")).json()
    d = call(led, action="route")
    r = client.post("/api", json=dict(board=d["board"], action="package")).json()
    assert "download" in r, r
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(r["download"]))) as z:
        for ext in [
            ".gtl",
            ".gbl",
            ".drl",
            "positions.csv",
            "drill.pdf",
            "bom.csv",
            "board.kicad_sch",
            "board.kicad_pro",
        ]:
            assert any(n.endswith(ext) and z.read(n) for n in z.namelist())


@pytest.mark.parametrize("op", ["plane", "keepout"])
def test_zones(op):
    d = call(
        led, action="edit", op=op, at=[21, 21], end=[64, 49], net="GND", side="B.Cu"
    )
    assert d["zones"][0]["rule"] == (op == "keepout")


def test_manual():
    d = call(
        action="edit",
        op="track",
        at=[55, 62],
        end=[85, 62],
        net="SIGNAL",
        side="F.Cu",
        width=0.5,
    )
    assert not d["report"]["unconnected_items"]
    d = call(d["board"], action="edit", op="via", at=[70, 62], net="SIGNAL")
    assert any(t["hole"] == 0.4 for t in d["tracks"])


def test_wires():
    d = call("", action="new", w=50, h=30)
    d = call(
        d["board"],
        action="edit",
        op="add",
        kind="DIP8",
        ref="U1",
        value="Socket",
        at=[30, 30],
    )
    d = call(
        d["board"], action="edit", op="wire", pair=[["U1", "1"], ["U1", "4"]], net="N1"
    )
    assert sorted(a["num"] for a in d["parts"][0]["pads"] if a["net"] == "N1") == [
        "1",
        "4",
    ]


def test_schematic():
    import io, base64, zipfile, json

    data = client.post("/api", json=dict(board=led, action="schematic")).json()
    assert "download" in data, data
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(data["download"]))) as z:
        assert z.read("board.kicad_sch") and json.loads(z.read("erc.json"))["sheets"]


def test_api_boundaries():
    assert client.post("/api", content="text").status_code == 415
    assert client.post("/api", json={"board": "x" * 6000001}).status_code == 413
    assert (
        client.post(
            "/api", json={"board": board}, headers={"Host": "other.invalid"}
        ).status_code
        == 400
    )
    assert client.post("/api", json=dict(board=board, action="pdf", copies=64)).json()[
        "error"
    ]


def test_launch_contract():
    import subprocess

    for name in ("setup", "start"):
        batch = (root / (name + ".bat")).read_text()
        assert "wsl.exe -d Debian -- bash scripts/" + name + ".sh" in batch
        subprocess.run(
            ["bash", "-n", str(root / "scripts" / (name + ".sh"))], check=True
        )
    assert "127.0.0.1 --port 8766" in (root / "scripts/start.sh").read_text()


def test_clearance():
    d = call(
        action="edit",
        op="track",
        at=[55, 62.78],
        end=[85, 62.78],
        net="OTHER",
        side="F.Cu",
        width=0.4,
    )
    assert any(v["type"] == "clearance" for v in d["report"]["violations"])


@pytest.mark.parametrize(
    "project", ["flasher", "regulator", "driver", "breakout", "stereo"]
)
def test_examples(project):
    d = call(
        (root / "examples" / f"{project}.kicad_pcb").read_text(),
        action="route",
        width=0.25,
        gap=0.2,
    )
    assert d["tracks"]
    problems = [i for i in d["report"]["violations"] if i["severity"] == "error"] + d[
        "report"
    ]["unconnected_items"]
    assert not problems, problems


def test_through_hole_single_side():
    d = call(led, action="route", count=1)
    assert d["tracks"] and all(
        t["layer"] == "F.Cu" and not t["hole"] for t in d["tracks"]
    )
    assert not d["report"]["violations"] and not d["report"]["unconnected_items"]


def test_library():
    def query(**fields):
        return client.post("/api", json=dict(action="library", **fields)).json()

    timer = query(query="NE555P", mount="THT")["items"][0]
    assert timer["id"] == "Timer:NE555P" and "DIP-8" in timer["fp"]
    detail = query(key=timer["id"])
    assert len(detail["pads"]) == 8 and ["8", "VCC"] in [
        pin[:2] for pin in detail["pins"]
    ]
    assert query(key=timer["id"], override="Package_DIP:DIP-14_W7.62mm")["reason"]
    assert query(key="../nope")["error"]
    routed = call(action="edit", op="library", key=timer["id"], ref="U1", at=[65, 60])
    assert len(next(f for f in routed["parts"] if f["ref"] == "U1")["pads"]) == 8
    assert "VCC" in routed["board"]


def test_negative_and_drill():
    import pymupdf, base64

    def sheet(raw, **opts):
        data = client.post("/api", json=dict(action="pdf", board=raw, **opts)).json()
        return pymupdf.open(stream=base64.b64decode(data["download"]), filetype="pdf")

    with sheet(board, negative=True) as document:
        pix = document[0].get_pixmap(dpi=254)
        assert pix.pixel(200, 270)[0] > 240 and pix.pixel(230, 270)[0] < 15
    with sheet(led, layer="drill") as doc:
        mm = 25.4 / 72
        centres = [
            (r["rect"].x0 + r["rect"].width / 2, r["rect"].y0 + r["rect"].height / 2)
            for r in doc[0].get_drawings()
            if 0.5 < r["rect"].width * mm < 1.2 and r["rect"].height > 0.5 / mm
        ]
        ys = sorted(y * mm for x, y in centres if abs(x * mm - 21.025) < 0.01)
        assert len(ys) == 2 and ys[1] - ys[0] == pytest.approx(2.54, abs=0.001)


@pytest.mark.parametrize("mode", ["op", "dc", "ac", "tran"])
def test_spice(mode):
    import math

    raw = (root / "examples/monitor.kicad_pcb").read_text()
    r = client.post(
        "/api",
        json=dict(
            board=raw, action="simulate", source="VIN", probe="OUT", mode=mode, volts=5
        ),
    ).json()
    assert "rows" in r, r
    rows = r["rows"]
    if mode in ("op", "dc"):
        assert rows[-1][1:3] == pytest.approx([2.5, 0.00025])
        if mode == "dc":
            assert len(rows) == 101
    if mode == "ac":
        point = min(rows, key=lambda row: abs(row[0] - 318.31))
        assert point[1] == pytest.approx(0.5 / math.sqrt(2), rel=0.03)
        assert point[3] == pytest.approx(-45, abs=1.5)
    if mode == "tran":
        point = min(rows, key=lambda row: abs(row[0] - 0.0005015))
        assert point[1] == pytest.approx(2.5 * (1 - math.exp(-1)), abs=0.01)


def test_model_rejection():
    r = client.post(
        "/api",
        json=dict(
            board=led,
            action="simulate",
            source="VCC",
            probe="LED_A",
            mode="op",
            volts=5,
        ),
    ).json()
    assert "no verified" in r["error"]
