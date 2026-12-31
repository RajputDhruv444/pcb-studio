"""Small curated KiCad 9 schematic writer with independent connectivity check."""

from pathlib import Path
from catalog import base
from uuid import uuid4
from xml.etree import ElementTree
import json, re, zipfile, base64
from design import library, ident

symbols = {
    library[k].replace("/", ":"): v
    for k, v in {
        "Resistor": "Device:R",
        "Capacitor": "Device:C",
        "LED": "Device:LED",
        "Diode": "Device:D",
        "Inductor": "Device:L",
        "Header": "Connector_Generic:Conn_01x02",
    }.items()
}


def definition(name, flat=False):
    lib, key = name.split(":")
    data = Path(base / "symbols", lib + ".kicad_sym").read_text()
    start = data.index('\n\t(symbol "' + key + '"')
    text = data[start : data.index("\n\t)", start) + 3].replace(
        '"' + key + '"', '"' + name + '"', 1
    )
    pins = re.findall(
        r'\(pin \w+ \w+\s+\(at ([-.\d]+) ([-.\d]+) (\d+)\).*?\(number "(\d+)"',
        text,
        re.S,
    )
    if flat and ("(extends " in text or re.search(r'_[2-9]_\d"', text)):
        raise ValueError("Choose a direct single-unit symbol")
    if not flat and len(pins) != 2:
        raise ValueError("Unsupported symbol definition " + name)
    return text, pins


def schematic(b, run):
    root = uuid4()
    definitions = {}
    entries = []
    expected = set()
    font = "(effects (font (size 1.27 1.27)))"
    if not 1 <= len(b.GetFootprints()) <= 25:
        raise ValueError("Schematic requires 1–25 curated parts")
    for i, f in enumerate(b.GetFootprints()):
        fp = str(f.GetFPID().GetLibNickname()) + ":" + str(f.GetFPID().GetLibItemName())
        if fp not in symbols:
            raise ValueError("No verified symbol for " + fp)
        ref = ident(f.GetReference())
        name = symbols[fp]
        if name not in definitions:
            definitions[name] = definition(name)
        x = 25.4 + 50.8 * (i % 5)
        y = 25.4 + 35.56 * (i // 5)
        nets = {a.GetNumber(): ident(a.GetNetname()) for a in f.Pads()}
        entries.append(f'''(symbol (lib_id "{name}") (at {x} {y} 0) (unit 1)
  (in_bom yes)(on_board yes)(uuid "{uuid4()}")
  (property "Reference" "{ref}" (at {x + 6.35} {y - 5.08} 0) {font})
  (property "Value" {json.dumps(f.GetValue(), ensure_ascii=False)} (at {x + 6.35} {y + 5.08} 0) {font})
  (property "Footprint" "{fp}" (at {x} {y} 0) (effects (font(size 1 1))(hide yes)))
  (pin "1"(uuid "{uuid4()}"))(pin "2"(uuid "{uuid4()}"))
  (instances (project "board" (path "/{root}" (reference "{ref}") (unit 1)))))''')
        for dx, dy, angle, num in definitions[name][1]:
            n = nets[num]
            expected.add((ref, num, n))
            entries.append(
                f'(label "{n}" (at {x + float(dx):.3f} {y - float(dy):.3f} {(int(angle) + 180) % 360}) (effects(font(size 1.27 1.27))(justify left bottom))(uuid "{uuid4()}"))'
            )
    sch = "board.kicad_sch"
    Path(sch).write_text(
        f'(kicad_sch(version 20250114)(generator "pcb_studio")(uuid "{root}")(paper "A4")(lib_symbols '
        + "".join(d[0] for d in definitions.values())
        + ")"
        + "".join(entries)
        + f'(sheet_instances(path "/" (page "1"))))'
    )
    run(
        "kicad-cli",
        "sch",
        "export",
        "netlist",
        "--format",
        "kicadxml",
        "-o",
        "nets.xml",
        sch,
    )
    actual = {
        (node.get("ref"), node.get("pin"), net.get("name").removeprefix("/"))
        for net in ElementTree.parse("nets.xml").findall("nets/net")
        for node in net.findall("node")
    }
    if actual != expected:
        raise ValueError("Schematic connectivity did not match PCB. Export stopped.")
    run("kicad-cli", "sch", "erc", "--format", "json", "-o", "erc.json", sch)
    return [sch, "nets.xml", "erc.json"]


def download(b, run):
    with zipfile.ZipFile("circuit.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for path in schematic(b, run):
            z.write(path)
    return dict(download=base64.b64encode(Path("circuit.zip").read_bytes()).decode())
