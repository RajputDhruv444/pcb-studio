import base64, csv, zipfile, json
from pathlib import Path
from catalog import base
from art import print_sheet


def package(b, report, cli, run, sheet=None):
    if report["unconnected_items"] or any(
        v["severity"] == "error" for v in report["violations"]
    ):
        raise ValueError("Resolve DRC errors and missing connections before export.")
    if not b.GetFootprints() or any(not pad.GetNetname() for pad in b.GetPads()):
        raise ValueError("Check net assignments. Unassigned pads block packaging.")
    cli("export", "gerbers", "-o", "plots/")
    cli("export", "drill", "-o", "plots/")
    cli("export", "pos", "--format", "csv", "--units", "mm", "-o", "positions.csv")
    with open("bom.csv", "w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Reference", "Value", "Footprint"])
        for f in b.GetFootprints():
            writer.writerow(
                [
                    "'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v
                    for v in (
                        f.GetReference(),
                        f.GetValue(),
                        str(f.GetFPID().GetLibItemName()),
                    )
                ]
            )
    with zipfile.ZipFile("bundle.zip", "w", zipfile.ZIP_DEFLATED) as z:
        from schematic import schematic, symbols

        if sheet:
            run(
                "kicad-cli",
                "sch",
                "export",
                "pdf",
                "-o",
                "sheet.pdf",
                "board.kicad_sch",
            )
            for file in ("board.kicad_sch", "erc.json", "nets.xml", "sheet.pdf"):
                z.write(file)
            z.writestr("sheet.json", json.dumps(sheet))
        elif len(b.GetFootprints()) <= 25 and all(
            str(f.GetFPID().GetLibNickname()) + ":" + str(f.GetFPID().GetLibItemName())
            in symbols
            for f in b.GetFootprints()
        ):
            for path in schematic(b, run):
                z.write(path)
            if any(
                v.get("severity") == "error"
                for s in json.loads(Path("erc.json").read_text())["sheets"]
                for v in s["violations"]
            ):
                raise ValueError("Resolve ERC errors before export. See Circuit.")
        z.write(base / "template/kicad.kicad_pro", "board.kicad_pro")
        for path in [
            *Path("plots").glob("*"),
            Path("board.kicad_pcb"),
            Path("report.json"),
            Path("bom.csv"),
            Path("positions.csv"),
        ]:
            if path.is_file():
                z.write(path)
        z.writestr(
            "metadata.json",
            json.dumps(
                dict(
                    format=1,
                    layers=b.GetCopperLayerCount(),
                    rules="KiCad standalone defaults. Review before fabrication.",
                    warnings=len(report["violations"]),
                )
            ),
        )
        for layer in ("F.Cu", "B.Cu", "F.Silkscreen", "drill"):
            name = layer + ".pdf"
            print_sheet(
                b,
                dict(layer=layer, outline=True, paper="A3", landscape=True),
                cli,
                name,
            )
            z.write(name)
    return dict(download=base64.b64encode(Path("bundle.zip").read_bytes()).decode())


def exchange(board, report, cli):
    """Use only board geometry. Never resolve external component model paths."""
    import xml.etree.ElementTree as ET
    from zipfile import ZipFile
    from base64 import b64encode
    from pathlib import Path

    if (
        not board.GetFootprints()
        or report["unconnected_items"]
        or any(v["severity"] == "error" for v in report["violations"])
    ):
        raise ValueError(
            "Populate the board and resolve DRC errors and open nets first"
        )
    cli("export", "step", "--board-only", "-o", "body.step")
    cli("export", "ipc2581", "-o", "design.xml")
    cli("export", "odb", "-o", "design.zip")
    step = Path("body.step").read_bytes()
    if not step.startswith(b"ISO-10303-21") or b"END-ISO-10303-21" not in step:
        raise ValueError("Incomplete STEP file")
    if ET.parse("design.xml").getroot().tag.split("}")[-1] != "IPC-2581":
        raise ValueError("Invalid IPC-2581 document")
    with ZipFile("design.zip") as odb:
        if odb.testzip() or not any("steps/" in f for f in odb.namelist()):
            raise ValueError("Invalid ODB++ archive")
    with ZipFile("exchange.zip", "w", 8) as out:
        for name in ("body.step", "design.xml", "design.zip", "report.json"):
            out.write(name)
        for layer in ("F.Cu", "B.Cu"):
            name = layer + ".svg"
            cli(
                "export",
                "svg",
                "--page-size-mode",
                "2",
                "--black-and-white",
                "--mode-single",
                "-l",
                layer,
                "-o",
                name,
            )
            if ET.parse(name).getroot().tag.split("}")[-1] != "svg":
                raise ValueError("Invalid copper artwork")
            out.write(name)
    return dict(download=b64encode(Path("exchange.zip").read_bytes()).decode())
