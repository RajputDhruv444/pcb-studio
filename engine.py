import json, subprocess, os
from pathlib import Path

if os.name == "nt":
    import ctypes
    import shutil

    # Set up KiCad's global tables before the first pcbnew or CLI operation.
    if "KICAD9_DATA" in os.environ:
        config = (
            Path(os.environ.setdefault("KICAD_CONFIG_HOME", str(Path.cwd() / "config")))
            / "9.0"
        )
        config.mkdir(parents=True, exist_ok=True)
        for table in ("sym-lib-table", "fp-lib-table"):
            template = Path(os.environ["KICAD9_DATA"]) / "template" / table
            if template.exists() and not (config / table).exists():
                shutil.copyfile(template, config / table)

    ctypes.windll.kernel32.SetErrorMode(3)
if os.name == "posix":
    import resource

    resource.setrlimit(resource.RLIMIT_DATA, (6 * 1024**3, 6 * 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (64000000, 64000000))
    resource.setrlimit(resource.RLIMIT_CPU, (100, 105))
import pcbnew as p

mm = p.ToMM


def track_width(t):
    # KiCad 9 vias can have different pad diameters on different layers.
    return t.GetWidth(t.GetLayer()) if isinstance(t, p.PCB_VIA) else t.GetWidth()


def xy(v):
    return [mm(v.x), mm(v.y)]


def export_routing(board):
    # KiCad 9.0.2 asserts in AddOutline on open decorative arcs during
    # Specctra export. Use chords only for non-electrical DSN graphics.
    arcs = [
        shape
        for part in board.GetFootprints()
        for shape in part.GraphicalItems()
        if isinstance(shape, p.PCB_SHAPE)
        and shape.GetShape() == p.SHAPE_T_ARC
        and shape.GetLayer() in (p.F_SilkS, p.B_SilkS, p.F_Fab, p.B_Fab)
    ]
    try:
        for arc in arcs:
            arc.SetShape(p.SHAPE_T_SEGMENT)
        return p.ExportSpecctraDSN(board, "board.dsn")
    finally:
        for arc in arcs:
            arc.SetShape(p.SHAPE_T_ARC)


def run(*args):
    r = subprocess.run(
        args,
        capture_output=True,
        timeout=90,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if r.returncode:
        raise ValueError(
            f"{Path(args[0]).name} {' '.join(args[1:4])} exited {r.returncode}: "
            + (r.stderr + r.stdout).decode(errors="replace")[-450:]
        )


def cli(*args):
    run("kicad-cli", "pcb", *args, str(file.resolve()))


file = Path("board.kicad_pcb")


def main(q, *, children=None):
    if q.get("action") == "installLab" and os.environ.get("PCB_DESKTOP_LAB") == "1":
        from lab_packs import install
        return install(q["pack"])
    if q.get("action") == "simulateHDL":
        from logic_tools import evaluate
        return evaluate(q)
    if q.get("action") == "carrierCopy":
        from carriers import archive

        return archive(q["target"], main, run)
    if q.get("action") == "hierarchy":
        from hierarchy import archive

        return archive(q, main, run)
    if q.get("action") == "xtensa":
        from xtensa_lab import lesson

        return lesson(q)
    if q.get("action") in ("carrier32", "carrierS3", "audioS3"):
        from carriers import carrier

        return carrier(q["action"], run, cli, main)
    if q.get("action") == "compileAVR":
        from logic_tools import compile_avr

        return compile_avr(q)
    if q.get("action") == "synthesize":
        from logic_tools import synthesize

        return synthesize(q, run)
    if q.get("action") == "propose":
        from designer import propose

        if "model" in q:
            from local_designer import translate
            description = translate(q["description"], q["model"])
            result = propose(dict(description=description), run)
            result["interpretation"] = description
            return result
        return propose(q, run)
    if q.get("action") in ("esp32", "esp32s3"):
        from sheet import module_draft

        return module_draft(q["action"], run, cli)
    generated = q.get("action") == "generate"
    if q.get("action") == "library":
        from catalog import search, resolve

        if "key" in q:
            return resolve(q["key"], q.get("override", ""))[1]
        return search(q)
    if q.get("action") in ("generate", "sheet", "importSheet", "checkSheet", "symbol"):
        from sheet import (
            board_from,
            export_sheet,
            import_copy,
            compile_sheet,
            part_spec,
        )

        if q["action"] == "symbol":
            return part_spec(q["key"], q.get("fp", ""))[1]
        if q["action"] == "importSheet":
            return import_copy(q["source"], run)
        if q["action"] == "sheet":
            return export_sheet(q["sheet"], run)
        if q["action"] == "checkSheet":
            return dict(issues=compile_sheet(q["sheet"], run)[3])
        q["board"] = board_from(q["sheet"], run)
        q["action"] = "route" if q.get("auto") else "inspect"
    raw = q["board"]
    from design import blank, edit

    if q.get("action") == "new":
        p.SaveBoard(str(file), blank(q))
        raw = file.read_text()
        q["action"] = "inspect"
    if not raw.lstrip().startswith("(kicad_pcb") or "\0" in raw:
        raise ValueError("Expected a KiCad PCB")
    file.write_text(raw, encoding="utf8")
    b = p.LoadBoard(str(file))
    if not b:
        raise ValueError("Invalid PCB")
    action = q.get("action", "inspect")
    if action == "sync":
        from sync_board import synchronize

        return synchronize(b, q, run, cli)
    if action in ("assembly", "assemblyView"):
        from assembly_export import export

        return export(b, cli, interactive=action=="assemblyView")
    if action == "mill":
        from milling import plan

        return plan(b, cli, q["setup"])
    if action == "drillProof":
        from cam import drill

        return drill(b, cli, q)
    if action == "simulate":
        from simulation import simulate

        return simulate(b, q)
    if action == "schematic":
        from schematic import download

        return download(b, run)
    if action == "pdf":
        from art import print_sheet
        import base64

        print_sheet(b, q, cli, "sheet.pdf")
        return dict(download=base64.b64encode(Path("sheet.pdf").read_bytes()).decode())
    if action in ("edit", "route"):
        import re

        if re.search(
            r"\((?:embedded_files|group|generated|image|target|dimension|arc)\s", raw
        ):
            raise ValueError(
                "Complex board objects detected. Edit this file in KiCad to preserve them."
            )
    if action == "edit":
        edit(b, q)
        if b.GetAreaCount() and not p.ZONE_FILLER(b).Fill(b.Zones()):
            raise ValueError("Could not refill zones")
        if not p.SaveBoard(str(file), b):
            raise ValueError("Save failed")
        raw = file.read_text()
        action = "inspect"
    if action == "route":
        if b.GetAreaCount():
            raise ValueError(
                "Route before adding planes or keepouts. DSN region preservation not verified."
            )
        count = int(q.get("count") or b.GetCopperLayerCount())
        if count not in [1, 2, 4, 6, 8]:
            raise ValueError("Invalid copper stack")
        if max(2, count) != b.GetCopperLayerCount():
            if b.GetTracks() or b.GetAreaCount() or b.GetCopperLayerCount() != 2:
                raise ValueError(
                    "Change stack only on unrouted two-layer boards without zones"
                )
            b.SetCopperLayerCount(max(2, count))
        if count == 1 and b.GetAreaCount():
            raise ValueError("Review copper zones before single-sided routing")
        nc = b.GetDesignSettings().m_NetSettings.GetDefaultNetclass()
        width, gap, via, hole = [
            float(q.get(k, v))
            for k, v in [("width", 0.4), ("gap", 0.3), ("via", 0.8), ("hole", 0.4)]
        ]
        if not (
            0.15 <= width <= 4
            and 0.15 <= gap <= 3
            and 0.2 <= hole <= via - 0.25
            and via <= 4
        ):
            raise ValueError("Check width, gap or via annulus")
        nc.SetTrackWidth(p.FromMM(width))
        nc.SetClearance(p.FromMM(gap))
        nc.SetViaDiameter(p.FromMM(via))
        nc.SetViaDrill(p.FromMM(hole))
        b.SynchronizeNetsAndNetClasses(True)

        def trace(t):
            return (
                t.GetNetname(),
                t.GetLayer(),
                tuple(xy(t.GetStart())),
                tuple(xy(t.GetEnd())),
                track_width(t),
            )

        old = set(map(trace, b.GetTracks()))
        if not export_routing(b):
            raise ValueError("DSN export failed")
        dsn = Path("board.dsn")
        if count == 1:
            # Layer type alone is insufficient for through-hole endpoints.
            # KiCad DSN uses micrometres with an inverted Y axis.
            box = b.GetBoardEdgesBoundingBox()
            left, right = box.GetLeft() // 1000 - 1000, box.GetRight() // 1000 + 1000
            low, high = -box.GetBottom() // 1000 - 1000, -box.GetTop() // 1000 + 1000
            s = dsn.read_text()
            marker = "    (boundary"
            if "(unit um)" not in s or "(layer B.Cu" not in s or marker not in s:
                raise ValueError("Cannot restrict this DSN stack")
            region = (
                f'    (keepout "studio_back" (rect B.Cu {left} {low} {right} {high}))\n'
            )
            dsn.write_text(s.replace(marker, region + marker, 1))
        run(
            os.environ.get("PCB_ROUTER", "freerouting"),
            "--usage_and_diagnostic_data.disable_analytics=true",
            "--profile.allow_telemetry=false",
            "-Xmx1g",
            "-de",
            "board.dsn",
            "-do",
            "board.ses",
            "--router.autorouter.max_passes=20",
            "--router.max_threads=1",
        )
        if not p.ImportSpecctraSES(b, "board.ses"):
            raise ValueError("Session import failed")
        if not old.issubset(set(map(trace, b.GetTracks()))):
            raise ValueError("Router changed existing traces. Result discarded.")
        if count == 1 and any(
            isinstance(t, p.PCB_VIA) or t.GetLayer() != p.F_Cu for t in b.GetTracks()
        ):
            raise ValueError("Back trace or via rejected. Try a jumper.")
        if not p.SaveBoard(str(file), b):
            raise ValueError("Save failed")
        raw = file.read_text()
        b = p.LoadBoard(str(file))
    elif action not in ("inspect", "package", "exchange", "professional", "pair"):
        raise ValueError("Unknown operation")
    if action == "professional":
        from catalog import base

        template = json.loads((base / "template/kicad.kicad_pro").read_bytes())
        template["meta"]["filename"] = "board.kicad_pro"
        Path("board.kicad_pro").write_text(json.dumps(template), encoding="utf8")
    if action == "pair":
        from pair_rules import prepare, route

        lines = []
        if q.get("paired"):
            rule, lines = route(b, q)
        else:
            rule = prepare(b, q)
    attached = action == "professional" or (action == "package" and "sheet" in q)
    if attached:
        from sheet import compile_sheet

        if action == "professional" and children:
            from hierarchy import Block
            from sheet import validate_sheet, _emit

            _, _, expected, issues = _emit(
                q["sheet"]["id"],
                validate_sheet(q["sheet"]),
                run,
                block=Block(b, children),
            )
        else:
            _, _, expected, issues = compile_sheet(q["sheet"], run)
        current = {
            (f.GetReference(), pad.GetNumber()): pad.GetNetname()
            for f in b.GetFootprints()
            for pad in f.Pads()
            if pad.GetNumber()
        }
        if current != expected or any(v["severity"] == "error" for v in issues):
            raise ValueError(
                "Sheet and board differ or ERC failed. Regenerate the board."
            )
    cli(
        "drc",
        *(["--schematic-parity"] if generated or attached else []),
        "--format",
        "json",
        "-o",
        "report.json",
    )
    report = json.loads(Path("report.json").read_bytes())
    if action == "pair":
        out = dict(rule=rule, report=report, lines=lines)
        if (
            lines
            and not report["unconnected_items"]
            and not any(v["severity"] == "error" for v in report["violations"])
        ):
            out["board"] = file.read_text(encoding="utf8")
        return out
    if (generated or attached) and report["schematic_parity"]:
        raise ValueError(
            "Schematic parity failed: " + report["schematic_parity"][0]["description"]
        )
    if action == "professional":
        # Desktop copies only these fixed files from the private job directory.
        # Incomplete routing is allowed for further editing in the PCB editor.
        Path("basic.pcbstudio").write_text(
            json.dumps(dict(board=raw, sheet=q["sheet"])), encoding="utf8"
        )
        return dict(
            ready=True,
            opens=len(report["unconnected_items"]),
            findings=len(report["violations"]),
        )
    if action == "exchange":
        from manufacture import exchange

        return exchange(b, report, cli)
    if action == "package":
        from manufacture import package

        return package(b, report, cli, run, q.get("sheet"))
    box = b.GetBoardEdgesBoundingBox()
    if box.GetWidth() <= 0:
        raise ValueError("Missing board outline")

    def silk(f):
        for g in f.GraphicalItems():
            if not isinstance(g, p.PCB_SHAPE) or g.GetLayer() != p.F_SilkS:
                continue
            x, y = xy(g.GetStart())
            u, v = xy(g.GetEnd())
            if g.GetShape() == p.SHAPE_T_SEGMENT:
                yield f"M{x} {y}L{u} {v}"
            elif g.GetShape() == p.SHAPE_T_CIRCLE:
                a, c = xy(g.GetCenter())
                r = mm(g.GetRadius())
                yield f"M{a - r} {c}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0"
            elif g.GetShape() == p.SHAPE_T_RECT:
                yield f"M{x} {y}H{u}V{v}H{x}Z"

    def part(f):
        return dict(
            silk=" ".join(silk(f)),
            ref=f.GetReference(),
            value=f.GetValue(),
            at=xy(f.GetPosition()),
            angle=f.GetOrientationDegrees(),
            locked=f.IsLocked(),
            name=f.GetFPID().GetLibItemName().__str__(),
            pads=[
                dict(
                    at=xy(a.GetPosition()),
                    size=xy(a.GetSize()),
                    hole=mm(a.GetDrillSize().x),
                    num=a.GetNumber(),
                    net=a.GetNetname(),
                    angle=a.GetOrientationDegrees(),
                    layer="both"
                    if a.IsOnLayer(p.F_Cu) and a.IsOnLayer(p.B_Cu)
                    else "F.Cu"
                    if a.IsOnLayer(p.F_Cu)
                    else "B.Cu",
                )
                for a in f.Pads()
            ],
        )

    return dict(
        zones=[
            dict(
                layer=z.GetLayerName(),
                rule=z.GetIsRuleArea(),
                box=xy(z.GetBoundingBox().GetOrigin())
                + xy(z.GetBoundingBox().GetSize()),
            )
            for z in b.Zones()
        ],
        thickness=mm(b.GetDesignSettings().GetBoardThickness()),
        board=raw,
        report=report,
        box=xy(box.GetOrigin()) + xy(box.GetSize()),
        parts=[part(f) for f in b.GetFootprints()],
        layers=[
            b.GetLayerName(i)
            for i in [
                p.F_Cu,
                *[
                    getattr(p, "In%d_Cu" % i)
                    for i in range(1, b.GetCopperLayerCount() - 1)
                ],
                p.B_Cu,
            ]
        ],
        tracks=[
            dict(
                a=xy(t.GetStart()),
                z=xy(t.GetEnd()),
                width=mm(track_width(t)),
                layer=t.GetLayerName(),
                hole=mm(t.GetDrillValue()) if isinstance(t, p.PCB_VIA) else 0,
                net=t.GetNetname(),
            )
            for t in b.GetTracks()
        ],
    )


if __name__ == "__main__":
    if os.getenv("STUDIO_TEST_STACK"):
        import faulthandler

        faulthandler.dump_traceback_later(60)
    try:
        result = main(json.loads(Path("input.json").read_bytes()))
    except Exception as e:
        result = dict(error=str(e)[:600])
    Path("result.json").write_text(json.dumps(result))
