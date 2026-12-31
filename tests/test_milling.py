from fastapi.testclient import TestClient
from app import app, root

client = TestClient(app)
pair = (root / "examples/pair/pair.kicad_pcb").read_text()


def mill(raw=pair, **kw):
    setup = dict(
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
    )
    return client.post(
        "/api", json=dict(action="mill", setup={**setup, **kw}, board=raw)
    ).json()


def test_copper():
    d = mill()
    assert len(d["paths"]) == 2 and all(path[0] == path[-1] for path in d["paths"])
    assert "intersect" in mill(tool=0.3)["error"]
    assert "no copper" in mill(mode="back")["error"]
    for config in [
        dict(x=51),
        dict(z=1),
        dict(depth=0.3),
        dict(rpm="nan"),
        dict(margin=0.1),
    ]:
        assert "error" in mill(**config)


def test_tabs():
    data = mill(mode="outline", tool=1, depth=1.7, step=0.4)
    assert data["passes"] == 5 and len(data["paths"]) == 4
    assert data["paths"][0] == [[31, 3.5], [54.5, 3.5], [54.5, 14.5]]
    assert data["program"].count("G1 Z-1.7 ") == 4
    assert data["program"].endswith("M5\nM30\n")
    assert "error" in mill(mode="outline", tool=1, depth=1, step=0.2)


def test_mirror():
    raw = (root / "examples/indicator.kicad_pcb").read_text()
    b = client.post("/api", json=dict(board=raw, action="route", count=1)).json()
    back = mill(b["board"], mode="back")
    assert len(back["paths"]) == 6, back.get("error")
    for f in b["parts"]:
        for pad in f["pads"]:
            x, y = pad["at"]
            assert any(
                abs(
                    (min(t[0] for t in path) + max(t[0] for t in path)) / 2
                    - (65 - x + 4)
                )
                < 0.01
                and abs(
                    (min(t[1] for t in path) + max(t[1] for t in path)) / 2
                    - (50 - y + 4)
                )
                < 0.01
                for path in back["paths"]
            )


def test_registered_drill_faces():
    board = (root / "examples/indicator.kicad_pcb").read_text()
    setup = dict(
        tool=1, x=100, y=100, z=10, safe=4, depth=1.8, limit=2, feed=60, rpm=9000
    )

    def drill(side, margin, travel=100):
        return client.post(
            "/api",
            json=dict(
                action="drillProof",
                board=board,
                side=side,
                margin=margin,
                setup={**setup, "x": travel},
            ),
        ).json()

    local = drill("front", 0)
    front = drill("front", 4.5)
    rear = drill("back", 4.5)
    assert front["w"] == local["w"] + 9
    for (x, y, d), (a, b, _), (r, s, _) in zip(
        local["holes"], front["holes"], rear["holes"], strict=True
    ):
        assert round(x + 4.5, 6) == a and round(y + 4.5, 6) == b == s
        assert round(a + r, 6) == round(front["w"], 6)
        if d == 1:
            assert f"G0 X{r} Y{s}" in rear["program"]
    assert "error" in drill("front", 4.5, local["w"])
    assert "error" in drill("back", -1)
