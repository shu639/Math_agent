# -*- coding: utf-8 -*-
"""Design system for the 15-slide course-report deck «技能分析».

Visual language: warm paper, deep green, brick red, serif titles, thin rules,
native tables and diagrams, monospace code blocks. No icons, gradients,
shadows or giant numbers.
"""

from __future__ import annotations

import math
import re
import sys
from typing import Sequence

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

sys.stdout.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------
SW = 13.333
SH = 7.5
ML = 0.55
MR = 0.55
CW = SW - ML - MR  # 12.233

# ---------------------------------------------------------------------------
# Palette (warm paper / deep green / brick)
# ---------------------------------------------------------------------------
PAPER = RGBColor(0xFA, 0xF8, 0xF3)
INK = RGBColor(0x1E, 0x1E, 0x1E)
GREEN = RGBColor(0x1F, 0x3A, 0x34)
GREEN_MID = RGBColor(0x2F, 0x55, 0x4B)
BRICK = RGBColor(0x9B, 0x3A, 0x2E)
GRAY = RGBColor(0x5C, 0x5C, 0x5C)
LIGHT = RGBColor(0xF1, 0xED, 0xE4)
RULE = RGBColor(0xC9, 0xC2, 0xB6)
HILITE = RGBColor(0xF5, 0xEA, 0xE5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT_CN = "微软雅黑"
FONT_SERIF = "宋体"
FONT_LATIN = "Times New Roman"
FONT_MONO = "Consolas"

SUP_RE = re.compile(r"\^\[(\d+)\]")


# ---------------------------------------------------------------------------
# Low-level text helpers
# ---------------------------------------------------------------------------
def set_run_font(
    run,
    size: float = 18,
    bold: bool = False,
    color: RGBColor = INK,
    cn_font: str = FONT_CN,
    latin_font: str = FONT_LATIN,
    italic: bool = False,
) -> None:
    """Set Latin, East Asian and complex-script fonts explicitly."""
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color
    f.name = latin_font

    rpr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        for el in rpr.findall(qn(tag)):
            rpr.remove(el)
    ea = etree.SubElement(rpr, qn("a:ea"))
    ea.set("typeface", cn_font)
    cs = etree.SubElement(rpr, qn("a:cs"))
    cs.set("typeface", cn_font)
    rpr.set("lang", "zh-CN")
    rpr.set("altLang", "en-US")


def _add_plain_runs(
    p,
    text: str,
    size: float,
    bold: bool,
    color: RGBColor,
    cn_font: str,
    latin_font: str,
    italic: bool,
) -> None:
    """Add one plain segment, turning ^[n] markers into superscripts."""
    pos = 0
    found = False
    for m in SUP_RE.finditer(text):
        found = True
        if m.start() > pos:
            r = p.add_run()
            r.text = text[pos:m.start()]
            set_run_font(r, size, bold, color, cn_font, latin_font, italic)
        r = p.add_run()
        r.text = m.group(1)
        set_run_font(r, round(size * 0.68, 1), False, color, cn_font, latin_font, False)
        r._r.get_or_add_rPr().set("baseline", "30000")
        pos = m.end()
    if pos < len(text) or not found:
        r = p.add_run()
        r.text = text[pos:] if found else text
        set_run_font(r, size, bold, color, cn_font, latin_font, italic)


def add_runs_to_paragraph(
    p,
    text: str,
    size: float,
    bold: bool,
    color: RGBColor,
    cn_font: str = FONT_CN,
    latin_font: str = FONT_LATIN,
    italic: bool = False,
) -> None:
    """Add text runs; `backticks` become inline monospace segments."""
    parts = str(text).split("`")
    for i, part in enumerate(parts):
        if not part:
            continue
        if i % 2 == 1:
            _add_plain_runs(
                p, part, size, bold, color,
                cn_font, FONT_MONO, italic,
            )
        else:
            _add_plain_runs(
                p, part, size, bold, color, cn_font, latin_font, italic,
            )


def add_text(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    size: float = 18,
    bold: bool = False,
    color: RGBColor = INK,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    cn_font: str = FONT_CN,
    latin_font: str = FONT_LATIN,
    line_spacing: float = 1.25,
    space_after: float = 0,
    space_before: float = 0,
    name: str | None = None,
    margins: tuple[float, float, float, float] = (0, 0, 0, 0),
    italic: bool = False,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margins[0])
    tf.margin_top = Inches(margins[1])
    tf.margin_right = Inches(margins[2])
    tf.margin_bottom = Inches(margins[3])

    lines = text.split("\n") if text else [""]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        p.space_before = Pt(space_before)
        add_runs_to_paragraph(p, line, size, bold, color, cn_font, latin_font, italic)
    return box


def add_rect(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: RGBColor | None = None,
    line: RGBColor | None = None,
    line_width: float = 0.75,
    shape=MSO_SHAPE.RECTANGLE,
    radius: float | None = None,
    dash=None,
    name: str | None = None,
):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        shp.name = name
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_width)
        if dash is not None:
            shp.line.dash_style = dash
    shp.shadow.inherit = False
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = radius
    return shp


def add_line(
    slide,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: RGBColor = RULE,
    width: float = 0.75,
    dash=None,
    name: str | None = None,
):
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    if name:
        conn.name = name
    conn.line.color.rgb = color
    conn.line.width = Pt(width)
    if dash is not None:
        conn.line.dash_style = dash
    return conn


def add_arrow_line(
    slide,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: RGBColor = GREEN_MID,
    width: float = 1.0,
    dash=None,
    head: bool = False,
    tail: bool = True,
    name: str | None = None,
):
    conn = add_line(slide, x1, y1, x2, y2, color, width, dash, name)
    ln = conn.line._get_or_add_ln()
    if head:
        h = etree.SubElement(ln, qn("a:headEnd"))
        h.set("type", "triangle")
        h.set("w", "sm")
        h.set("len", "sm")
    if tail:
        t = etree.SubElement(ln, qn("a:tailEnd"))
        t.set("type", "triangle")
        t.set("w", "sm")
        t.set("len", "sm")
    return conn


def add_circle(
    slide,
    cx: float,
    cy: float,
    d: float,
    fill: RGBColor,
    line: RGBColor | None = None,
    line_width: float = 0.75,
    name: str | None = None,
):
    return add_rect(
        slide, cx - d / 2, cy - d / 2, d, d, fill=fill, line=line,
        line_width=line_width, shape=MSO_SHAPE.OVAL, name=name,
    )


# ---------------------------------------------------------------------------
# Page furniture
# ---------------------------------------------------------------------------
def new_slide(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = PAPER
    return s


def add_header(slide, section: str = "") -> None:
    add_text(
        slide, ML, 0.28, 7.2, 0.22,
        "技能分析 · 课程汇报", size=8, color=GRAY,
    )
    if section:
        add_text(
            slide, SW - MR - 5.6, 0.28, 5.6, 0.22,
            section, size=8, color=GRAY, align=PP_ALIGN.RIGHT,
        )
    add_line(slide, ML, 0.55, SW - MR, 0.55, color=RULE, width=0.6)


def add_footer(slide, page: int) -> None:
    add_text(
        slide, ML, 7.12, 9.2, 0.20,
        "数学建模多智能体学习与辅助平台 · 2026-11", size=8, color=GRAY,
    )
    add_text(
        slide, SW - MR - 0.9, 7.12, 0.9, 0.20,
        f"{page:02d}", size=8.5, color=GRAY, align=PP_ALIGN.RIGHT,
    )


def add_title(slide, title: str, subtitle: str | None = None, size: float = 24) -> None:
    add_text(slide, ML, 0.66, CW, 0.44, title, size=size, bold=True, color=GREEN,
             cn_font=FONT_SERIF, line_spacing=1.0)
    add_rect(slide, ML, 1.145, 0.52, 0.030, fill=BRICK)
    if subtitle:
        add_text(slide, ML, 1.19, CW, 0.28, subtitle, size=10.5, color=GRAY,
                 line_spacing=1.15)


def add_footnote(slide, text: str, y: float = 6.72, size: float = 8.0) -> None:
    add_line(slide, ML, y, SW - MR, y, color=RULE, width=0.5)
    add_text(slide, ML, y + 0.045, CW, 0.52, text, size=size, color=GRAY,
             line_spacing=1.12)


def add_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def add_quote(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    quote: str,
    source: str,
    size: float = 11.5,
    note: str | None = None,
    fill: RGBColor | None = None,
):
    if fill is not None:
        add_rect(slide, x, y, w, h, fill=fill)
    add_rect(slide, x, y, 0.045, h, fill=BRICK)
    lines = _est_lines(quote, w - 0.34, size)
    quote_h = lines * size * 1.30 / 72 + 0.08
    add_text(slide, x + 0.20, y + 0.12, w - 0.34, quote_h,
             quote, size=size, color=INK, cn_font=FONT_SERIF,
             line_spacing=1.30)
    src_y = y + 0.12 + quote_h + 0.06
    add_text(slide, x + 0.20, src_y, w - 0.34, 0.20,
             source, size=8.2, color=GRAY)
    if note:
        add_text(slide, x + 0.20, src_y + 0.22, w - 0.34, 0.40,
                 note, size=8.0, color=GRAY, line_spacing=1.15)


# ---------------------------------------------------------------------------
# Native table
# ---------------------------------------------------------------------------
def _est_lines(text: str, width_in: float, size_pt: float) -> int:
    usable = max(0.15, width_in - 0.14)
    cpl = max(1, int(usable * 72 / size_pt))
    n = 0
    for part in str(text).split("\n"):
        units = sum(1.0 if ord(ch) > 127 else 0.55 for ch in part)
        n += max(1, math.ceil(units / cpl))
    return n


def set_cell_borders(
    cell,
    *,
    left=None,
    right=None,
    top=None,
    bottom=None,
    left_w: float = 0.5,
    right_w: float = 0.5,
    top_w: float = 0.5,
    bottom_w: float = 0.5,
) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    spec = [
        ("a:lnL", left, left_w),
        ("a:lnR", right, right_w),
        ("a:lnT", top, top_w),
        ("a:lnB", bottom, bottom_w),
    ]
    for tag, _, _ in spec:
        for el in tcPr.findall(qn(tag)):
            tcPr.remove(el)
    for i, (tag, color, w) in enumerate(spec):
        ln = etree.Element(qn(tag))
        ln.set("w", str(int(w * 12700)))
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        if color is None:
            etree.SubElement(ln, qn("a:noFill"))
        else:
            sf = etree.SubElement(ln, qn("a:solidFill"))
            c = etree.SubElement(sf, qn("a:srgbClr"))
            c.set("val", str(color))
            d = etree.SubElement(ln, qn("a:prstDash"))
            d.set("val", "solid")
        tcPr.insert(i, ln)


def add_table(
    slide,
    x: float,
    y: float,
    col_widths: Sequence[float],
    rows: Sequence[Sequence[str]],
    font_size: float = 9.5,
    header_size: float | None = None,
    min_row_h: float = 0.56,
    header_h: float = 0.40,
    first_col_bold: bool = True,
    center_cols: Sequence[int] = (),
    highlight_rows: Sequence[int] = (),
    name: str | None = None,
):
    """Add a plain academic table: green header, thin horizontal rules only.

    rows[0] is the header. Row heights are estimates; PowerPoint expands them,
    so callers should leave vertical slack.
    """
    header_size = header_size or font_size
    nrows, ncols = len(rows), len(col_widths)
    total_w = sum(col_widths)

    heights = [header_h]
    for row in rows[1:]:
        lines = max(_est_lines(v, w, font_size) for v, w in zip(row, col_widths))
        heights.append(max(min_row_h, lines * font_size * 1.20 / 72 + 0.11))
    total_h = sum(heights)

    gf = slide.shapes.add_table(
        nrows, ncols, Inches(x), Inches(y), Inches(total_w), Inches(total_h)
    )
    if name:
        gf.name = name

    tbl = gf._element.graphic.graphicData.tbl
    tblPr = tbl.tblPr
    tblPr.set("firstRow", "0")
    tblPr.set("bandRow", "0")
    for el in tblPr.findall(qn("a:tableStyleId")):
        tblPr.remove(el)

    table = gf.table
    for i, w in enumerate(col_widths):
        table.columns[i].width = Inches(w)
    for i, h in enumerate(heights):
        table.rows[i].height = Inches(h)

    for r_idx, row in enumerate(rows):
        is_header = r_idx == 0
        is_last = r_idx == nrows - 1
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.margin_left = Inches(0.07)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.025)
            cell.margin_bottom = Inches(0.025)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE

            if is_header:
                cell.fill.solid()
                cell.fill.fore_color.rgb = GREEN
                color, bold = WHITE, True
                size = header_size
            else:
                cell.fill.solid()
                if r_idx in highlight_rows:
                    cell.fill.fore_color.rgb = HILITE
                elif r_idx % 2 == 0:
                    cell.fill.fore_color.rgb = LIGHT
                else:
                    cell.fill.fore_color.rgb = PAPER
                color = INK
                bold = first_col_bold and c_idx == 0
                size = font_size

            set_cell_borders(
                cell,
                bottom=(GREEN if (is_header or is_last) else RULE),
                bottom_w=(1.0 if is_header else (0.8 if is_last else 0.45)),
            )

            tf = cell.text_frame
            tf.word_wrap = True
            lines = str(val).split("\n")
            for j, line in enumerate(lines):
                p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
                p.alignment = PP_ALIGN.CENTER if c_idx in center_cols else PP_ALIGN.LEFT
                p.line_spacing = 1.08
                p.space_before = Pt(0)
                p.space_after = Pt(0)
                add_runs_to_paragraph(p, line, size, bold, color)
    return gf, total_h


# ---------------------------------------------------------------------------
# Timeline
# ---------------------------------------------------------------------------
def add_timeline(
    slide,
    x: float,
    y: float,
    w: float,
    items: Sequence[dict],
    year_size: float = 15,
    title_size: float = 10.5,
    detail_size: float = 8.6,
    label_w: float = 2.85,
) -> None:
    """Horizontal timeline: year above the line, event and note below."""
    add_line(slide, x, y, x + w, y, color=GREEN, width=1.0)
    n = len(items)
    first = x + label_w / 2
    last = x + w - label_w / 2
    step = 0 if n == 1 else (last - first) / (n - 1)
    for i, item in enumerate(items):
        cx = first + step * i
        accent = item.get("accent", False)
        add_circle(slide, cx, y, 0.105, fill=(BRICK if accent else GREEN))
        add_text(
            slide, cx - label_w / 2, y - 0.52, label_w, 0.32,
            item["year"], size=year_size, bold=True,
            color=(BRICK if accent else GREEN), align=PP_ALIGN.CENTER,
            latin_font=FONT_LATIN, line_spacing=1.0,
        )
        add_text(
            slide, cx - label_w / 2, y + 0.13, label_w, 0.30,
            item["title"], size=title_size, bold=True, color=INK,
            align=PP_ALIGN.CENTER, line_spacing=1.05,
        )
        if item.get("detail"):
            add_text(
                slide, cx - label_w / 2, y + 0.47, label_w, 0.60,
                item["detail"], size=detail_size, color=GRAY,
                align=PP_ALIGN.CENTER, line_spacing=1.12,
            )


# ---------------------------------------------------------------------------
# Code, pills, flow boxes, bar rows (deck-specific additions)
# ---------------------------------------------------------------------------
_CODE_KEYWORDS = {
    "def", "class", "if", "else", "elif", "for", "while", "return",
    "import", "from", "not", "in", "is", "and", "or", "None", "True",
    "False", "self", "true", "false", "null",
}


def _add_code_line(p, line: str, size: float) -> None:
    stripped = line.strip()
    if stripped.startswith("#") or stripped.startswith("//"):
        r = p.add_run()
        r.text = line
        set_run_font(r, size, False, RULE, FONT_CN, FONT_MONO)
        return
    for tok in re.split(r'("(?:[^"\\]|\\.)*"|\b\w+\b|\s+|[^\w\s])', line):
        if not tok:
            continue
        color = LIGHT
        bold = False
        if tok.startswith('"') and tok.endswith('"'):
            color = HILITE
        elif tok in _CODE_KEYWORDS:
            color = HILITE
            bold = True
        elif tok in "{}[]():,;":
            color = RULE
        r = p.add_run()
        r.text = tok
        set_run_font(r, size, bold, color, FONT_CN, FONT_MONO)


def add_code_block(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    code: str,
    label: str | None = None,
    size: float = 9.2,
):
    """Dark code panel with monospace Latin and CJK-capable East Asian font."""
    add_rect(slide, x, y, w, h, fill=GREEN)
    top = y + 0.10
    if label:
        add_text(slide, x + 0.14, y + 0.08, w - 0.28, 0.18, label,
                 size=7.9, color=RULE, latin_font=FONT_MONO, line_spacing=1.0)
        top = y + 0.32
    box = slide.shapes.add_textbox(
        Inches(x + 0.14), Inches(top), Inches(w - 0.28), Inches(h - (top - y) - 0.10)
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    lines = code.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = 1.14
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        _add_code_line(p, line, size)
    return box


def add_pill(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    fill: RGBColor = LIGHT,
    line: RGBColor = GREEN_MID,
    text_color: RGBColor = GREEN,
    size: float = 8.6,
    mono: bool = True,
    bold: bool = False,
):
    add_rect(slide, x, y, w, h, fill=fill, line=line, line_width=0.5,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    add_text(slide, x, y, w, h, text, size=size, bold=bold, color=text_color,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
             latin_font=(FONT_MONO if mono else FONT_LATIN), line_spacing=1.0)


def add_flow_box(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    detail: str = "",
    fill: RGBColor = LIGHT,
    line: RGBColor = GREEN_MID,
    accent: bool = False,
    title_size: float = 9.6,
    detail_size: float = 8.4,
):
    add_rect(slide, x, y, w, h, fill=fill, line=line, line_width=0.6)
    if accent:
        add_rect(slide, x, y, 0.045, h, fill=BRICK)
    add_text(slide, x + 0.12, y + 0.07, w - 0.22, 0.24, title,
             size=title_size, bold=True, color=INK, line_spacing=1.0)
    if detail:
        add_text(slide, x + 0.12, y + 0.33, w - 0.22, h - 0.38, detail,
                 size=detail_size, color=GRAY, line_spacing=1.18)
    return None


def add_bar_row(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    value: float,
    max_value: float,
    color: RGBColor = GREEN_MID,
    label_w: float = 1.55,
    value_w: float = 0.78,
    size: float = 8.8,
):
    add_text(slide, x, y, label_w, h, label, size=size, color=INK,
             anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.0)
    bx = x + label_w + 0.08
    bw = w - label_w - value_w - 0.16
    bh = h * 0.52
    by = y + (h - bh) / 2
    add_rect(slide, bx, by, bw, bh, fill=LIGHT)
    if value > 0:
        add_rect(slide, bx, by, max(0.02, bw * value / max_value), bh, fill=color)
    else:
        add_line(slide, bx, by + bh / 2, bx + 0.10, by + bh / 2, color=RULE, width=0.8)
    add_text(slide, x + w - value_w, y, value_w, h, f"{int(value)}", size=size,
             color=GREEN, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE,
             latin_font=FONT_LATIN, line_spacing=1.0)


def add_caption(slide, x: float, y: float, w: float, text: str,
                size: float = 8.0, color: RGBColor = GRAY) -> None:
    add_text(slide, x, y, w, 0.34, text, size=size, color=color,
             line_spacing=1.15)
