"""KiCad metric round-drill proof only. Never talks to a machine."""

import math, re
from pathlib import Path
import pcbnew as p


def drill(board, cli, q):
    edges = [a for a in board.GetDrawings() if a.GetLayer() == p.Edge_Cuts]
    if (
        len(edges) != 1
        or not isinstance(edges[0], p.PCB_SHAPE)
        or edges[0].GetShape() != p.SHAPE_T_RECT
        or board.GetCopperLayerCount() != 2
        or any(
            g.GetLayer() == p.Edge_Cuts
            for f in board.GetFootprints()
            for g in f.GraphicalItems()
        )
    ):
        raise ValueError("Use a single rectangular two-layer board")
    e = edges[0]
    left, right = sorted(p.ToMM(x.x) for x in [e.GetStart(), e.GetEnd()])
    top, bottom = sorted(p.ToMM(x.y) for x in [e.GetStart(), e.GetEnd()])
    if any(isinstance(t, p.PCB_VIA) for t in board.GetTracks()):
        raise ValueError("Via programs require separate qualification")
    expected = []
    for a in board.GetPads():
        size = a.GetDrillSize()
        if not size.x:
            continue
        if size.x != size.y or a.GetDrillShape() != p.PAD_DRILL_SHAPE_CIRCLE:
            raise ValueError("Slots unsupported")
        expected.append(
            tuple(
                round(v, 3)
                for v in (
                    p.ToMM(a.GetPosition().x) - left,
                    bottom - p.ToMM(a.GetPosition().y),
                    p.ToMM(size.x),
                )
            )
        )
    if not 1 <= len(expected) <= 1000:
        raise ValueError("Requires 1–1000 round holes")
    cli("export", "drill", "-o", "cam/")
    files = list(Path("cam").glob("*.drl"))
    if len(files) != 1:
        raise ValueError("Requires a single Excellon file")
    lines = files[0].read_text().splitlines()
    if not all(l in lines for l in ("METRIC", "G90", "G05", "M30")):
        raise ValueError("Expected absolute metric drill mode")
    tools = {}
    selected = None
    holes = []
    for line in lines:
        if line.startswith(";") or line in (
            "M48",
            "FMAT,2",
            "METRIC",
            "%",
            "G90",
            "G05",
            "M30",
        ):
            continue
        if m := re.fullmatch(r"(T\d+)C([0-9.]+)", line):
            tools[m[1]] = float(m[2])
        elif line in tools:
            selected = tools[line]
        elif selected and (m := re.fullmatch(r"X(-?[0-9.]+)Y(-?[0-9.]+)", line)):
            holes.append(
                (round(float(m[1]) - left, 3), round(bottom + float(m[2]), 3), selected)
            )
        else:
            raise ValueError("Unsupported drill operation")
    if sorted(holes) != sorted(expected):
        raise ValueError("Drill coordinates differ from KiCad pads")
    w, h = right - left, bottom - top
    for i, (x, y, d) in enumerate(holes):
        if min(x, y, w - x, h - y) <= d / 2 or any(
            math.hypot(x - a, y - b) <= (d + c) / 2 for a, b, c in holes[:i]
        ):
            raise ValueError("Drill collision or edge crossing")
    # Older callers use board-local coordinates. The desktop always supplies
    # the same stock margin to all three operations.
    margin = float(q.get("margin", 0))
    side = q.get("side", "front")
    if not math.isfinite(margin) or not 0 <= margin <= 30 or round(margin, 3) != margin:
        raise ValueError("Invalid stock margin")
    if side not in ("front", "back"):
        raise ValueError("Choose the stock face")
    holes = [
        (round(margin + (w - x if side == "back" else x), 6), round(margin + y, 6), d)
        for x, y, d in holes
    ]
    w, h = w + 2 * margin, h + 2 * margin
    result = dict(holes=holes, w=w, h=h, margin=margin, side=side)
    if "setup" not in q:
        return result
    cfg = q["setup"]

    def val(k):
        v = float(cfg[k])
        if not math.isfinite(v) or not 0.001 <= v <= 100000 or round(v, 3) != v:
            raise ValueError("Positive finite settings, up to three decimals")
        return v

    tool, xmax, ymax, zmax, safe, depth, limit, feed, rpm = map(
        val, ["tool", "x", "y", "z", "safe", "depth", "limit", "feed", "rpm"]
    )
    points = [(x, y) for x, y, d in holes if d == tool]
    thickness = p.ToMM(board.GetDesignSettings().GetBoardThickness())
    if (
        not points
        or xmax < w
        or ymax < h
        or safe > zmax
        or not thickness <= depth <= limit
        or not rpm.is_integer()
    ):
        raise ValueError(
            "Check drill size, envelope, RPM and through depth against board thickness and allowed depth"
        )
    program = [
        f"(EXPERIMENTAL DRY RUN - TOOL {tool} MM)",
        f"({side} DRILL MARGIN {margin} MM)",
        "G21 G90 G17 G94 G40 G49 G80 G54",
        f"G0 Z{safe}",
        f"M3 S{int(rpm)}",
    ]
    length = 0
    last = None
    for x, y in points:
        if last:
            length += math.dist(last, (x, y))
        last = (x, y)
        program.extend([f"G0 X{x} Y{y}", f"G1 Z-{depth} F{feed}", f"G0 Z{safe}"])
    result.update(
        program="\n".join(program + ["M5", "M30", ""]), travel=round(length, 3)
    )
    return result
