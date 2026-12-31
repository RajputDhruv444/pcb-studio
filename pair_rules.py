"""Generate a constrained KiCad 9 rule for an exact routed net pair."""

import re
from pathlib import Path


def prepare(board, q):
    stem = q.get("stem", "")
    if not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,47}", stem):
        raise ValueError("Use a simple net prefix such as DATA")
    nets = {stem + "_P", stem + "_N"}
    if not nets <= {t.GetNetname() for t in board.GetTracks()}:
        raise ValueError("Both _P and _N need routed copper")
    values = []
    for key in ["minimum", "maximum", "skew"]:
        v = str(q.get(key, ""))
        if not re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,4})?", v):
            raise ValueError("Use positive millimetres with up to four decimal places")
        values.append(float(v))
    low, high, skew = values
    if not 0 < low <= high or skew <= 0:
        raise ValueError("Invalid length or skew bounds")
    rule = f"""(version 1)
(rule "Studio {stem} lengths"
 (condition "A.NetName == '{stem}_P' || A.NetName == '{stem}_N'")
 (constraint length (min {low}mm) (max {high}mm))
 (constraint skew (max {skew}mm)))
"""
    Path("board.kicad_dru").write_text(rule, encoding="ascii")
    return rule


def route(board, q):
    """Add a symmetric 45-degree pair between aligned front copper pads."""
    import pcbnew as p

    stem = q["stem"]
    if not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,47}", stem):
        raise ValueError("Invalid pair name")
    names = [stem + "_P", stem + "_N"]
    width, gap, uncoupled = [float(q[k]) for k in ("width", "gap", "uncoupled")]
    if not (
        0.1 <= width <= 2
        and 0.1 <= gap <= 3
        and 0 < uncoupled <= 100
        and all(round(v, 4) == v for v in (width, gap, uncoupled))
    ):
        raise ValueError("Invalid width, gap or uncoupled length")
    if board.GetAreaCount() or any(t.GetNetname() in names for t in board.GetTracks()):
        raise ValueError("Requires an unrouted pair and no copper zones")
    pads = [[a for a in board.GetPads() if a.GetNetname() == name] for name in names]
    if any(
        len(group) != 2 or not all(a.IsOnLayer(p.F_Cu) for a in group) for group in pads
    ):
        raise ValueError("Each net needs two front copper pads")

    def pos(a):
        v = a.GetPosition()
        return (v.y, v.x) if vertical else (v.x, v.y)

    delta = pads[0][1].GetPosition() - pads[0][0].GetPosition()
    vertical = abs(delta.y) > abs(delta.x)
    paired = [sorted(map(pos, group)) for group in pads]
    lanes = []
    pitch = p.FromMM(width + gap)
    for (x, y), (u, v) in zip(*paired):
        if x != u or abs(y - v) <= pitch or (abs(y - v) - pitch) % 2:
            raise ValueError(
                "Pad rows must align with pitch greater than trace width + gap"
            )
        lanes.append((x, (y + v - pitch) // 2, (abs(y - v) - pitch) // 2))
    if (
        lanes[0][1] != lanes[1][1]
        or (paired[0][0][1] - paired[1][0][1]) * (paired[0][1][1] - paired[1][1][1])
        <= 0
    ):
        raise ValueError("Align pair centers and polarity")
    (left, lo, a), (right, _, z) = lanes
    if right - left - a - z < 2 * pitch:
        raise ValueError("Not enough room for a coupled section")
    lines = []
    for name, (start, end) in zip(names, paired):
        y = lo if start[1] < lo else lo + pitch
        path = [start, (left + a, y), (right - z, y), end]
        if vertical:
            path = [(y, x) for x, y in path]
        length = 0
        for first, last in zip(path, path[1:]):
            t = p.PCB_TRACK(board)
            t.SetLayer(p.F_Cu)
            t.SetNet(board.FindNet(name))
            t.SetWidth(p.FromMM(width))
            t.SetStart(p.VECTOR2I(*first))
            t.SetEnd(p.VECTOR2I(*last))
            board.Add(t)
            length += t.GetLength()
        lines.append(
            dict(
                name=name,
                length=p.ToMM(round(length)),
                points=[[p.ToMM(x), p.ToMM(y)] for x, y in path],
            )
        )
    rule = prepare(board, q)
    rule += f"""(rule "Studio {stem} pair"
 (condition "A.inDiffPair('{stem}')")
 (constraint track_width (min {width}mm) (max {width}mm))
 (constraint diff_pair_gap (min {gap}mm) (opt {gap}mm) (max {gap}mm))
 (constraint diff_pair_uncoupled (max {uncoupled}mm)))
"""
    Path("board.kicad_dru").write_text(rule, encoding="ascii")
    if not p.SaveBoard("board.kicad_pcb", board):
        raise ValueError("Could not stage the routed board")
    return rule, lines
