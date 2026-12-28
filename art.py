from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4, A3, LETTER
from reportlab.lib.units import mm
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject


def print_sheet(b, q, cli, out):
    layer = q.get("layer", "F.Cu")
    if layer == "drill" and q.get("negative"):
        raise ValueError("Negative artwork requires a plotted layer")
    if layer not in ("F.Cu", "B.Cu", "F.Silkscreen", "drill"):
        raise ValueError("Unknown artwork")
    box = b.GetBoardEdgesBoundingBox()
    x, y, w, h = [
        v / 1e6 * mm for v in (box.GetX(), box.GetY(), box.GetWidth(), box.GetHeight())
    ]
    W, H = {"A4": A4, "A3": A3, "Letter": LETTER}[q.get("paper", "A4")]
    if q.get("landscape"):
        W, H = H, W
    mirror = bool(q.get("mirror"))
    copies = int(q.get("copies", 1))
    cols = int((W - 20 * mm) // (w + 10 * mm))
    rows = int((H - 30 * mm) // (h + 10 * mm))
    if not 1 <= copies <= min(64, cols * rows):
        raise ValueError("Does not fit at 1:1. Reduce copies or choose larger paper.")
    source = None
    if layer != "drill":
        cli(
            "export",
            "pdf",
            "--mode-single",
            "--black-and-white",
            *(["--negative"] if q.get("negative") else []),
            "--drill-shape-opt",
            "1" if q.get("centres") else "2",
            "-l",
            layer + (",Edge.Cuts" if q.get("outline") else ""),
            "-o",
            "layer.pdf",
        )
        source = PdfReader("layer.pdf").pages[0]
        bottom = float(source.mediabox.height) - y - h
        if min(x, bottom) < 0 or x + w > float(source.mediabox.width) or y < 0:
            raise ValueError("Board outside KiCad page")
        source.cropbox = RectangleObject([x - 1, bottom - 1, x + w + 1, bottom + h + 1])
    c = Canvas("base.pdf", pagesize=(W, H))
    c.setLineWidth(0.4)
    c.drawString(
        10 * mm,
        6 * mm,
        layer
        + (" mirrored" if mirror else "")
        + "   |   Actual size 100%   |   Verify 50 mm",
    )
    c.line(10 * mm, 12 * mm, 60 * mm, 12 * mm)
    for i in range(51):
        c.line(
            (10 + i) * mm, 12 * mm, (10 + i) * mm, (12 + (3 if i % 10 == 0 else 1)) * mm
        )
    matrices = []
    for i in range(copies):
        a = 15 * mm + (i % cols) * (w + 10 * mm)
        d = H - 15 * mm - h - (i // cols) * (h + 10 * mm)
        for u in (a - 3 * mm, a + w + 3 * mm):
            for v in (d - 3 * mm, d + h + 3 * mm):
                c.line(u - 4, v, u + 4, v)
                c.line(u, v - 4, u, v + 4)
        if source is not None:
            matrices.append(
                (
                    -1 if mirror else 1,
                    0,
                    0,
                    1,
                    a + w + x if mirror else a - x,
                    d - bottom,
                )
            )
        else:
            c.rect(a, d, w, h)
            for item in [*b.GetPads(), *b.GetTracks()]:
                dia = (
                    item.GetDrillSize().x
                    if hasattr(item, "GetDrillSize")
                    else getattr(item, "GetDrillValue", lambda: 0)()
                )
                if dia > 0:
                    pt = item.GetPosition()
                    dx = pt.x * mm / 1e6 - x
                    c.circle(
                        a + (w - dx if mirror else dx),
                        d + h + y - pt.y * mm / 1e6,
                        dia * mm / 2e6,
                    )
    c.save()
    page = PdfReader("base.pdf").pages[0]
    for transform in matrices:
        page.merge_transformed_page(source, transform)
    writer = PdfWriter()
    writer.add_page(page)
    writer.write(out)
