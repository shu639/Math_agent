# -*- coding: utf-8 -*-
"""Automated QA: fonts, palette, contrast, bounds, table text, notes, PDF, COM."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn
from pptx.util import Emu

sys.stdout.reconfigure(encoding="utf-8")

SW, SH = 13.333, 7.5
EXPECTED_SLIDES = 15
PALETTE = {
    "FAF8F3", "1E1E1E", "1F3A34", "2F554B", "9B3A2E", "5C5C5C",
    "F1EDE4", "C9C2B6", "F5EAE5", "FFFFFF",
}
FONT_SET = {
    "微软雅黑", "Microsoft YaHei", "宋体", "SimSun",
    "Times New Roman", "Calibri", "Arial", "等线", "DengXian",
    "SimHei", "黑体", "FangSong", "仿宋", "KaiTi", "楷体",
    "Consolas",
}
MIN_PT = 7.9
FORBIDDEN = [
    "完全一致", "复刻", "同款", "两位成员", "47 张", "89 张",
    "147 个", "864ab2e3", "9ad383ce", "github.com",
]


def inch(v) -> float:
    try:
        return Emu(v).inches
    except Exception:
        return 0.0


def iter_runs(shape):
    if not getattr(shape, "has_text_frame", False):
        return
    for p in shape.text_frame.paragraphs:
        for r in p.runs:
            yield r


def iter_table_runs(shape):
    if not getattr(shape, "has_table", False):
        return
    for row in shape.table.rows:
        for cell in row.cells:
            for p in cell.text_frame.paragraphs:
                for r in p.runs:
                    yield cell, r


def shape_rgb(shape):
    try:
        if shape.fill.type is not None and shape.fill.type == 1:
            return str(shape.fill.fore_color.rgb)
    except Exception:
        pass
    return None


def cell_rgb(cell):
    try:
        if cell.fill.type is not None and cell.fill.type == 1:
            return str(cell.fill.fore_color.rgb)
    except Exception:
        pass
    return None


def luminance(rgb_hex: str) -> float:
    rgb = [int(rgb_hex[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    vals = []
    for c in rgb:
        vals.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def slide_bg(slide) -> str:
    try:
        fill = slide.background.fill
        if fill.type == 1:
            return str(fill.fore_color.rgb)
    except Exception:
        pass
    return "FFFFFF"


def containing_fill(shape, shapes, default_bg: str = "FFFFFF"):
    cx = inch(shape.left) + inch(shape.width) / 2
    cy = inch(shape.top) + inch(shape.height) / 2
    best = None
    for other in shapes:
        if other is shape:
            continue
        try:
            l, t = inch(other.left), inch(other.top)
            r, b = l + inch(other.width), t + inch(other.height)
            if l <= cx <= r and t <= cy <= b:
                rgb = shape_rgb(other)
                if rgb:
                    best = rgb
        except Exception:
            continue
    return best or default_bg


def check_run(run, bg: str, si: int, label: str, issues: list[str]) -> None:
    try:
        if run.font.size and run.font.size.pt < MIN_PT:
            issues.append(
                f"slide {si}: font {run.font.size.pt:.1f}pt < {MIN_PT}pt in {label}"
            )
    except Exception:
        pass
    rpr = run._r.find(qn("a:rPr"))
    if rpr is not None:
        for tag in ("a:latin", "a:ea", "a:cs"):
            el = rpr.find(qn(tag))
            if el is not None:
                face = el.get("typeface")
                if face and face not in FONT_SET:
                    issues.append(f"slide {si}: font face {face!r} not installed ({label})")
    try:
        color = run.font.color
        if color.type == 1:
            rgb = str(color.rgb)
            if rgb not in PALETTE:
                issues.append(f"slide {si}: color #{rgb} not in palette ({label})")
            ratio = contrast(rgb, bg)
            size = run.font.size.pt if run.font.size else 18
            threshold = 3.0 if (size >= 24 and run.font.bold) else 4.5
            if ratio < threshold:
                issues.append(
                    f"slide {si}: low contrast #{rgb} on #{bg} = {ratio:.2f}:1 "
                    f"({size:.0f}pt) in {label}"
                )
    except Exception:
        pass


def check_pptx(pptx: Path) -> dict:
    prs = Presentation(str(pptx))
    report = {
        "pptx": str(pptx),
        "slides": len(prs.slides),
        "slide_size_in": [inch(prs.slide_width), inch(prs.slide_height)],
        "issues": [],
        "dense_slides": [],
        "slide_chars": [],
        "notes_chars": [],
        "tables": [],
        "forbidden_hits": [],
    }
    if len(prs.slides) != EXPECTED_SLIDES:
        report["issues"].append(
            f"expected {EXPECTED_SLIDES} slides, got {len(prs.slides)}"
        )
    w_in, h_in = inch(prs.slide_width), inch(prs.slide_height)
    if abs(w_in - SW) > 0.01 or abs(h_in - SH) > 0.01:
        report["issues"].append(f"slide size {w_in:.3f}x{h_in:.3f} != {SW}x{SH}")

    total_notes = 0
    for si, slide in enumerate(prs.slides, 1):
        shapes = list(slide.shapes)
        bg_default = slide_bg(slide)
        text_shapes = [s for s in shapes if getattr(s, "has_text_frame", False) and s.text.strip()]
        slide_chars = sum(len(s.text.strip()) for s in text_shapes)
        slide_text_parts = [s.text for s in text_shapes]
        table_chars = 0
        for s in shapes:
            if getattr(s, "has_table", False):
                for row in s.table.rows:
                    for cell in row.cells:
                        table_chars += len(cell.text.strip())
                        slide_text_parts.append(cell.text)
                report["tables"].append({
                    "slide": si,
                    "rows": len(s.table.rows),
                    "cols": len(s.table.columns),
                    "height_in": round(inch(s.height), 3),
                })
        slide_chars += table_chars
        report["slide_chars"].append({"slide": si, "chars": slide_chars})
        if slide_chars > 1100:
            report["dense_slides"].append({"slide": si, "chars": slide_chars})

        for s in shapes:
            try:
                l, t = inch(s.left), inch(s.top)
                r, b = l + inch(s.width), t + inch(s.height)
                if l < -0.02 or t < -0.02 or r > SW + 0.02 or b > SH + 0.02:
                    report["issues"].append(
                        f"slide {si}: out of bounds {s.name!r} ({l:.2f},{t:.2f},{r:.2f},{b:.2f})"
                    )
            except Exception:
                pass

            if s.shape_type == MSO_SHAPE_TYPE.PICTURE:
                try:
                    ratio = inch(s.width) / inch(s.height)
                    if abs(ratio - 16 / 9) > 0.02:
                        report["issues"].append(
                            f"slide {si}: picture aspect {ratio:.3f} != 16:9"
                        )
                except Exception:
                    pass

            for run in iter_runs(s):
                bg = containing_fill(s, shapes, bg_default)
                check_run(run, bg, si, s.name or "text", report["issues"])

            for cell, run in iter_table_runs(s):
                bg = cell_rgb(cell) or bg_default
                check_run(run, bg, si, f"{s.name or 'table'} cell", report["issues"])

        try:
            note = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        except Exception:
            note = ""
        report["notes_chars"].append({"slide": si, "chars": len(note)})
        total_notes += len(note)
        if not note.strip():
            report["issues"].append(f"slide {si}: empty speaker notes")

        slide_text_parts.append(note)
        all_text = " ".join(slide_text_parts)
        if si == 10:
            all_text = all_text.replace("5 个技能", "")
        for bad in FORBIDDEN:
            if bad in all_text:
                report["forbidden_hits"].append({"slide": si, "text": bad})
                report["issues"].append(f"slide {si}: forbidden text {bad!r}")
    report["notes_total_chars"] = total_notes
    report["text_shapes_total"] = sum(
        1 for slide in prs.slides for s in slide.shapes
        if getattr(s, "has_text_frame", False) and s.text.strip()
    )
    return report


def check_com_overflow(pptx: Path) -> list[str]:
    issues: list[str] = []
    try:
        import pythoncom
        import win32com.client as win32

        pythoncom.CoInitialize()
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
            for si, slide in enumerate(pres.Slides, 1):
                for shp in slide.Shapes:
                    try:
                        if shp.HasTable:
                            for row in shp.Table.Rows:
                                for cell in row.Cells:
                                    tf = cell.Shape.TextFrame2
                                    if not tf.HasText:
                                        continue
                                    need = (tf.TextRange.BoundHeight
                                            + tf.MarginTop + tf.MarginBottom)
                                    if need > cell.Shape.Height + 2:
                                        issues.append(
                                            f"slide {si}: table cell overflow need={need:.1f}pt "
                                            f"box={cell.Shape.Height:.1f}pt"
                                        )
                            continue
                        if not shp.HasTextFrame:
                            continue
                        tf = shp.TextFrame2
                        if not tf.HasText:
                            continue
                        need = tf.TextRange.BoundHeight + tf.MarginTop + tf.MarginBottom
                        if need > shp.Height + 2:
                            issues.append(
                                f"slide {si}: COM overflow need={need:.1f}pt "
                                f"box={shp.Height:.1f}pt name={shp.Name!r}"
                            )
                    except Exception:
                        continue
        finally:
            try:
                pres.Close()
            except Exception:
                pass
            try:
                app.Quit()
            except Exception:
                pass
            pythoncom.CoUninitialize()
    except Exception as e:
        issues.append(f"COM check unavailable: {e}")
    return issues


def check_pdf(pdf: Path) -> dict:
    import fitz

    doc = fitz.open(str(pdf))
    pages = []
    bad = []
    try:
        for i, page in enumerate(doc, 1):
            text = page.get_text("text")
            pages.append({"page": i, "chars": len(text), "replacement": text.count("�")})
            if "�" in text:
                bad.append(i)
    finally:
        doc.close()
    return {"pdf": str(pdf), "pages": len(pages), "bad_glyph_pages": bad, "page_stats": pages}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pptx", default="output/presentation.pptx")
    parser.add_argument("--pdf", default="output/presentation.pdf")
    parser.add_argument("--out", default="output/qa_report.json")
    parser.add_argument("--skip-com", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    pptx = (root / args.pptx).resolve()
    pdf = (root / args.pdf).resolve()
    out = (root / args.out).resolve()

    report = check_pptx(pptx)
    if not args.skip_com:
        report["com_overflow"] = check_com_overflow(pptx)
    if pdf.exists():
        report["pdf_check"] = check_pdf(pdf)
    else:
        report["pdf_check"] = {"error": "PDF not found"}

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Slides: {report['slides']}  size: {report['slide_size_in']}")
    print(f"Notes chars: {report['notes_total_chars']}")
    print(f"Text shapes: {report['text_shapes_total']}")
    print(f"Tables: {len(report['tables'])}")
    print(f"Issues: {len(report['issues'])}")
    for issue in report["issues"][:60]:
        print("  -", issue)
    if report["forbidden_hits"]:
        print(f"Forbidden hits: {len(report['forbidden_hits'])}")
    if report["dense_slides"]:
        print("Dense slides (informational):", report["dense_slides"])
    if "com_overflow" in report:
        print(f"COM overflow: {len(report['com_overflow'])}")
        for issue in report["com_overflow"][:30]:
            print("  -", issue)
    if isinstance(report.get("pdf_check"), dict) and "pages" in report["pdf_check"]:
        print(f"PDF pages: {report['pdf_check']['pages']}  "
              f"bad glyph pages: {report['pdf_check']['bad_glyph_pages']}")
    print(f"Saved: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
