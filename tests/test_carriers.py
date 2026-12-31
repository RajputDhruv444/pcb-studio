import json, sys, subprocess
from xml.etree import ElementTree
import pytest
from app import root


@pytest.mark.parametrize(
    "action,boot,tx,rx,io",
    [
        ("carrier32", 25, 35, 34, 26),
        ("carrierS3", 27, 37, 36, 4),
        ("audioS3", 27, 37, 36, 4),
    ],
)
def test_carrier(tmp_path, action, boot, tx, rx, io):
    (tmp_path / "input.json").write_text(json.dumps(dict(action=action)))
    subprocess.run(
        [sys.executable, str(root / "engine.py")], cwd=tmp_path, check=True, timeout=120
    )
    d = json.loads((tmp_path / "result.json").read_bytes())
    assert d.get("ready") and d["erc"] == 0 and d["opens"] == 0, d
    report = json.loads((tmp_path / "report.json").read_bytes())
    assert not report["schematic_parity"]
    assert all(
        v["severity"] == "warning" and v["type"] == "lib_footprint_mismatch"
        for v in report["violations"]
    )
    board = (tmp_path / "board.kicad_pcb").read_text()
    assert "(keepout" in board and "(filled_polygon" in board and "(segment" in board
    xml = ElementTree.parse(tmp_path / "nets.xml")
    pins = {
        (node.get("ref"), int(node.get("pin"))): net.get("name")
        for net in xml.findall("nets/net")
        for node in net.findall("node")
    }
    assert all(
        pins["U1", n] == label
        for n, label in [
            (1, "GND"),
            (2, "VCC"),
            (3, "EN"),
            (boot, "BOOT"),
            (io, "GPIO4"),
            (tx, "TX"),
            (rx, "RX"),
        ]
    )
    for ref, labels in {
        "J1": ["VCC", "GND"],
        "J2": ["GND", "TX", "RX", "GPIO4"],
        "R1": ["VCC", "EN"],
        "R2": ["VCC", "BOOT"],
        "C1": ["VCC", "GND"],
        "C2": ["VCC", "GND"],
        "C3": ["EN", "GND"],
        "SW1": ["EN", "GND"],
        "SW2": ["BOOT", "GND"],
    }.items():
        assert [pins[ref, n + 1] for n in range(len(labels))] == labels
    if action == "audioS3":
        assert [pins["U1", n] for n in range(5, 9)] == [
            "BCLK",
            "WS",
            "MIC_SD",
            "AMP_DIN",
        ]
        assert [pins["J3", n] for n in range(1, 7)] == [
            "VCC",
            "GND",
            "BCLK",
            "WS",
            "MIC_SD",
            "GND",
        ]
        assert [pins["J4", n] for n in range(1, 6)] == [
            "GND",
            "BCLK",
            "WS",
            "AMP_DIN",
            "VCC",
        ]
    if action == "carrierS3":
        import base64, io, zipfile
        from fastapi.testclient import TestClient
        from app import app

        result = (
            TestClient(app)
            .post("/api", json=dict(action="assembly", board=board))
            .json()
        )
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(result["download"]))) as z:
            assert b"ESP32-S3-WROOM-1" in z.read("assembly.step")
            assert z.read("proof.png").startswith(b"\x89PNG")
