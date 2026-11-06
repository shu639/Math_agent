# -*- coding: utf-8 -*-
"""Render a PPTX to PDF via PowerPoint COM, then to PNG via PyMuPDF."""

from __future__ import annotations

import argparse
import gc
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def export_pdf_with_powerpoint(pptx: Path, pdf: Path) -> None:
    import pythoncom
    import win32com.client as win32

    pythoncom.CoInitialize()
    app = None
    pres = None
    try:
        app = win32.DispatchEx("PowerPoint.Application")
        try:
            app.Visible = True
        except Exception:
            pass
        try:
            app.DisplayAlerts = 0
        except Exception:
            pass
        pres = app.Presentations.Open(str(pptx), True, False, False)
        try:
            pres.SaveAs(str(pdf), 32)  # ppSaveAsPDF
        except Exception:
            pres.ExportAsFixedFormat(str(pdf), 2)  # ppFixedFormatTypePDF
    finally:
        if pres is not None:
            try:
                pres.Close()
            except Exception:
                pass
        if app is not None:
            try:
                app.Quit()
            except Exception:
                pass
        del pres
        del app
        gc.collect()
        pythoncom.CoUninitialize()


def render_pngs(pdf: Path, outdir: Path, dpi: int = 200) -> list[Path]:
    import fitz

    outdir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(str(pdf))
    paths: list[Path] = []
    try:
        for i, page in enumerate(doc, 1):
            pix = page.get_pixmap(dpi=dpi)
            path = outdir / f"slide-{i:02d}.png"
            pix.save(str(path))
            paths.append(path)
    finally:
        doc.close()
    return paths


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pptx", default="output/技能分析_课程汇报.pptx")
    parser.add_argument("--pdf", default="output/技能分析_课程汇报.pdf")
    parser.add_argument("--outdir", default="output/rendered/v1")
    parser.add_argument("--dpi", type=int, default=200)
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    pptx = (root / args.pptx).resolve() if not Path(args.pptx).is_absolute() else Path(args.pptx)
    pdf = (root / args.pdf).resolve() if not Path(args.pdf).is_absolute() else Path(args.pdf)
    outdir = (root / args.outdir).resolve() if not Path(args.outdir).is_absolute() else Path(args.outdir)

    if not pptx.exists():
        print(f"ERROR: PPTX not found: {pptx}")
        return 1
    pdf.parent.mkdir(parents=True, exist_ok=True)
    outdir.mkdir(parents=True, exist_ok=True)

    print(f"Exporting PDF: {pdf}")
    export_pdf_with_powerpoint(pptx, pdf)
    if not pdf.exists():
        print("ERROR: PDF was not created")
        return 1

    print(f"Rendering PNGs at {args.dpi} DPI -> {outdir}")
    paths = render_pngs(pdf, outdir, args.dpi)
    print(f"Done: {len(paths)} pages; pdf={pdf}; outdir={outdir}")
    for p in paths:
        print(f"  {p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
