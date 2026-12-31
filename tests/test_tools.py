import pytest
from fastapi.testclient import TestClient
from app import app, root


def call(action, **params):
    return TestClient(app).post("/api", json={"action": action, **params}).json()


@pytest.mark.parametrize(
    "expr,bits,code",
    [
        ("~(~a | ~b)", "0001", "08"),
        ("a | b", "0111", "32"),
        ("a ^ b", "0110", "86"),
        ("~(a & b)", "1110", "00"),
        ("~(a | b)", "1000", "02"),
    ],
)
def test_synthesis(expr, bits, code):
    hdl = (root / "logic/and.v").read_text().replace("a & b", expr)
    d = call("synthesize", hdl=hdl)
    assert "error" not in d, d
    assert d["vector"] == bits and d["cells"]
    part = next(p for p in d["sheet"]["parts"] if p["ref"] == "U1")
    assert part["value"] == "SN74LVC1G" + code + "DBVR"
    b = call("generate", sheet=d["sheet"], count=2, auto=True)
    assert not b["report"]["schematic_parity"] and not b["report"]["unconnected_items"]
    assert not [v for v in b["report"]["violations"] if v["severity"] == "error"]
    assert {
        a["num"]: a["net"] for f in b["parts"] if f["ref"] == "U1" for a in f["pads"]
    } == {"1": "A", "2": "B", "3": "GND", "4": "Y", "5": "VCC"}


def test_unsupported_hdl():
    for expr in ["a", "a + b", "a; endmodule"]:
        assert "error" in call(
            "synthesize", hdl=(root / "logic/and.v").read_text().replace("a & b", expr)
        )


@pytest.mark.parametrize("example", [1, 2, 3, 4, 5, 6])
def test_compile(example):
    d = call(
        "compileAVR", source=(root / "firmware/lab.c").read_text(), example=example
    )
    assert "error" not in d, d
    assert d["hex"] == (root / f"firmware/{example}.hex").read_text()


def test_reject():
    for source in ["#include <stdio.h>", 'int main(){asm("nop");}', "int main( {"]:
        assert "error" in call("compileAVR", source=source, example=1)


@pytest.mark.parametrize("cpu", ["esp32", "esp32s3"])
def test_xtensa(cpu):
    for step in (0, 7, 9):
        d = call("xtensa", cpu=cpu, step=step)
        assert d.get("serial") == f">{step}:{20 * step:03d}", d
    assert "error" in call("xtensa", cpu=cpu, step=10)


@pytest.mark.parametrize("cpu", ["esp32", "esp32s3"])
def test_position_sequence(cpu):
    def run(digits, limit):
        return call("xtensa", cpu=cpu, step=0, sequence=digits, limit=limit)

    assert run("999010", 37)["frames"] == [
        ">9:037",
        ">9:074",
        ">9:111",
        ">0:074",
        ">1:037",
        ">0:000",
    ]
    assert run("90" * 32, 180)["frames"] == [">9:180", ">0:000"] * 32
    for seq, limit in [("", 1), ("١", 1), ("0" * 65, 1), ("1", True), ("1", 181)]:
        assert "error" in run(seq, limit)


def test_full_adder():
    hdl = (root / "logic/adder.v").read_text()
    d = call("synthesize", hdl=hdl)
    assert d.get("vector") == "0010100110010111", d.get("error")
    assert len(d["cells"]) == 5 and "$enddefinitions" in d["vcd"]
    b = call("generate", sheet=d["sheet"], count=2, auto=True)
    assert not b.get("error"), b.get("error")
    assert not b["report"]["schematic_parity"] and not b["report"]["unconnected_items"]
    assert not [v for v in b["report"]["violations"] if v["severity"] == "error"]
    for part in d["sheet"]["parts"]:
        pads = next(f["pads"] for f in b["parts"] if f["ref"] == part["ref"])
        assert {p["num"]: p["net"] for p in pads} == part["nets"]
