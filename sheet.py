"""Flat-sheet compilation. The KiCad netlist is the authority for connectivity."""

import base64
import json
from pathlib import Path
import re
from uuid import uuid4, uuid5, NAMESPACE_URL
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from catalog import base, resolve
from design import blank, ident, net, p, place, pt
from schematic import definition

sch = "board.kicad_sch"


def read_nets(run):
    run(
        "kicad-cli",
        "sch",
        "export",
        "netlist",
        "--format",
        "kicadxml",
        "-o",
        "nets.xml",
        str(Path(sch).resolve()),
    )
    root = ET.parse("nets.xml")
    pins = {}
    for n in root.findall("nets/net"):
        for node in n.findall("node"):
            k = (node.get("ref"), node.get("pin"))
            if k in pins:
                raise ValueError("Ambiguous pin")
            pins[k] = n.get("name")
    return root, pins


def part_spec(key, fp):
    if not re.fullmatch(r"[\w+.-]+:[\w.+~-]+", key) or key.startswith("."):
        raise ValueError("Unsupported symbol name")
    f, d = resolve(key, fp)
    if d["reason"]:
        raise ValueError(d["reason"])
    symbol, pins = definition(key, flat=True)
    if (
        not 1 <= len(pins) <= 64
        or len({i[3] for i in pins}) != len(pins)
        or {i[3] for i in pins} != {a["num"] for a in d["pads"] if a["num"]}
    ):
        raise ValueError(
            "Requires a single unit with a unique number per pin and matching pads"
        )
    return f, d, symbol, pins


def validate_sheet(q):
    parts = q["parts"]
    if (
        q.get("version") != 1
        or not isinstance(parts, list)
        or not 1 <= len(parts) <= 25
    ):
        raise ValueError("Use 1–25 symbols on one sheet")
    refs = set()
    checked = []
    for part in parts:
        ref = ident(part["ref"])
        if not re.fullmatch("[A-Za-z]+[0-9]+", ref) or ref.upper() in refs:
            raise ValueError("Use unique references like R1")
        refs.add(ref.upper())
        if (
            not isinstance(part["value"], str)
            or not 1 <= len(part["value"]) <= 48
            or any(ord(c) < 32 for c in part["value"])
        ):
            raise ValueError("Invalid value")
        if part.get("angle", 0) not in [0, 90, 180, 270]:
            raise ValueError("Invalid rotation")
        if not (40 <= part["x"] <= 1060 and 40 <= part["y"] <= 740):
            raise ValueError("Outside A4 sheet")
        f, d, symbol, pins = part_spec(part["key"], part["fp"])
        names = {n: ident(label) for n, label in part["nets"].items()}
        if set(names) != {a[3] for a in pins}:
            raise ValueError(f"Connect or label every pin on {ref}")
        checked.append((part, f, d, symbol, pins))
    return checked


def compile_sheet(sheet, run):
    return _emit(sheet["id"], validate_sheet(sheet), run)


def _emit(identity, checked, run, *, unwired=False, block=None):
    root = uuid5(NAMESPACE_URL, "pcb-studio/" + str(identity)[:64])
    if block:
        block.build(root, checked)
    defs = {}
    objects = []
    expected = {}
    unused = set()
    for part, f, d, symbol, pins in checked:
        key, ref = part["key"], part["ref"]
        fp = d["fp"]
        instance = str(root)
        child = block and ref in block.refs
        if block:
            objects = block.child if child else block.parent
            if child:
                instance += "/" + str(block.block)
            new, fp = block.names[ref]
            symbol = symbol.replace('"' + key + '"', '"' + new + '"', 1)
            key = new
        defs[key] = symbol
        sid = uuid5(root, ref)
        x, y = part["x"] * 0.254, part["y"] * 0.254
        angle = int(part.get("angle", 0))
        mirrored = part.get("mirror", False)
        mirror = "(mirror y)" if mirrored else ""
        fields = ""
        for name, value, dx, dy in [
            ("Reference", ref, 5, -6),
            ("Value", part["value"], 5, 6),
            ("Footprint", fp, 0, 0),
        ]:
            hide = "(hide yes)" if name == "Footprint" else ""
            fields += f'(property "{name}" {json.dumps(value, ensure_ascii=False)} (at {x + dx:.4f} {y + dy:.4f} 0) (effects (font (size 1.27 1.27)){hide}))'
        numbers = "".join(
            f'(pin {json.dumps(num)} (uuid "{uuid5(sid, num)}"))' for *_, num in pins
        )
        objects.append(
            f'(symbol (lib_id "{key}")(at {x:.4f} {y:.4f} {angle}){mirror}(unit 1)(in_bom yes)(on_board yes)(uuid "{sid}"){fields}{numbers}(instances(project "board"(path "/{instance}"(reference "{ref}")(unit 1)))))'
        )
        if unwired:
            continue
        for dx, dy, orientation, num in pins:
            dx, dy = float(dx), -float(dy)
            for _ in range(angle // 90):
                dx, dy = dy, -dx
            if mirrored:
                dx = -dx
            label = part["nets"][num]
            if label is None:
                unused.add((ref, num))
                objects.append(
                    f'(no_connect (at {x + dx:.4f} {y + dy:.4f})(uuid "{uuid5(sid, "nc" + num)}"))'
                )
                continue
            expected[ref, num] = label
            if part.get("externalSupply"):
                if (
                    part["key"] != "Connector_Generic:Conn_01x02"
                    or ref != "J1"
                    or part["nets"] != {"1": "VCC", "2": "GND"}
                ):
                    raise ValueError(
                        "External power declaration requires J1 VCC and GND"
                    )
                defs["power:PWR_FLAG"] = definition("power:PWR_FLAG", flat=True)[0]
                flag = "#FLG0" + num
                objects.append(
                    f'(symbol (lib_id "power:PWR_FLAG")(at {x + dx:.4f} {y + dy:.4f} 0)(unit 1)(in_bom no)(on_board no)(uuid "{uuid5(root, flag)}")(property "Reference" "{flag}" (at {x + dx:.4f} {y + dy:.4f} 0)(effects(font(size 1 1))(hide yes)))(property "Value" "PWR_FLAG" (at {x + dx:.4f} {y + dy - 3:.4f} 0)(effects(font(size 1 1))))(pin "1"(uuid "{uuid4()}"))(instances(project "board"(path "/{instance}"(reference "{flag}")(unit 1)))))'
                )
            direction = (int(orientation) + angle + 180) % 360
            if mirrored:
                direction = (180 - direction) % 360
            if child and label in block.ports:
                objects.append(
                    f'(hierarchical_label "{label}"(shape bidirectional)(at {x + dx:.4f} {y + dy:.4f} {direction})(effects(font(size 1.27 1.27)))(uuid "{uuid4()}"))'
                )
                continue
            objects.append(
                f'(global_label "{label}"(shape bidirectional)(at {x + dx:.4f} {y + dy:.4f} {direction})(effects(font(size 1.27 1.27))(justify left))(uuid "{uuid4()}"))'
            )
    if block:
        block.write(defs)
    else:
        Path(sch).write_text(
            f'(kicad_sch(version 20250114)(generator "pcb_studio")(uuid "{root}")(paper "A4")(lib_symbols {"".join(defs.values())}){"".join(objects)}(sheet_instances(path "/"(page "1"))))',
            encoding="utf8",
        )
    _, actual = read_nets(run)
    if not unwired and (
        set(actual) != set(expected) | unused
        or any(actual[k] != v for k, v in expected.items())
        or any(not actual[k].startswith("unconnected-") for k in unused)
    ):
        raise ValueError(
            "KiCad topology differs. Separate overlapping pins and check orientations."
        )
    run(
        "kicad-cli",
        "sch",
        "erc",
        "--format",
        "json",
        "-o",
        "erc.json",
        str(Path(sch).resolve()),
    )
    erc = json.loads(Path("erc.json").read_bytes())
    issues = [v for group in erc["sheets"] for v in group["violations"]]
    return root, checked, actual, issues


def board_from(sheet, run):
    root, checked, nets, issues = compile_sheet(sheet, run)
    if any(i["severity"] == "error" for i in issues):
        raise ValueError("Resolve ERC errors first. Run Check sheet.")
    b = blank(sheet)
    for part, f, d, _, pins in checked:
        ref = part["ref"]
        f.SetReference(ref)
        f.SetValue(part["value"])
        f.SetFPID(p.LIB_ID(*d["fp"].split(":", 1)))
        f.SetPath(p.KIID_PATH("/" + str(uuid5(root, ref))))
        f.SetPosition(pt(25, 25))
        b.Add(f)
        for a in f.Pads():
            num = a.GetNumber()
            if num:
                a.SetNet(net(b, nets[ref, num]))
                pin = next(pin for pin in d["pins"] if pin[0] == num)
                a.SetPinFunction(pin[1])
                a.SetPinType(pin[2])
    place(b)
    if not p.SaveBoard("board.kicad_pcb", b):
        raise ValueError("PCB save failed")
    return Path("board.kicad_pcb").read_text()


def export_sheet(sheet, run):
    _, _, _, issues = compile_sheet(sheet, run)
    run(
        "kicad-cli", "sch", "export", "pdf", "-o", "sheet.pdf", str(Path(sch).resolve())
    )
    with ZipFile("sheet.zip", "w", ZIP_DEFLATED) as z:
        for name in [sch, "sheet.pdf", "nets.xml", "erc.json"]:
            z.write(name)
        z.writestr("sheet.json", json.dumps(sheet))
    return dict(
        download=base64.b64encode(Path("sheet.zip").read_bytes()).decode(),
        issues=issues,
    )


def import_copy(raw, run):
    if (
        not raw.lstrip().startswith("(kicad_sch")
        or re.search(r"\(\s*(sheet|image|embedded_files|bus|bus_entry|text_box)\s", raw)
        or "\0" in raw
    ):
        raise ValueError(
            "Only standalone flat schematics without buses, embeds or subsheets can be copied"
        )
    Path(sch).write_text(raw, encoding="utf8")
    doc, pins = read_nets(run)
    parts = []
    for i, item in enumerate(doc.findall("components/comp")):
        src = item.find("libsource")
        ref = item.get("ref")
        key = src.get("lib") + ":" + src.get("part")
        parts.append(
            dict(
                key=key,
                ref=ref,
                fp=item.findtext("footprint", ""),
                value=item.findtext("value", ""),
                nets={
                    n: value.removeprefix("/")
                    for (r, n), value in pins.items()
                    if r == ref
                },
                x=100 + 215 * (i % 5),
                y=90 + (i // 5) * 145,
                angle=0,
                mirror=False,
            )
        )
    sheet = dict(version=1, id=str(uuid4()), parts=parts, w=80, h=55)
    compile_sheet(sheet, run)
    return dict(sheet=sheet)


def module_draft(action, run, cli):
    """Native-only, deliberately unfinished. Never call the fabrication pipeline."""
    name, count, edge = {
        "esp32": ("ESP32-WROOM-32E", 39, 9.8),
        "esp32s3": ("ESP32-S3-WROOM-1", 41, 6.75),
    }[action]
    key = "RF_Module:" + name
    f, d, symbol, pins = part_spec(key, "")
    if len(pins) != count or not any(z.GetIsRuleArea() for z in f.Zones()):
        raise ValueError("Unexpected module or missing antenna keepout")
    part = dict(key=key, ref="U1", value=name, x=500, y=360)
    root, _, nets, issues = _emit(
        uuid4(), [(part, f, d, symbol, pins)], run, unwired=True
    )
    if set(nets) != {("U1", str(i)) for i in range(1, count + 1)}:
        raise ValueError("Missing module pin in KiCad XML")
    board = blank(dict(w=60, h=60))
    f.SetReference("U1")
    f.SetValue(name)
    f.SetFPID(p.LIB_ID(*d["fp"].split(":", 1)))
    f.SetPath(p.KIID_PATH("/" + str(uuid5(root, "U1"))))
    f.SetPosition(pt(50, 20 + edge))
    board.Add(f)
    for pad in f.Pads():
        number = pad.GetNumber()
        if not number:
            continue
        pin = next(i for i in d["pins"] if i[0] == number)
        pad.SetPinFunction(pin[1])
        pad.SetPinType(pin[2])
        # KiCad XML unescapes literal slashes in pin names.
        label = nets["U1", number].replace("/", "{slash}")
        item = board.FindNet(label)
        if not item:
            item = p.NETINFO_ITEM(board, label)
            board.Add(item)
        pad.SetNet(item)
    if not p.SaveBoard("board.kicad_pcb", board):
        raise ValueError("Could not save module")
    cli("drc", "--schematic-parity", "--format", "json", "-o", "report.json")
    report = json.loads(Path("report.json").read_bytes())
    if report["schematic_parity"]:
        raise ValueError("Module schematic and board differ")
    Path("DRAFT.txt").write_text(
        f"{name} U1 only. NOT FOR FABRICATION. {len(issues)} ERC and {len(report['violations'])} DRC findings.\n"
        "Review ERC and DRC reports. Design power, decoupling, EN, boot straps, programming and interfaces. "
        "Verify antenna clearance, thermal pad, drill rules and all connections with the exact manufacturer data sheet. "
        "Apply schematic changes with F8. No connectivity or RF qualification is implied.",
        encoding="utf8",
    )
    return dict(
        ready=True,
        module=name,
        pins=count,
        erc=len(issues),
        drc=len(report["violations"]),
    )
