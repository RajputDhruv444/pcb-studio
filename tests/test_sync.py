import base64, io, json, zipfile
from fastapi.testclient import TestClient
from app import app, root
from copy import deepcopy
import pytest


def call(action, **params):
    return TestClient(app).post("/api", json={"action": action, **params}).json()


@pytest.fixture(scope="module")
def fixture():
    s = json.loads((root / "desktop/indicator.json").read_text())
    b = call("generate", sheet=s, auto=True, count=2)
    assert b["tracks"]
    return s, b


def test_update(fixture):
    s, b = fixture
    revised = deepcopy(s)
    revised["parts"][0]["value"] = "510R"
    for part in revised["parts"]:
        part["nets"] = {
            k: ("RED" if v == "ANODE" else v) for k, v in part["nets"].items()
        }
    d = call("sync", board=b["board"], sheet=revised)
    assert "error" not in d, d
    assert len(d["changes"]) == 2 and not d["report"]["schematic_parity"]
    after = call("inspect", board=d["board"])
    assert sorted(after["tracks"], key=json.dumps) == sorted(
        [{**t, "net": "RED" if t["net"] == "ANODE" else t["net"]} for t in b["tracks"]],
        key=json.dumps,
    )
    assert [(p["ref"], p["at"], p["angle"]) for p in after["parts"]] == [
        (p["ref"], p["at"], p["angle"]) for p in b["parts"]
    ]
    archive = call("sheet", sheet=revised)["download"]
    source = (
        zipfile.ZipFile(io.BytesIO(base64.b64decode(archive)))
        .read("board.kicad_sch")
        .decode()
    )
    back = call("sync", board=d["board"], sheet=s, source=source)
    assert "error" not in back, back
    assert back["sheet"] == revised
    assert "error" in call("sync", board=b["board"], sheet=s, source=source)


def test_foreign(fixture):
    s, b = fixture
    assert "error" in call("sync", board=b["board"], sheet={**s, "id": "foreign"})


def test_topology_preview(fixture):
    s, b = fixture
    changed = deepcopy(s)
    led = next(p for p in changed["parts"] if p["ref"] == "D1")
    led["nets"]["1"], led["nets"]["2"] = led["nets"]["2"], led["nets"]["1"]
    params = dict(board=b["board"], sheet=changed)
    assert "error" in call("sync", **params)
    result = call("sync", reviewTopology=True, **params)
    assert "error" not in result, result.get("error")
    assert result["report"]["unconnected_items"]
    assert not result["report"]["schematic_parity"]
    after = call("inspect", board=result["board"])
    assert [(f["ref"], f["at"], f["angle"]) for f in b["parts"]] == [
        (f["ref"], f["at"], f["angle"]) for f in after["parts"]
    ]
    retained = [t for t in b["tracks"] if t["net"] == "VCC"]
    assert retained and sorted(after["tracks"], key=json.dumps) == sorted(
        retained, key=json.dumps
    )
    routed = call("route", board=result["board"], count=2)
    assert not routed["report"]["unconnected_items"]
    verified = call("sync", sheet=changed, board=routed["board"])
    assert verified["changes"] == [] and not verified["report"]["schematic_parity"]
