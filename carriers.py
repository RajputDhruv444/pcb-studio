"""Regulated 3.3 V UART carriers. Intended for engineering review."""

from pathlib import Path
import json
from uuid import uuid5
from sheet import part_spec, _emit
from design import p, blank, pt, library


def carrier(action, run, cli, process):
    audio = action == "audioS3"
    s3 = audio or action == "carrierS3"
    name = "ESP32-S3-WROOM-1" if s3 else "ESP32-WROOM-32E"
    parts = []
    positions = {}

    def add(ref, key, fp, value, nets, xy, loc):
        f, d, sym, pins = part_spec(key, fp)
        part = dict(
            key=key,
            ref=ref,
            value=value,
            x=xy[0],
            y=xy[1],
            nets={str(i + 1): v for i, v in enumerate(nets)},
            externalSupply=ref == "J1",
        )
        positions[ref] = loc
        parts.append((part, f, d, sym, pins))

    pins = [None] * (41 if s3 else 39)
    for n in [1, 40, 41] if s3 else [1, 15, 38, 39]:
        pins[n - 1] = "GND"
    for n, v in [
        (2, "VCC"),
        (3, "EN"),
        (27 if s3 else 25, "BOOT"),
        (37 if s3 else 35, "TX"),
        (36 if s3 else 34, "RX"),
        (4 if s3 else 26, "GPIO4"),
    ]:
        pins[n - 1] = v
    if audio:
        pins[4:8] = ["BCLK", "WS", "MIC_SD", "AMP_DIN"]
        add(
            "J3",
            "Connector_Generic:Conn_01x06",
            library["Header6"].replace("/", ":"),
            "INMP441 cable",
            ["VCC", "GND", "BCLK", "WS", "MIC_SD", "GND"],
            (220, 645),
            (24, 43),
        )
        add(
            "J4",
            "Connector_Generic:Conn_01x05",
            library["Header5"].replace("/", ":"),
            "MAX98357A cable",
            ["GND", "BCLK", "WS", "AMP_DIN", "VCC"],
            (670, 645),
            (73, 49),
        )
        add(
            "R3",
            "Device:R",
            "Resistor_SMD:R_0805_2012Metric",
            "100k",
            ["MIC_SD", "GND"],
            (440, 660),
            (30, 55),
        )
        for i, pos in enumerate([(28, 43), (68, 58)], 4):
            add(
                f"C{i}",
                "Device:C",
                "Capacitor_SMD:C_0805_2012Metric",
                "100nF",
                ["VCC", "GND"],
                (735 + (i - 4) * 140, 125),
                pos,
            )
    add(
        "U1",
        "RF_Module:" + name,
        "",
        name,
        pins,
        (510, 360),
        (50, 26.75 if s3 else 29.8),
    )
    add(
        "J1",
        "Connector_Generic:Conn_01x02",
        library["Header"].replace("/", ":"),
        "3V3 ONLY",
        ["VCC", "GND"],
        (110, 130),
        (28, 34),
    )
    add(
        "J2",
        "Connector_Generic:Conn_01x04",
        library["Header4"].replace("/", ":"),
        "UART 3V3",
        ["GND", "TX", "RX", "GPIO4"],
        (920, 270),
        (73, 36),
    )
    for i, (value, nets, pos) in enumerate(
        [
            ("100nF", ["VCC", "GND"], (38, 23)),
            ("10uF", ["VCC", "GND"], (34, 23)),
            ("1uF", ["EN", "GND"], (35, 31)),
        ],
        1,
    ):
        add(
            f"C{i}",
            "Device:C",
            "Capacitor_SMD:C_0805_2012Metric",
            value,
            nets,
            (125 + i * 120, 125),
            pos,
        )
    for i, (label, pos, sw) in enumerate(
        [("EN", (35, 27), (32, 48)), ("BOOT", (52, 46), (55, 50))], 1
    ):
        add(
            f"R{i}",
            "Device:R",
            "Resistor_SMD:R_0805_2012Metric",
            "10k",
            ["VCC", label],
            (120, 255 + i * 130),
            pos,
        )
        add(
            f"SW{i}",
            "Switch:SW_Push",
            "Button_Switch_THT:SW_PUSH_6mm",
            "RESET" if i == 1 else "BOOT",
            [label, "GND"],
            (865, 365 + i * 120),
            sw,
        )
    root, _, nets, issues = _emit(name, parts, run)
    b = blank(dict(w=60, h=44))
    b.GetDesignSettings().m_MinThroughDrill = p.FromMM(0.2)
    for part, f, d, _, _ in parts:
        ref = part["ref"]
        f.SetReference(ref)
        f.SetValue(part["value"])
        f.SetFPID(p.LIB_ID(*d["fp"].split(":", 1)))
        f.SetPath(p.KIID_PATH("/" + str(uuid5(root, ref))))
        f.SetPosition(pt(*positions[ref]))
        if ref == "U1":
            if not any(
                z.GetIsRuleArea() and z.GetDoNotAllowCopperPour() for z in f.Zones()
            ):
                raise ValueError("Missing antenna keepout")
            # Terminate side marks inside the PCB instead of plotting over the antenna overhang.
            for g in list(f.GraphicalItems()):
                if (
                    isinstance(g, p.PCB_SHAPE)
                    and g.GetLayer() == p.F_SilkS
                    and g.GetShape() == p.SHAPE_T_SEGMENT
                ):
                    a, z = g.GetStart(), g.GetEnd()
                    edge = p.FromMM(20.6)
                    if max(a.y, z.y) < edge:
                        g.SetLayer(p.F_Fab)
                    elif a.x == z.x:
                        if a.y < edge:
                            g.SetStart(p.VECTOR2I(a.x, edge))
                        if z.y < edge:
                            g.SetEnd(p.VECTOR2I(z.x, edge))
        b.Add(f)
        for pad in f.Pads():
            n = pad.GetNumber()
            if not n:
                continue
            pin = next(i for i in d["pins"] if i[0] == n)
            pad.SetPinFunction(pin[1])
            pad.SetPinType(pin[2])
            label = nets[ref, n].replace("/", "{slash}")
            item = b.FindNet(label)
            if not item:
                item = p.NETINFO_ITEM(b, label)
                b.Add(item)
            pad.SetNet(item)
    if not p.SaveBoard("board.kicad_pcb", b):
        raise ValueError("Cannot save carrier")
    path = Path("board.kicad_pro")
    project = json.loads(path.read_bytes())
    project["board"]["design_settings"]["rules"]["min_through_hole_diameter"] = 0.2
    path.write_text(json.dumps(project))
    from design import edit

    pcb = Path("board.kicad_pcb")
    routed = process(
        dict(
            action="route",
            board=pcb.read_text(encoding="utf8"),
            width=0.25,
            gap=0.2,
            via=0.65,
            hole=0.3,
        )
    )
    if not routed["tracks"]:
        raise ValueError("No carrier traces")
    board = p.LoadBoard(str(pcb))
    edit(
        board, dict(op="plane", net="GND", side="B.Cu", at=[20.5, 21], end=[79.5, 63.5])
    )
    if not p.ZONE_FILLER(board).Fill(board.Zones()) or not p.SaveBoard(str(pcb), board):
        raise ValueError("Carrier plane refill failed")
    cli("drc", "--schematic-parity", "--format", "json", "-o", "report.json")
    report = json.loads(Path("report.json").read_bytes())
    if (
        issues
        or report["schematic_parity"]
        or report["unconnected_items"]
        or any(v["severity"] == "error" for v in report["violations"])
    ):
        raise ValueError("Carrier checks failed. Do not fabricate.")
    Path("DRAFT.txt").write_text(
        f"""{name} UART evaluation carrier. NOT FOR FABRICATION without engineering review.
J1 pin 1 regulated 3.3 V only (external supply capable of at least 500 mA), pin 2 GND.
J2 1 GND, 2 module TX to adapter RX, 3 module RX to adapter TX, 4 GPIO4.
Use 3.3 V logic. Hold BOOT while pulsing RESET to enter UART download mode.
Review module variant, straps, reset timing, copper return paths, bulk capacitance under DC bias,
thermal pad, exposed antenna and enclosure clearance. Requires 0.20 mm finished drill capability.
Silkscreen is trimmed at the antenna edge. Re-check library differences before updating U1.
DRC warnings: {len(report["violations"])}. See report.json. No hardware or RF qualification.""",
        encoding="utf8",
    )
    if audio:
        with Path("DRAFT.txt").open("a", encoding="utf8") as guide:
            guide.write("""
Smart Hearing Aid starter architecture for bench signal processing only.
This is an I2S interface carrier, not a wearable or a medical device. Never drive
an earphone or test on a person. Use a dummy load and scope for initial testing.
Use external regulated 3.3 V sized for the combined peak loads. The module-only
500 mA minimum above excludes audio. Verify supply drops and trace ampacity.
Use short labelled cables, not direct module stacking. Verify breakout pin order.
J3 INMP441 breakout: 1 VDD, 2 GND, 3 SCK, 4 WS, 5 SD, 6 L/R (left, grounded).
J4 MAX98357A breakout: 1 GND, 2 BCLK, 3 LRC, 4 DIN, 5 VIN (3.3 V).
Require local bypass capacitors on each breakout and a defined amplifier mode.
Use differential speaker outputs on the amplifier only. Neither output is ground.
ESP32-S3 I2S master GPIO5 BCLK, GPIO6 WS, GPIO7 mic data, GPIO15 playback.
Start with 48 kHz stereo, 32-bit slots, 3.072 MHz BCLK, mute output at boot.
Processing chain to implement: left input, DC rejection, gain limiting, stereo
output. DSP, output protection, acoustic levels and timing are unqualified.
""")
    return dict(
        ready=True,
        erc=len(issues),
        drc=len(report["violations"]),
        opens=len(report["unconnected_items"]),
    )


def archive(target, process, run):
    """Download a review project without requiring a desktop editor."""
    from zipfile import ZipFile, ZIP_DEFLATED
    import base64

    if target not in ("carrier32", "carrierS3", "audioS3"):
        raise ValueError("Unknown module")
    result = process({"action": target})
    run(
        "kicad-cli",
        "sch",
        "export",
        "pdf",
        "-o",
        "schematic.pdf",
        str(Path("board.kicad_sch").resolve()),
    )
    with ZipFile("carrier.zip", "w", ZIP_DEFLATED) as z:
        for f in [
            "board.kicad_pro",
            "board.kicad_sch",
            "board.kicad_pcb",
            "schematic.pdf",
            "erc.json",
            "report.json",
            "nets.xml",
            "DRAFT.txt",
        ]:
            z.write(f)
    return dict(
        download=base64.b64encode(Path("carrier.zip").read_bytes()).decode(),
        erc=result["erc"],
        findings=result["drc"],
        opens=result["opens"],
    )
