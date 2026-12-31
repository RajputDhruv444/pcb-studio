"""Experimental NC for one rectangular workpiece. Geometry uses KiCad nanometres."""

import math, json
from pathlib import Path
import pcbnew as p
import pyclipper as clip

MM = 1000000


def offset(paths, amount, closed=True):
    op = clip.PyclipperOffset(arc_tolerance=500)
    op.AddPaths(
        paths, clip.JT_ROUND, clip.ET_CLOSEDPOLYGON if closed else clip.ET_CLOSEDLINE
    )
    return op.Execute(amount)


def intersection(a, b):
    op = clip.Pyclipper()
    op.AddPaths(a, clip.PT_SUBJECT, True)
    op.AddPaths(b, clip.PT_CLIP, True)
    return op.Execute(clip.CT_INTERSECTION, clip.PFT_NONZERO, clip.PFT_NONZERO)


def geometry(board, left, bottom, layer):
    nets = {}
    if board.GetAreaCount() or any(list(f.Zones()) for f in board.GetFootprints()):
        raise ValueError("Planes and rule areas require a CAM workstation")
    for f in board.GetFootprints():
        if (
            f.Reference().GetLayer() == layer
            or f.Value().GetLayer() == layer
            or any(g.GetLayer() == layer for g in f.GraphicalItems())
        ):
            raise ValueError("Footprint copper graphics unsupported")
    if any(g.GetLayer() == layer for g in board.GetDrawings()):
        raise ValueError("Copper graphics unsupported")
    for item in [*board.GetPads(), *board.GetTracks()]:
        if isinstance(item, p.PCB_VIA):
            raise ValueError("Vias unsupported")
        if not item.IsOnLayer(layer):
            continue
        if not item.GetNetname():
            raise ValueError("Unassigned copper")
        poly = p.SHAPE_POLY_SET()
        item.TransformShapeToPolygon(poly, layer, 0, 1000, p.ERROR_OUTSIDE)
        if poly.OutlineCount() != 1 or poly.HasHoles():
            raise ValueError("Unsupported copper contour")
        line = poly.COutline(0)
        pts = []
        for i in range(line.PointCount()):
            a = line.CPoint(i)
            pts.append((a.x - left, bottom - a.y))
        if not clip.Orientation(pts):
            pts.reverse()
        nets.setdefault(item.GetNetname(), []).append(pts)
    if len(nets) > 64 or sum(map(len, nets.values())) > 1000:
        raise ValueError("Use 1–64 nets and at most 1000 copper items")
    return nets


def plan(board, cli, q):
    edges = [e for e in board.GetDrawings() if e.GetLayer() == p.Edge_Cuts]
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
        raise ValueError(
            "Requires a single rectangular two-layer board without cutouts"
        )
    e = edges[0]
    left, right = sorted((e.GetStart().x, e.GetEnd().x))
    top, bottom = sorted((e.GetStart().y, e.GetEnd().y))
    w, h = right - left, bottom - top

    def mm(key, limit):
        v = float(q[key])
        if not math.isfinite(v) or not 0 < v <= limit or round(v, 3) != v:
            raise ValueError(f"Invalid {key} (maximum {limit})")
        return v

    tool = mm("tool", 3)
    radius = round(tool * MM / 2)
    margin = mm("margin", 30)
    safe = mm("safe", 25)
    depth = mm("depth", 5)
    step = mm("step", 1)
    feed = mm("feed", 1500)
    plunge = mm("plunge", 500)
    rpm = mm("rpm", 60000)
    mode = q["mode"]
    if (
        mode not in ("front", "back", "outline")
        or tool < 0.1
        or not rpm.is_integer()
        or step > depth
        or math.ceil(depth / step) > 30
        or plunge > feed
    ):
        raise ValueError("Check cutter, operation, plunge, RPM and pass depth")
    if (
        margin < tool + 1
        or w / MM + 2 * margin > mm("x", 2000)
        or h / MM + 2 * margin > mm("y", 2000)
        or safe > mm("z", 200)
        or depth > mm("limit", 10)
    ):
        raise ValueError("Stock or motion exceeds specified work envelope")
    cli("drc", "--format", "json", "-o", "mill.json")
    report = json.loads(Path("mill.json").read_bytes())
    if report["unconnected_items"] or any(
        i["severity"] == "error" for i in report["violations"]
    ):
        raise ValueError("Resolve DRC errors and open connections first")
    paths = []
    thickness = board.GetDesignSettings().GetBoardThickness() / MM
    if mode == "outline":
        if (
            not thickness <= depth <= thickness + 0.3
            or min(w, h) < 15 * MM
            or tool < 0.6
        ):
            raise ValueError(
                "Outline requires a through depth, ≥0.6 mm tool and ≥15 mm sides"
            )
        for layer in (p.F_Cu, p.B_Cu):
            for polys in geometry(board, left, bottom, layer).values():
                if any(
                    min(x, y, w - x, h - y) < 200000 for poly in polys for x, y in poly
                ):
                    raise ValueError("Copper too close to edge")
        # Four uncut 3 mm bridges. Each open path routes one outside corner.
        d = radius + 1500000
        a, b = w // 2, h // 2
        paths = [
            [(a + d, -radius), (w + radius, -radius), (w + radius, b - d)],
            [(w + radius, b + d), (w + radius, h + radius), (a + d, h + radius)],
            [(a - d, h + radius), (-radius, h + radius), (-radius, b + d)],
            [(-radius, b - d), (-radius, -radius), (a - d, -radius)],
        ]
    else:
        if depth > 0.15 or depth >= thickness:
            raise ValueError(
                "Isolation depth must be ≤0.15 mm and less than stock thickness"
            )
        nets = geometry(board, left, bottom, p.F_Cu if mode == "front" else p.B_Cu)
        if not nets:
            raise ValueError("Selected face has no copper")
        copper = [poly for group in nets.values() for poly in group]
        for name, polys in nets.items():
            loops = offset(polys, radius + 10000)
            if not loops:
                raise ValueError("No isolation contours")
            swept = offset(loops, radius + 2000, False)
            if not swept or intersection(swept, copper):
                raise ValueError(f"Cutter would intersect copper near {name}")
            for loop in loops:
                if any(min(x, y, w - x, h - y) <= radius for x, y in loop):
                    raise ValueError("Isolation cutter exceeds board edge")
                paths.append(loop + [loop[0]])
    if sum(map(len, paths)) * math.ceil(depth / step) > 30000:
        raise ValueError("Toolpath exceeds preview limit")
    coords = [
        [
            [
                round((w - x if mode == "back" else x) / MM + margin, 6),
                round(y / MM + margin, 6),
            ]
            for x, y in path
        ]
        for path in paths
    ]
    code = [
        "(EXPERIMENTAL DRY RUN ONLY)",
        f"({mode} TOOL {tool} MM MARGIN {margin} MM)",
        "G21 G90 G17 G94 G40 G49 G80 G54",
        f"G0 Z{safe}",
        f"M3 S{int(rpm)}",
    ]
    passes = math.ceil(depth / step)
    for i in range(1, passes + 1):
        for path in coords:
            x, y = path[0]
            code.extend(
                [f"G0 X{x} Y{y}", f"G1 Z-{min(depth, round(i * step, 3))} F{plunge}"]
            )
            code.extend(f"G1 X{x} Y{y} F{feed}" for x, y in path[1:])
            code.append(f"G0 Z{safe}")
    return dict(
        paths=coords,
        passes=passes,
        w=w / MM,
        h=h / MM,
        margin=margin,
        mode=mode,
        tool=tool,
        program="\n".join(code + ["M5", "M30", ""]),
        warnings=[v["description"] for v in report["violations"]],
    )
