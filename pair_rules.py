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
