"""Create an independent hierarchical copy of a linked flat Studio project."""

from pathlib import Path
import re
from uuid import uuid5
from catalog import base
import pcbnew as p


class Block:
    def __init__(self, board, refs):
        self.board = board
        self.refs = set(refs)
        self.child = []
        self.parent = []

    def build(self, root, parts):
        self.block = uuid5(root, "Studio block")
        self.root = root
        selected = set()
        outside = set()
        fps = {}
        libs = {}
        self.names = {}
        footprints = {f.GetReference(): f for f in self.board.GetFootprints()}
        if (
            len(footprints) != len(parts)
            or not self.refs < footprints.keys()
            or not self.refs
        ):
            raise ValueError("Select some but not all components")
        for item, _, info, definition, _ in parts:
            ref = item["ref"]
            target = footprints.get(ref)
            uid = uuid5(root, ref)
            if target is None or target.GetPath().AsString() != "/" + str(uid):
                raise ValueError("Use a linked board generated from this sheet")
            if (
                target.GetValue() != item["value"]
                or str(target.GetFPID().GetLibNickname())
                + ":"
                + str(target.GetFPID().GetLibItemName())
                != info["fp"]
            ):
                raise ValueError("Synchronize values and footprint assignments first")
            if ref in self.refs:
                target.SetPath(p.KIID_PATH(f"/{self.block}/{uid}"))
                selected.update(item["nets"].values())
            else:
                outside.update(item["nets"].values())
            lib, key = item["key"].split(":")
            local = "Studio_" + lib
            libs.setdefault(local, {})[key] = definition.replace(
                '"' + item["key"] + '"', '"' + key + '"', 1
            )
            origin, name = info["fp"].split(":")
            if (
                not re.fullmatch(r"[A-Za-z0-9_.+-]+", name)
                or fps.setdefault(name, origin) != origin
            ):
                raise ValueError("Use uniquely named local footprint files")
            target.SetFPID(p.LIB_ID("Studio", name))
            self.names[ref] = (local + ":" + key, "Studio:" + name)
        self.ports = sorted(selected & outside)
        if not 1 <= len(self.ports) <= 18:
            raise ValueError("A block needs 1–18 shared port nets")
        if not p.SaveBoard("board.kicad_pcb", self.board):
            raise ValueError("Hierarchy PCB save failed")
        Path("Studio.pretty").mkdir()
        for name, lib in fps.items():
            filename = name + ".kicad_mod"
            (Path("Studio.pretty") / filename).write_bytes(
                (base / "footprints" / (lib + ".pretty") / filename).read_bytes()
            )
        table = []
        for name, defs in libs.items():
            Path(name + ".kicad_sym").write_text(
                '(kicad_symbol_lib (version 20241209)(generator "pcb_studio")'
                + "".join(defs.values())
                + ")",
                encoding="utf8",
            )
            table.append(
                f'(lib (name "{name}")(type "KiCad")(uri "${{KIPRJMOD}}/{name}.kicad_sym")(options "")(descr "Local Studio symbols"))'
            )
        Path("sym-lib-table").write_text(
            "(sym_lib_table (version 7)" + "".join(table) + ")"
        )
        Path("fp-lib-table").write_text(
            '(fp_lib_table (version 7)(lib (name "Studio")(type "KiCad")(uri "${KIPRJMOD}/Studio.pretty")(options "")(descr "Local Studio footprints")))'
        )
        Path("LIBRARIES.txt").write_text(
            "Project-local copies from KiCad 9 libraries. Copyright KiCad library contributors. CC BY-SA 4.0 with design exception. https://www.kicad.org/libraries/license/\nKeep the original Basic copy. This hierarchy is independent. Inspect port placement and local library edits before use.\n"
        )

    def write(self, defs):
        font = "(effects(font(size 1.27 1.27)))"
        pins = []
        for i, n in enumerate(self.ports):
            y = 45.72 + 7.62 * i
            pins.append(
                f'(pin "{n}" bidirectional (at 256.54 {y:.2f} 180){font}(uuid "{uuid5(self.block, n)}"))'
            )
            self.parent.append(
                f'(global_label "{n}"(shape bidirectional)(at 256.54 {y:.2f} 180){font}(uuid "{uuid5(self.block, "parent-" + n)}"))'
            )
        self.parent.append(f'''(sheet (at 256.54 38.1)(size 33.02 {7.62 * (len(pins) + 1):.2f})
        (stroke(width 0)(type default))(fill(color 0 0 0 0))(uuid "{self.block}")
        (property "Sheetname" "Circuit" (at 256.54 37 0){font})
        (property "Sheetfile" "circuit.kicad_sch" (at 256.54 {40 + 7.62 * (len(pins) + 1):.2f} 0){font})
        {"".join(pins)}(instances(project "board"(path "/{self.root}"(page "2")))))''')
        for name, uid, objects in [
            ("board", self.root, self.parent),
            ("circuit", uuid5(self.root, "circuit"), self.child),
        ]:
            instances = (
                '(sheet_instances(path "/"(page "1")))' if name == "board" else ""
            )
            Path(name + ".kicad_sch").write_text(
                f'(kicad_sch(version 20250114)(generator "pcb_studio")(uuid "{uid}")(paper "A4")(lib_symbols {"".join(defs.values())}){"".join(objects)}{instances})',
                encoding="utf8",
            )


def archive(q, process, run):
    from zipfile import ZipFile, ZIP_DEFLATED
    import base64, json

    if not q.get("children"):
        raise ValueError("Select a child group")
    status = process({**q, "action": "professional"}, children=q["children"])
    run(
        "kicad-cli",
        "sch",
        "export",
        "pdf",
        "-o",
        "schematic.pdf",
        str(Path("board.kicad_sch").resolve()),
    )
    files = [
        "board.kicad_pro",
        "board.kicad_pcb",
        "board.kicad_sch",
        "circuit.kicad_sch",
        "LIBRARIES.txt",
        "fp-lib-table",
        "sym-lib-table",
        "basic.pcbstudio",
        "schematic.pdf",
        "erc.json",
        "report.json",
        "nets.xml",
    ]
    with ZipFile("hierarchy.zip", "w", ZIP_DEFLATED) as z:
        for f in [
            *files,
            *Path(".").glob("Studio_*.kicad_sym"),
            *Path("Studio.pretty").glob("*.kicad_mod"),
        ]:
            z.write(f)
    erc = json.loads(Path("erc.json").read_bytes())
    return dict(
        download=base64.b64encode(Path("hierarchy.zip").read_bytes()).decode(),
        erc=sum(len(s["violations"]) for s in erc["sheets"]),
        opens=status["opens"],
        findings=status["findings"],
    )
