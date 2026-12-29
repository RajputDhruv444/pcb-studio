import pcbnew as p
import os, re
from pathlib import Path

library = {
    "Resistor": "Resistor_THT/R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal",
    "Capacitor": "Capacitor_THT/C_Disc_D10.0mm_W2.5mm_P5.00mm",
    "Inductor": "Inductor_THT/L_Axial_L11.0mm_D4.5mm_P15.24mm_Horizontal_Fastron_MECC",
    "Diode": "Diode_THT/D_DO-35_SOD27_P10.16mm_Horizontal",
    "LED": "LED_THT/LED_D5.0mm",
    "TO92": "Package_TO_SOT_THT/TO-92_Inline",
    "TO220": "Package_TO_SOT_THT/TO-220-3_Vertical",
    **{
        f"Header{n}": f"Connector_PinHeader_2.54mm/PinHeader_1x0{n}_P2.54mm_Vertical"
        for n in range(3, 7)
    },
    "DIP8": "Package_DIP/DIP-8_W7.62mm",
    "Switch": "Button_Switch_THT/SW_PUSH_6mm",
    "Header": "Connector_PinHeader_2.54mm/PinHeader_1x02_P2.54mm_Vertical",
}


def pt(x, y):
    if not all(-500 <= v <= 500 for v in (x, y)):
        raise ValueError("Outside workspace")
    return p.VECTOR2I(p.FromMM(x), p.FromMM(y))


def blank(q):
    w, h = float(q["w"]), float(q["h"])
    if not (10 <= w <= 300 and 10 <= h <= 250):
        raise ValueError("Board must be 10–300 by 10–250 mm")
    b = p.BOARD()
    b.SetCopperLayerCount(2)
    e = p.PCB_SHAPE(b)
    e.SetShape(p.SHAPE_T_RECT)
    e.SetLayer(p.Edge_Cuts)
    e.SetStart(pt(20, 20))
    e.SetEnd(pt(20 + w, 20 + h))
    e.SetWidth(p.FromMM(0.05))
    b.Add(e)
    return b


def ident(s):
    if not re.fullmatch("[A-Za-z0-9_+.-]{1,32}", s):
        raise ValueError("Use short alphanumeric references and net names")
    return s


def net(b, s):
    return b.FindNet(ident(s)) or addnet(b, s)


def addnet(b, s):
    n = p.NETINFO_ITEM(b, s)
    b.Add(n)
    return n


def add(b, kind, ref, value, x, y, nets):
    lib, name = library[kind].split("/")
    path = Path(
        os.environ.get("KICAD9_FOOTPRINT_DIR", "/usr/share/kicad/footprints")
    ) / (lib + ".pretty")
    f = p.FootprintLoad(str(path), name)
    if not f:
        raise ValueError("Install KiCad 9 footprint libraries")
    if b.FindFootprintByReference(ref):
        raise ValueError("Duplicate reference")
    f.SetReference(ident(ref))
    f.SetValue(value[:48])
    f.SetPosition(pt(x, y))
    f.SetFPID(p.LIB_ID(lib, name))
    b.Add(f)
    for pad in f.Pads():
        s = nets.get(pad.GetNumber())
        if s:
            pad.SetNet(net(b, s))


def place(b):
    box = b.GetBoardEdgesBoundingBox()
    fixed = [f for f in b.GetFootprints() if f.IsLocked()]
    pending = [f for f in b.GetFootprints() if not f.IsLocked()]
    if (
        len(pending) > 60
        or b.GetAreaCount()
        or b.GetTracks()
        or len([e for e in b.GetDrawings() if e.GetLayer() == p.Edge_Cuts]) != 1
        or not any(
            e.GetLayer() == p.Edge_Cuts and e.GetShape() == p.SHAPE_T_RECT
            for e in b.GetDrawings()
        )
    ):
        raise ValueError(
            "Placement needs one rectangular outline, ≤60 movable parts, no zones or tracks"
        )

    def names(f):
        return {a.GetNetname() for a in f.Pads()} - {""}

    while pending:
        f = max(pending, key=lambda t: sum(len(names(t) & names(u)) for u in fixed))
        neighbors = [u.GetPosition() for u in fixed if names(f) & names(u)] or [
            box.Centre()
        ]
        obstacles = [u.GetBoundingBox(True, False) for u in fixed]
        points = [
            (x, y)
            for x in range(int(p.ToMM(box.GetX())) + 2, int(p.ToMM(box.GetRight())), 2)
            for y in range(int(p.ToMM(box.GetY())) + 2, int(p.ToMM(box.GetBottom())), 2)
        ]
        if str(f.GetFPID().GetLibNickname()).startswith("Connector"):
            neighbors = [pt(p.ToMM(box.GetLeft()), p.ToMM(box.Centre().y))]
        points.sort(
            key=lambda a: sum(
                abs(a[0] - p.ToMM(v.x)) + abs(a[1] - p.ToMM(v.y)) for v in neighbors
            )
        )
        for x, y in points:
            f.SetPosition(pt(x, y))
            rect = f.GetBoundingBox(True, False)
            rect.Inflate(p.FromMM(1))
            if box.Contains(rect) and not any(rect.Intersects(o) for o in obstacles):
                break
        else:
            raise ValueError("No placement found. Enlarge board.")
        pending.remove(f)
        fixed.append(f)


def edit(b, q):
    op = q["op"]
    if op == "add":
        add(b, q["kind"], q["ref"], q["value"], *q["at"], {})
    elif op == "library":
        from catalog import resolve

        f, info = resolve(q["key"], q.get("override", ""))
        if info["reason"]:
            raise ValueError(info["reason"])
        ref = ident(q["ref"])
        if b.FindFootprintByReference(ref):
            raise ValueError("Duplicate reference")
        f.SetReference(ref)
        f.SetFPID(p.LIB_ID(*info["fp"].split(":", 1)))
        f.SetValue(q["key"].split(":", 1)[1])
        f.SetPosition(pt(*q["at"]))
        for pad in f.Pads():
            for n, label, kind, *_ in info["pins"]:
                if pad.GetNumber() == n:
                    pad.SetPinFunction(label)
                    pad.SetPinType(kind)
                    break
        b.Add(f)
    elif op == "place":
        place(b)
    elif op == "wire":
        if b.GetTracks() or b.GetAreaCount():
            raise ValueError("Connect pins before adding copper")
        pads = []
        for ref, num in q["pair"]:
            f = b.FindFootprintByReference(ref)
            pads.extend(a for a in f.Pads() if a.GetNumber() == num)
        names = {a.GetNetname() for a in pads} - {""}
        if len(names) > 1:
            raise ValueError("Different named nets. Reassign pins explicitly.")
        n = net(b, next(iter(names), q["net"]))
        for pad in pads:
            pad.SetNet(n)
    elif op in ["plane", "keepout"]:
        x, y = q["at"]
        u, v = q["end"]
        if min(abs(u - x), abs(v - y)) < 1:
            raise ValueError("Minimum zone dimension 1 mm")
        z = p.ZONE(b)
        z.SetLayer({"F.Cu": p.F_Cu, "B.Cu": p.B_Cu}[q["side"]])
        chain = p.SHAPE_LINE_CHAIN()
        for point in [pt(x, y), pt(u, y), pt(u, v), pt(x, v)]:
            chain.Append(point)
        chain.SetClosed(True)
        z.AddPolygon(chain)
        if op == "keepout":
            z.SetIsRuleArea(True)
            z.SetDoNotAllowTracks(True)
            z.SetDoNotAllowVias(True)
            z.SetDoNotAllowCopperPour(True)
            z.SetDoNotAllowFootprints(True)
        else:
            if not b.FindNet(ident(q["net"])):
                raise ValueError("Select existing plane net")
            z.SetNet(b.FindNet(q["net"]))
        b.Add(z)
    elif op in ["track", "via"]:
        t = p.PCB_TRACK(b) if op == "track" else p.PCB_VIA(b)
        t.SetNet(net(b, q["net"]))
        t.SetStart(pt(*q["at"]))
        if op == "via":
            t.SetPosition(pt(*q["at"]))
            t.SetLayerPair(p.F_Cu, p.B_Cu)
            t.SetDrill(p.FromMM(0.4))
            t.SetWidth(p.FromMM(0.8))
        else:
            t.SetEnd(pt(*q["end"]))
            t.SetLayer({"F.Cu": p.F_Cu, "B.Cu": p.B_Cu}[q["side"]])
            if not 0.15 <= q["width"] <= 5:
                raise ValueError("Invalid trace width")
            t.SetWidth(p.FromMM(q["width"]))
        b.Add(t)
    else:
        f = b.FindFootprintByReference(q["ref"])
        if not f:
            raise ValueError("Select component")
        if op == "lock":
            f.SetLocked(not f.IsLocked())
        elif f.IsLocked():
            raise ValueError("Unlock part first")
        elif op == "move":
            f.SetPosition(pt(*q["at"]))
        elif op == "rotate":
            f.SetOrientationDegrees(f.GetOrientationDegrees() + 90)
        elif op == "value":
            f.SetValue(q["value"][:48])
        elif op == "pin":
            if b.GetTracks() or b.GetAreaCount():
                raise ValueError("Assign nets before routing")
            for pad in f.Pads():
                if pad.GetNumber() == q["pin"]:
                    pad.SetNet(net(b, q["net"]))
        else:
            raise ValueError("Unknown edit")
