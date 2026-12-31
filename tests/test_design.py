from app import app, root
from fastapi.testclient import TestClient
import pytest

client = TestClient(app)


def post(action, **kw):
    d = client.post("/api", json=dict(action=action, **kw)).json()
    assert "error" not in d, d
    return d


@pytest.mark.parametrize(
    "text", ["5V LED at 5mA", "5V divider", "5V RC filter", "and gate"]
)
def test_proposal(text):
    d = post("propose", description=text)
    b = post("generate", sheet=d["sheet"], count=2, auto=True)
    assert not b["report"]["schematic_parity"] and not b["report"]["unconnected_items"]
    assert not [v for v in b["report"]["violations"] if v["severity"] == "error"]
    if text == "and gate":
        assert {
            p["num"]: p["net"]
            for f in b["parts"]
            if f["ref"] == "U1"
            for p in f["pads"]
        } == {"1": "A", "2": "B", "3": "GND", "4": "Y", "5": "VCC"}


def test_active():
    rows = post(
        "simulate",
        board=(root / "examples/bridge.kicad_pcb").read_text(),
        fixture="npn",
        mode="dc",
        volts=5,
    )["rows"]
    assert rows[0][1] > 4.99 and rows[-1][1] < 0.2


@pytest.mark.parametrize(
    "key,count,expected",
    [
        ("MCU_Module:Arduino_UNO_R3", 32, {"17": "D2", "28": "D13", "9": "A0"}),
        ("MCU_Module:Arduino_Nano_v3.x", 30, {"5": "D2", "16": "D13", "19": "A0"}),
        ("Driver_Motor:L293D", 16, {"2": "1A", "8": "VCC2", "16": "VCC1"}),
        ("Sensor_Motion:MPU-6050", 24, {"24": "SDA", "23": "SCL", "9": "AD0"}),
        (
            "MCU_Module:RaspberryPi_Pico",
            40,
            {"30": "RUN", "1": "GPIO0", "37": "3V3_EN"},
        ),
    ],
)
def test_robotics(key, count, expected):
    d = post("library", key=key)
    pins = {n: name for n, name, *_ in d["pins"]}
    assert (
        not d["reason"]
        and len(pins) == count
        and set(pins) == {a["num"] for a in d["pads"] if a["num"]}
    )
    assert expected.items() <= pins.items()


def test_drill():
    raw = (root / "examples/indicator.kicad_pcb").read_text()
    config = dict(
        tool=1, x=100, y=100, z=10, safe=4, depth=1.8, limit=2, feed=60, rpm=9000
    )
    proof = post("drillProof", board=raw, setup=config)
    assert len(proof["holes"]) == 6 and proof["program"].count("G1 Z-1.8") == 2
    for patch in [
        dict(safe=11),
        dict(depth=3),
        dict(x=1),
        dict(tool=3),
        dict(feed="nan"),
    ]:
        assert (
            client.post(
                "/api",
                json=dict(board=raw, action="drillProof", setup={**config, **patch}),
            )
            .json()
            .get("error")
        )


def test_assembly_package():
    import base64
    import io
    import zipfile

    raw = (root / "examples/indicator.kicad_pcb").read_text()
    d = post("assembly", board=raw)
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(d["download"]))) as z:
        assert b"LED_D5.0mm" in z.read("assembly.step")
        assert z.read("proof.png").startswith(b"\x89PNG")
    bad = raw.replace("${KICAD9_3DMODEL_DIR}", "../external")
    assert (
        "supported local"
        in client.post("/api", json=dict(action="assembly", board=bad)).json()["error"]
    )


def test_length_rules():
    raw = (root / "examples/pair/pair.kicad_pcb").read_text()
    options = dict(board=raw, stem="DATA", minimum=29.9, maximum=32, skew=0.1)
    d = post("pair", **options)
    assert not d["report"]["violations"] and not d["report"]["unconnected_items"]
    short = post("pair", **{**options, "minimum": 31})
    assert [v["type"] for v in short["report"]["violations"]] == [
        "length_out_of_range"
    ] * 2
    skew = post("pair", **{**options, "board": raw.replace("60 30.5", "61 30.5")})
    assert [v["type"] for v in skew["report"]["violations"]] == ["skew_out_of_range"]
    for patch in [
        dict(stem="DATA_*"),
        dict(minimum=33),
        dict(skew="NaN"),
        dict(stem="OTHER"),
    ]:
        assert (
            "error"
            in client.post(
                "/api", json=dict(action="pair", **{**options, **patch})
            ).json()
        )


@pytest.mark.parametrize(
    "description",
    ["12V to 3.3V divider into 100k", "5V low-pass at 1kHz", "5V high-pass at 500Hz"],
)
def test_search(description):
    d = post("propose", description=description)
    assert "ngspice" in d["note"]
    b = post("generate", sheet=d["sheet"], auto=True, count=2)
    assert not b["report"]["schematic_parity"] and not b["report"]["unconnected_items"]
    assert not [v for v in b["report"]["violations"] if v["severity"] == "error"]


def test_active_models():
    board = (root / "examples/indicator.kicad_pcb").read_text()
    op = post(
        "simulate",
        board=board,
        fixture="junctions",
        source="VCC",
        probe="LED_A",
        volts=5,
        mode="op",
    )["rows"][0]
    assert 1.7 < op[1] < 2.2 and 0.005 < op[2] < 0.008
    rows = post("simulate", board=board, fixture="mosfet", volts=5, mode="dc")["rows"]
    assert rows[0][1] > 4.9 and rows[-1][1] < 0.3


def test_matched_pair():
    raw = (root / "examples/fanout.kicad_pcb").read_text()
    params = dict(
        board=raw,
        paired=True,
        stem="DATA",
        minimum=30,
        maximum=31,
        skew=0.01,
        width=0.25,
        gap=0.25,
        uncoupled=2,
    )
    d = post("pair", **params)
    assert not d["report"]["violations"], d["report"]
    assert len(d["lines"]) == 2 and all(
        t["length"] == pytest.approx(30.414214, abs=0.00001) for t in d["lines"]
    )
    reread = post("inspect", board=d["board"])
    assert len(reread["tracks"]) == 6 and not reread["report"]["unconnected_items"]
    fail = post("pair", **{**params, "uncoupled": 1})
    assert "board" not in fail and any(
        v["type"] == "diff_pair_uncoupled_length_too_long"
        for v in fail["report"]["violations"]
    )
    for patch in [dict(board=d["board"]), dict(gap=2), dict(stem="unknown")]:
        assert (
            "error"
            in client.post("/api", json={"action": "pair", **params, **patch}).json()
        )


@pytest.mark.parametrize("design", ["Uno ultrasonic alarm", "Uno motor driver"])
def test_robot_kit(design):
    d = post("propose", description=design)
    assert not [v for v in d["issues"] if v["severity"] == "error"]
    b = post("generate", sheet=d["sheet"], auto=True, count=2)
    assert not b["report"]["unconnected_items"] and not b["report"]["schematic_parity"]
    assert not [v for v in b["report"]["violations"] if v["severity"] == "error"]
    pins = {f["ref"]: {a["num"]: a["net"] for a in f["pads"]} for f in b["parts"]}
    if design.endswith("alarm"):
        assert pins["J3"] == {"1": "VCC", "2": "TRIG", "3": "ECHO", "4": "GND"}
    else:
        assert [pins["U1"][str(i)] for i in [1, 2, 7, 8, 16]] == [
            "ENA",
            "IN1",
            "IN2",
            "VCC",
            "VCC",
        ]


@pytest.mark.parametrize(
    "kind,card",
    [
        ("pnp", ".model example PNP(IS=1e-14\n+ BF=100)"),
        ("pmos", ".model example PMOS(level=1 vto=-1.5 kp=1m)"),
        ("diode", "* sample\n.model diode D(IS=2n N=1.8)"),
    ],
)
def test_imported_card(kind, card):
    board = (root / "examples/indicator.kicad_pcb").read_text()
    result = post("simulate", board=board, fixture=kind, model=card, mode="dc", volts=5)
    rows = result["rows"]
    assert ".model device" in result["deck"] and len(rows) == 101
    if kind == "diode":
        assert 0.5 < rows[-1][1] < 0.9
    else:
        assert rows[0][1] > 4.6 and rows[-1][1] < 0.1


@pytest.mark.parametrize(
    "text",
    [
        ".model x D(IS=1n)\n.end",
        ".include other.lib",
        ".model d D(IS=2n IS=3n)",
        ".model d D(IS=nan)",
    ],
)
def test_card_rejection(text):
    from simulation import model_card

    with pytest.raises(ValueError):
        model_card(text, "D")


def test_interactive_assembly():
    import base64, struct, json

    board = (root / "examples/indicator.kicad_pcb").read_text()
    d = post("assemblyView", board=board)
    data = base64.b64decode(d["model"])
    length = struct.unpack_from("<I", data, 12)[0]
    scene = json.loads(data[20 : 20 + length])
    assert d["components"] == 3 and {"R1", "D1", "J1"} <= {
        n.get("name") for n in scene["nodes"]
    }
    assert scene["meshes"] and not any("uri" in b for b in scene["buffers"])
