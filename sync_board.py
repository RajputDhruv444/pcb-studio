"""Conservative updates of Studio-originated flat projects in a private job."""

import json
import re
from pathlib import Path
from uuid import uuid5
import pcbnew as p
from design import net
from sheet import compile_sheet, read_nets, sch


def synchronize(board, q, run, cli):
    sheet = q["sheet"]
    changes = []
    native = q.get("source")
    if native is not None:
        if (
            not native.lstrip().startswith("(kicad_sch")
            or re.search(r"\(\s*(sheet|bus|bus_entry|image|embedded_files)\s", native)
            or "\0" in native
        ):
            raise ValueError("Return only a standalone Studio schematic")
        Path(sch).write_text(native, encoding="utf8")
        doc, nets = read_nets(run)
        components = doc.findall("components/comp")
        lookup = {c.get("ref"): c for c in components}
        if len(components) != len(sheet["parts"]) or len(lookup) != len(components):
            raise ValueError("Native component set changed")
        for item in sheet["parts"]:
            ref = item["ref"]
            c = lookup.get(ref)
            if c is None or c.findtext("footprint") != item["fp"]:
                raise ValueError(f"{ref} native footprint or reference changed")
            src = c.find("libsource")
            if src.get("lib") + ":" + src.get("part") != item["key"]:
                raise ValueError(f"{ref} symbol changed")
            values = dict(
                value=c.findtext("value"),
                nets={n: v for (r, n), v in nets.items() if r == ref},
            )
            for k, new in values.items():
                if item[k] != new:
                    changes.append(f"{ref} {k}: {item[k]} → {new}")
                    item[k] = new
        cli("drc", "--schematic-parity", "--format", "json", "-o", "native.json")
        original = json.loads(Path("native.json").read_bytes())
        if original["schematic_parity"]:
            raise ValueError("Native files disagree. Apply F8 and save both editors.")
        run(
            "kicad-cli",
            "sch",
            "erc",
            "--format",
            "json",
            "-o",
            "native-erc.json",
            str(Path(sch).resolve()),
        )
        if any(
            v["severity"] == "error"
            for g in json.loads(Path("native-erc.json").read_bytes())["sheets"]
            for v in g["violations"]
        ):
            raise ValueError("Resolve native ERC errors first")
    root, checked, target, issues = compile_sheet(sheet, run)
    if any(i["severity"] == "error" for i in issues):
        raise ValueError("Resolve ERC errors first")
    parts = {f.GetReference(): f for f in board.GetFootprints()}
    if len(parts) != len(checked) or len(parts) != len(list(board.GetFootprints())):
        raise ValueError(
            "Component set changed. Use the native editor for additions or removal."
        )
    old_pins, new_pins, pads = {}, {}, []
    for item, _, info, _, _ in checked:
        ref = item["ref"]
        f = parts.get(ref)
        if f is None or f.GetPath().AsString() != "/" + str(uuid5(root, ref)):
            raise ValueError(f"{ref} is not linked to this sheet")
        if (
            str(f.GetFPID().GetLibNickname()) + ":" + str(f.GetFPID().GetLibItemName())
            != info["fp"]
        ):
            raise ValueError(f"{ref} footprint changed")
        if f.GetValue() != item["value"]:
            changes.append(f"{ref}: {f.GetValue()} → {item['value']}")
            f.SetValue(item["value"])
        for pad in f.Pads():
            num = pad.GetNumber()
            if not num:
                continue
            old = pad.GetNetname()
            new = target.get((ref, num))
            if not old or not new:
                raise ValueError("Every numbered pad needs a linked net")
            pin = (ref, num)
            old_pins.setdefault(old, set()).add(pin)
            new_pins.setdefault(new, set()).add(pin)
            pads.append((pad, pin, old, new))

    # Match complete pin groups, including net swaps. Only groups whose
    # membership changed need their copper removed from the candidate.
    groups = {frozenset(pins): name for name, pins in new_pins.items()}
    mapping = {name: groups.get(frozenset(pins)) for name, pins in old_pins.items()}
    affected = {name for name, dest in mapping.items() if dest is None}
    renames = {name: dest for name, dest in mapping.items() if dest and name != dest}
    if affected or renames:
        if native is not None:
            raise ValueError("Apply F8 in the native project and save both editors")
        if board.GetAreaCount() or any(
            board.FindNet(v) and v not in old_pins for v in new_pins
        ):
            raise ValueError("Review zones and existing nets in the native editor")
        if affected and q.get("reviewTopology") is not True:
            raise ValueError(
                "Review pin changes separately before clearing affected routing"
            )
        changes.extend(f"Net {k} → {v}" for k, v in renames.items())
        removed = dict.fromkeys(sorted(affected), 0)
        for track in list(board.GetTracks()):
            name = track.GetNetname()
            if name in affected:
                if track.IsLocked():
                    raise ValueError(
                        f"Locked copper on {name}. Review in the native editor."
                    )
                board.Remove(track)
                removed[name] += 1
            elif name in renames:
                track.SetNet(net(board, renames[name]))
        for pad, (ref, number), old, new in pads:
            if old != new:
                if old in affected:
                    changes.append(f"{ref}.{number}: {old} → {new}")
                pad.SetNet(net(board, new))
        changes.extend(
            f"Clear {count} traces/vias on {name}. Reroute after applying."
            for name, count in removed.items()
        )
    if native is None and changes:
        if not p.SaveBoard("board.kicad_pcb", board):
            raise ValueError("Unable to save the updated layout")
    cli("drc", "--schematic-parity", "--format", "json", "-o", "sync.json")
    report = json.loads(Path("sync.json").read_bytes())
    if report["schematic_parity"]:
        raise ValueError("Schematic parity failed after update")
    return dict(
        board=Path("board.kicad_pcb").read_text(encoding="utf8"),
        sheet=sheet,
        changes=changes,
        report=report,
        issues=issues,
    )
