# -*- coding: utf-8 -*-
"""Build the 15-page course-report deck «技能分析»."""

from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")

import content as C  # noqa: E402
from theme import (  # noqa: E402
    BRICK, CW, FONT_CN, FONT_LATIN, FONT_MONO, FONT_SERIF, GRAY, GREEN,
    GREEN_MID, HILITE, INK, LIGHT, ML, MR, PAPER, RULE, SH, SW, WHITE,
    add_arrow_line, add_bar_row, add_caption, add_circle, add_code_block,
    add_flow_box, add_footer, add_footnote, add_header, add_line, add_notes,
    add_pill, add_quote, add_rect, add_table, add_text, add_title, new_slide,
)

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
OUT = ROOT / "output" / "技能分析_课程汇报.pptx"


# ---------------------------------------------------------------------------
# Small local helpers
# ---------------------------------------------------------------------------
def label(slide, x: float, y: float, text: str, size: float = 9.6) -> None:
    add_text(slide, x, y, 7.0, 0.22, text, size=size, bold=True, color=BRICK)


def bullet(slide, x: float, y: float, w: float, text: str,
           size: float = 8.8, color=INK) -> None:
    add_rect(slide, x, y + 0.075, 0.055, 0.055, fill=BRICK)
    add_text(slide, x + 0.14, y, w, 0.26, text, size=size, color=color,
             line_spacing=1.18)


def band(slide, x: float, y: float, w: float, h: float,
         fill=LIGHT, bar=None) -> None:
    add_rect(slide, x, y, w, h, fill=fill)
    if bar is not None:
        add_rect(slide, x, y, 0.045, h, fill=bar)


def page_header(slide, section: str, page: int) -> None:
    add_header(slide, section)
    add_footer(slide, page)
    add_notes(slide, C.NOTES[page])


# ---------------------------------------------------------------------------
# 1. Cover
# ---------------------------------------------------------------------------
def slide_cover(prs):
    s = new_slide(prs)
    add_line(s, 0.75, 0.60, 12.58, 0.60, color=GREEN, width=1.2)
    add_text(s, 0.75, 0.76, 9.0, 0.24, C.COVER["kicker"], size=8.8, color=GREEN_MID)

    add_text(s, 0.75, 1.38, 11.6, 0.66, C.COVER["title"], size=38, bold=True,
             color=GREEN, cn_font=FONT_SERIF, line_spacing=1.0)
    add_text(s, 0.75, 2.08, 11.8, 0.44, C.COVER["subtitle"], size=19.5, bold=True,
             color=INK, cn_font=FONT_SERIF, line_spacing=1.05)

    add_rect(s, 0.75, 2.78, 1.45, 0.045, fill=BRICK)
    add_text(s, 0.75, 2.96, 11.2, 0.82, C.COVER["abstract"], size=10.8,
             color=INK, line_spacing=1.55)

    cols = C.COVER["columns"]
    xs = [0.75, 4.75, 8.75]
    for (title, value, detail), x in zip(cols, xs):
        add_text(s, x, 4.06, 3.55, 0.20, title, size=8.6, color=BRICK)
        add_text(s, x, 4.30, 3.55, 0.28, value, size=11.6, bold=True, color=GREEN)
        add_text(s, x, 4.62, 3.55, 0.40, detail, size=8.6, color=GRAY,
                 line_spacing=1.18)
    add_line(s, 4.55, 4.06, 4.55, 5.12, color=RULE, width=0.5)
    add_line(s, 8.55, 4.06, 8.55, 5.12, color=RULE, width=0.5)

    add_line(s, 0.75, 5.42, 12.58, 5.42, color=RULE, width=0.6)
    add_text(s, 0.75, 5.60, 11.8, 0.26, C.COVER["meta_1"], size=10.0, color=INK)
    add_text(s, 0.75, 5.88, 11.8, 0.24, C.COVER["meta_2"], size=9.2, color=GRAY)

    add_text(s, 0.75, 6.58, 11.8, 0.22, C.COVER["footnote"], size=8.0, color=GRAY)
    add_text(s, SW - MR - 0.9, 7.12, 0.9, 0.20, "01", size=8.5, color=GRAY,
             align=PP_ALIGN.RIGHT)
    add_notes(s, C.NOTES[1])


# ---------------------------------------------------------------------------
# 2. Why skill as the unit of analysis
# ---------------------------------------------------------------------------
def slide_question(prs):
    s = new_slide(prs)
    add_header(s, "第一部分｜机器技能")
    add_title(s, "为什么用“技能”作分析单位？",
              "复杂能力不是一条更长的提示词，而是可命名、可匹配、可复用的能力单元")

    label(s, ML, 1.55, "三个旧问题")
    for i, (num, title, detail) in enumerate(C.PROBLEMS):
        y = 1.85 + i * 0.70
        add_rect(s, ML, y, 6.35, 0.62, fill=LIGHT)
        add_rect(s, ML, y, 0.035, 0.62, fill=BRICK)
        add_text(s, ML + 0.12, y + 0.11, 0.40, 0.30, num, size=11.5, bold=True,
                 color=BRICK, latin_font=FONT_LATIN)
        add_text(s, ML + 0.52, y + 0.065, 5.65, 0.25, title, size=10.5, bold=True,
                 color=INK)
        add_text(s, ML + 0.52, y + 0.315, 5.65, 0.24, detail, size=8.6, color=GRAY)

    add_rect(s, 7.20, 1.85, 5.58, 2.15, fill=GREEN)
    add_text(s, 7.45, 1.98, 5.08, 0.32, C.CLAIM["title"], size=14.0, bold=True,
             color=LIGHT, cn_font=FONT_SERIF, line_spacing=1.0)
    add_text(s, 7.45, 2.42, 5.08, 0.62, C.CLAIM["body"], size=12.0, color=HILITE,
             cn_font=FONT_SERIF, line_spacing=1.35)
    add_text(s, 7.45, 3.18, 5.08, 0.56, C.CLAIM["note"], size=8.8, color=RULE,
             line_spacing=1.25)

    band(s, ML, 4.42, CW, 1.16, fill=LIGHT)
    add_line(s, 4.55, 4.42, 4.55, 5.58, color=RULE, width=0.5)
    add_line(s, 8.55, 4.42, 8.55, 5.58, color=RULE, width=0.5)
    for (title, value, detail), x in zip(C.TWO_LINES, [0.78, 8.78]):
        add_text(s, x, 4.56, 3.55, 0.20, title, size=8.4, color=GRAY)
        add_text(s, x, 4.78, 3.55, 0.28, value, size=11.2, bold=True, color=GREEN)
        add_text(s, x, 5.10, 3.55, 0.22, detail, size=8.6, color=GRAY)
    add_text(s, 4.78, 4.72, 3.55, 0.26, "同一套组织原则", size=9.6, bold=True,
             color=BRICK, align=PP_ALIGN.CENTER)
    add_text(s, 4.78, 5.02, 3.55, 0.24, "单元 · 发现 · 匹配 · 装配 · 隔离", size=8.4,
             color=GRAY, align=PP_ALIGN.CENTER)

    add_text(s, ML, 5.92, CW, 0.28, C.TWO_LINES_NOTE, size=9.5, color=GREEN_MID)
    add_footer(s, 2)
    add_notes(s, C.NOTES[2])


# ---------------------------------------------------------------------------
# 3. Skill anatomy
# ---------------------------------------------------------------------------
def slide_skill_anatomy(prs):
    s = new_slide(prs)
    add_header(s, "第一部分｜机器技能")
    add_title(s, "Claude Code Skill：一个目录就是一项能力",
              "Skill = 目录 + SKILL.md；元数据先加载，正文按需加载，资源再按需加载")

    label(s, ML, 1.55, "目录结构")
    add_code_block(s, ML, 1.80, 4.35, 1.62, C.SKILL_TREE, label="tree", size=8.3)
    label(s, ML, 3.60, "SKILL.md")
    add_code_block(s, ML, 3.85, 4.35, 2.28, C.SKILL_MD, label="markdown", size=7.9)

    label(s, 5.30, 1.55, "三级渐进披露")
    add_line(s, 5.12, 1.85, 5.12, 5.66, color=GREEN, width=0.8)
    ys = [1.85, 3.15, 4.45]
    for (num, title, detail, cost), y in zip(C.SKILL_LEVELS, ys):
        add_rect(s, 5.35, y, 7.43, 1.18, fill=LIGHT)
        add_circle(s, 5.12, y + 0.59, 0.14, fill=GREEN)
        add_text(s, 5.55, y + 0.12, 0.60, 0.34, num, size=15.5, bold=True,
                 color=BRICK, latin_font=FONT_LATIN)
        add_text(s, 6.18, y + 0.10, 2.45, 0.28, title, size=10.5, bold=True,
                 color=INK)
        add_text(s, 6.18, y + 0.42, 4.45, 0.30, detail, size=9.1, color=GRAY)
        add_text(s, 10.85, y + 0.42, 1.75, 0.30, cost, size=8.4, color=GREEN_MID,
                 align=PP_ALIGN.RIGHT)

    band(s, ML, 5.90, CW, 0.46, fill=HILITE, bar=BRICK)
    add_text(s, ML + 0.18, 5.97, CW - 0.28, 0.28, C.SKILL_CALLOUT, size=10.5,
             color=INK, cn_font=FONT_SERIF)
    add_footnote(s, C.SKILL_FOOTNOTE, y=6.55, size=7.9)
    add_footer(s, 3)
    add_notes(s, C.NOTES[3])


# ---------------------------------------------------------------------------
# 4. Adjacent concepts
# ---------------------------------------------------------------------------
def slide_adjacent_concepts(prs):
    s = new_slide(prs)
    add_header(s, "第一部分｜机器技能")
    add_title(s, "Skill 与相邻概念的边界",
              "Skill 是“可复用知识与流程”，不等于常驻规则、子代理、工具协议或钩子")

    add_table(
        s, ML, 1.62, [1.55, 2.05, 2.85, 2.55, 3.23],
        [C.ADJACENT_HEAD] + C.ADJACENT,
        font_size=9.1, header_size=9.1, min_row_h=0.62, header_h=0.38,
        first_col_bold=True,
    )
    add_text(s, ML, 5.35, CW, 0.50, C.ADJACENT_HINT, size=9.5, color=GREEN_MID,
             line_spacing=1.30)
    add_footnote(s, C.ADJACENT_FOOTNOTE, y=6.55, size=7.9)
    add_footer(s, 4)
    add_notes(s, C.NOTES[4])


# ---------------------------------------------------------------------------
# 5. Isomorphic implementation
# ---------------------------------------------------------------------------
def slide_isomorphic(prs):
    s = new_slide(prs)
    add_header(s, "第一部分｜机器技能")
    add_title(s, "同构实践：通用形态与本项目实现",
              "本项目参考 DSH dsh-skill，与 Claude Code 是同一类设计，不是同一实现")

    add_table(
        s, ML, 1.62, [1.45, 3.15, 4.55, 3.08],
        [C.ISO_HEAD] + C.ISO_ROWS,
        font_size=9.0, header_size=9.2, min_row_h=0.62, header_h=0.38,
        first_col_bold=True,
    )
    band(s, ML, 5.55, CW, 0.62, fill=HILITE, bar=BRICK)
    add_text(s, ML + 0.20, 5.66, CW - 0.32, 0.40, C.ISO_QUOTE, size=11.0,
             color=INK, cn_font=FONT_SERIF)
    add_footnote(s, C.ISO_FOOTNOTE, y=6.55, size=7.9)
    add_footer(s, 5)
    add_notes(s, C.NOTES[5])


# ---------------------------------------------------------------------------
# 6. Skill catalog
# ---------------------------------------------------------------------------
def slide_skill_catalog(prs):
    s = new_slide(prs)
    add_header(s, "第一部分｜机器技能")
    add_title(s, "本项目技能图谱：7 个技能，四类职责",
              "7 个技能覆盖建模、验证、写作、出图；技能 ≠ agent")

    add_table(
        s, ML, 1.55, [1.35, 3.15, 3.00, 3.25, 1.48],
        [C.SKILLS_HEAD] + C.SKILLS,
        font_size=9.0, header_size=9.2, min_row_h=0.48, header_h=0.36,
        first_col_bold=True, highlight_rows=(6, 7),
    )
    add_text(s, ML, 5.45, CW, 0.50, C.SKILLS_HINT, size=9.3, color=GREEN_MID,
             line_spacing=1.28)
    add_footnote(s, C.SKILLS_FOOTNOTE, y=6.55, size=7.9)
    add_footer(s, 6)
    add_notes(s, C.NOTES[6])


# ---------------------------------------------------------------------------
# 7. Resolve logic
# ---------------------------------------------------------------------------
def slide_resolve_logic(prs):
    s = new_slide(prs)
    add_header(s, "第一部分｜机器技能")
    add_title(s, "装配逻辑：题型 × 角色的两次过滤",
              "planner 先按题型生成目录，各 agent 再按角色过滤；description 不参与匹配")

    label(s, ML, 1.55, "两次过滤")
    ys = [1.82, 2.82, 3.82, 4.82]
    for i, ((title, detail), y) in enumerate(zip(C.RESOLVE_STEPS, ys)):
        add_flow_box(s, ML, y, 6.60, 0.72, title, detail,
                     fill=(HILITE if i == 1 else LIGHT),
                     accent=(i == 1), title_size=9.4, detail_size=8.0)
        if i < 3:
            add_arrow_line(s, 0.90, y + 0.72, 0.90, y + 1.00,
                           color=GREEN_MID, width=1.0)

    add_code_block(s, 7.45, 1.82, 5.33, 2.75, C.MATCHES_CODE, label="python", size=8.4)
    band(s, 7.45, 4.75, 5.33, 1.05, fill=HILITE, bar=BRICK)
    add_text(s, 7.62, 4.84, 5.00, 0.88, C.RESOLVE_CALLOUT, size=8.5, color=INK,
             line_spacing=1.22)
    add_text(s, ML, 5.95, CW, 0.28, C.RESOLVE_HINT, size=9.0, color=GREEN_MID)
    add_footnote(s, C.RESOLVE_FOOTNOTE, y=6.55, size=7.9)
    add_footer(s, 7)
    add_notes(s, C.NOTES[7])


# ---------------------------------------------------------------------------
# 8. Real plan event
# ---------------------------------------------------------------------------
def slide_plan_case(prs):
    s = new_slide(prs)
    add_header(s, "第一部分｜机器技能")
    add_title(s, "一次真实装配：优化题命中 5 个技能",
              "一条端到端测试任务的 plan 事件：5 命中、2 未命中")

    add_code_block(s, ML, 1.62, 5.55, 3.45, C.PLAN_JSON, label="json", size=8.8)
    add_text(s, ML, 5.22, 5.55, 0.24, "端到端测试任务 · 2026-10-23 · 5 / 7 命中",
             size=8.2, color=GRAY)

    for i, (name, reason, priority) in enumerate(C.PLAN_CARDS):
        y = 1.62 + i * 0.62
        add_rect(s, 6.35, y, 6.43, 0.54, fill=LIGHT)
        add_rect(s, 6.35, y, 0.035, 0.54, fill=GREEN_MID)
        add_text(s, 6.48, y + 0.055, 3.55, 0.24, name, size=9.0, bold=True,
                 color=GREEN, latin_font=FONT_MONO)
        add_text(s, 6.48, y + 0.295, 4.85, 0.20, reason, size=7.9, color=GRAY)
        add_text(s, 11.95, y + 0.10, 0.65, 0.28, priority, size=10.0, bold=True,
                 color=BRICK, align=PP_ALIGN.RIGHT, latin_font=FONT_LATIN)

    add_text(s, 6.35, 4.88, 6.43, 0.42, C.PLAN_MISSED, size=8.4, color=INK,
             line_spacing=1.25)
    add_text(s, 6.35, 5.38, 6.43, 0.24, C.PLAN_ORDER, size=8.4, color=INK)
    add_text(s, ML, 5.92, CW, 0.26, "旧任务的 plan 事件没有 skills 字段；前端空数组不渲染。",
             size=9.0, color=GREEN_MID)
    add_footnote(s, C.PLAN_FOOTNOTE, y=6.55, size=7.9)
    add_footer(s, 8)
    add_notes(s, C.NOTES[8])


# ---------------------------------------------------------------------------
# 9. Prompt assembly
# ---------------------------------------------------------------------------
def slide_prompt_assembly(prs):
    s = new_slide(prs)
    add_header(s, "第一部分｜机器技能")
    add_title(s, "进入提示词：单份 6000 上限与角色装配",
              "技能正文只追加到 system prompt 的“## 专业技能”，不改图拓扑")

    label(s, ML, 1.55, "装配路径")
    ys = [1.82, 2.74, 3.66, 4.58]
    for i, ((title, detail), y) in enumerate(zip(C.ASSEMBLY_STACK, ys)):
        add_flow_box(s, ML, y, 5.35, 0.72, title, detail,
                     fill=(HILITE if i == 3 else LIGHT),
                     accent=(i == 3), title_size=9.3, detail_size=8.1)
        if i < 3:
            add_arrow_line(s, 0.90, y + 0.72, 0.90, y + 0.92,
                           color=GREEN_MID, width=1.0)

    label(s, 6.25, 1.55, "单份正文长度 vs 6000 上限")
    for i, (name, value) in enumerate(C.SKILL_BODIES):
        add_bar_row(s, 6.25, 1.95 + i * 0.39, 6.53, 0.32, name, value, 6000,
                    color=GREEN_MID, size=8.3, label_w=2.15, value_w=0.70)
    cap_x = 6.25 + 2.15 + 0.08 + (6.53 - 2.15 - 0.70 - 0.16)
    add_line(s, cap_x, 1.90, cap_x, 4.78, color=BRICK, width=0.8,
             dash=MSO_LINE_DASH_STYLE.DASH)
    add_text(s, cap_x - 0.52, 1.68, 0.48, 0.18, "6000", size=7.9, color=BRICK,
             align=PP_ALIGN.RIGHT, latin_font=FONT_LATIN)
    add_text(s, 6.25, 4.78, 6.53, 0.20, "最长 3593，未触发截断。", size=8.0, color=GRAY)

    band(s, 6.25, 5.02, 6.53, 0.80, fill=LIGHT)
    add_text(s, 6.37, 5.07, 6.30, 0.20, "按角色拼接后（字符）", size=8.2, bold=True,
             color=BRICK)
    add_text(s, 6.37, 5.30, 6.30, 0.20,
             "analysis 0 · modeling 1041 · data_preprocessing 5766",
             size=8.0, color=INK, latin_font=FONT_LATIN)
    add_text(s, 6.37, 5.52, 6.30, 0.20,
             "solving 5766 · verification 833 · writing 986",
             size=8.0, color=INK, latin_font=FONT_LATIN)
    add_text(s, 6.37, 5.74, 6.30, 0.18, "拼接小节不设总上限。", size=7.9, color=GRAY)

    band(s, ML, 5.95, CW, 0.55, fill=LIGHT)
    for i, text in enumerate(C.ASSEMBLY_CONSTRAINTS):
        bullet(s, ML + 0.16, 5.99 + i * 0.21, CW - 0.34, text, size=7.9)
    add_footnote(s, C.ASSEMBLY_FOOTNOTE, y=6.55, size=7.9)
    add_footer(s, 9)
    add_notes(s, C.NOTES[9])


# ---------------------------------------------------------------------------
# 10. Failure modes
# ---------------------------------------------------------------------------
def slide_failure_modes(prs):
    s = new_slide(prs)
    add_header(s, "第一部分｜机器技能")
    add_title(s, "失效分析：技能也会“悄悄失效”",
              "最危险的不是报错，而是技能没装上、任务照样成功")

    add_table(
        s, ML, 1.60, [2.20, 4.60, 3.00, 2.43],
        [C.FAIL_HEAD] + C.FAIL_ROWS,
        font_size=8.8, header_size=9.2, min_row_h=0.80, header_h=0.38,
        first_col_bold=True,
    )
    band(s, ML, 4.95, CW, 0.62, fill=HILITE, bar=BRICK)
    add_text(s, ML + 0.20, 5.06, CW - 0.32, 0.40, C.FAIL_QUOTE, size=11.0,
             color=INK, cn_font=FONT_SERIF)
    add_text(s, ML, 5.78, CW, 0.30, C.FAIL_HINT, size=8.5, color=GRAY)
    add_footnote(s, C.FAIL_FOOTNOTE, y=6.55, size=7.9)
    add_footer(s, 10)
    add_notes(s, C.NOTES[10])


# ---------------------------------------------------------------------------
# 11. Transition
# ---------------------------------------------------------------------------
def slide_transition(prs):
    s = new_slide(prs)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = GREEN

    add_text(s, ML, 0.28, 7.2, 0.22, "技能分析 · 课程汇报", size=8, color=RULE)
    add_text(s, SW - MR - 5.6, 0.28, 5.6, 0.22, "第二部分｜人的分工", size=8,
             color=RULE, align=PP_ALIGN.RIGHT)
    add_line(s, ML, 0.55, SW - MR, 0.55, color=GREEN_MID, width=0.6)

    add_text(s, 0.75, 0.92, 11.8, 0.52, "从机器技能到人的技能", size=28,
             bold=True, color=LIGHT, cn_font=FONT_SERIF, line_spacing=1.0)
    add_text(s, 0.75, 1.58, 11.8, 0.28,
             "同一个组织问题换对象：单元、发现、匹配、装配、隔离",
             size=10.5, color=RULE)

    for x, title, rows in [
        (0.80, "机器技能", C.TRANSITION_LEFT),
        (6.95, "人的分工", C.TRANSITION_RIGHT),
    ]:
        add_text(s, x, 2.30, 5.55, 0.30, title, size=12.5, bold=True, color=HILITE)
        add_line(s, x, 2.66, x + 5.55, 2.66, color=GREEN_MID, width=0.8)
        for i, (key, value) in enumerate(rows):
            y = 2.86 + i * 0.55
            add_text(s, x, y, 1.00, 0.24, key, size=8.5, color=RULE)
            add_text(s, x + 1.10, y - 0.03, 4.40, 0.26, value, size=10.2,
                     color=LIGHT)
            add_line(s, x, y + 0.40, x + 5.55, y + 0.40, color=GREEN_MID, width=0.3)

    add_text(s, 0.75, 5.92, 11.8, 0.54, C.TRANSITION_LINE, size=11.2, color=HILITE,
             cn_font=FONT_SERIF, line_spacing=1.30)
    add_text(s, ML, 7.12, 9.2, 0.20, "数学建模多智能体学习与辅助平台 · 2026-11",
             size=8, color=RULE)
    add_text(s, SW - MR - 0.9, 7.12, 0.9, 0.20, "11", size=8.5, color=RULE,
             align=PP_ALIGN.RIGHT)
    add_notes(s, C.NOTES[11])


# ---------------------------------------------------------------------------
# 12. Team
# ---------------------------------------------------------------------------
def slide_team(prs):
    s = new_slide(prs)
    add_header(s, "第二部分｜人的分工")
    add_title(s, "三条能力线：三个人怎么分工",
              "两位写代码、一位做材料；按三种性质的工作分工，不按工作量切")

    add_text(s, ML, 1.55, CW, 0.24, C.TEAM_HEADER, size=9.0, color=GRAY)

    xs = [0.55, 4.69, 8.83]
    for (title, bullets, output), x in zip(C.TEAM_CARDS, xs):
        add_rect(s, x, 1.90, 3.95, 3.35, fill=LIGHT)
        add_rect(s, x, 1.90, 3.95, 0.06, fill=GREEN)
        add_text(s, x + 0.18, 2.08, 3.55, 0.56, title, size=11.2, bold=True,
                 color=GREEN, line_spacing=1.12)
        for j, item in enumerate(bullets):
            bullet(s, x + 0.18, 2.82 + j * 0.34, 3.55, item, size=8.8)
        add_line(s, x + 0.18, 4.26, x + 3.77, 4.26, color=RULE, width=0.5)
        add_text(s, x + 0.18, 4.44, 3.55, 0.45, output, size=8.6, color=GREEN_MID,
                 line_spacing=1.18)

    band(s, ML, 5.45, CW, 0.62, fill=HILITE, bar=BRICK)
    add_text(s, ML + 0.20, 5.56, CW - 0.32, 0.40, C.TEAM_PROTOCOL, size=10.8,
             color=INK, cn_font=FONT_SERIF)
    add_footnote(s, C.TEAM_FOOTNOTE, y=6.55, size=7.9)
    add_footer(s, 12)
    add_notes(s, C.NOTES[12])


# ---------------------------------------------------------------------------
# 13. Collaboration protocol
# ---------------------------------------------------------------------------
def slide_collaboration(prs):
    s = new_slide(prs)
    add_header(s, "第二部分｜人的分工")
    add_title(s, "协作协议：三个人如何保持“同一份上下文”",
              "接口文档、CI、交叉校对、统一口径，是三个人的“协议”")

    add_table(
        s, ML, 1.62, [1.55, 4.60, 2.55],
        [C.COLLAB_HEAD] + C.COLLAB_ROWS,
        font_size=8.8, header_size=9.2, min_row_h=0.72, header_h=0.38,
        first_col_bold=True,
    )
    pic = ASSETS / "solution-timeline-2026-08.png"
    if pic.exists():
        s.shapes.add_picture(str(pic), Inches(9.35), Inches(1.62),
                             Inches(3.43), Inches(1.93))
        add_rect(s, 9.35, 1.62, 3.43, 1.93, fill=None, line=RULE, line_width=0.6)
    add_caption(s, 9.35, 3.62, 3.43, C.COLLAB_CAPTION, size=7.9)

    band(s, ML, 5.15, 8.70, 0.62, fill=HILITE, bar=BRICK)
    add_text(s, ML + 0.20, 5.26, 8.34, 0.40, C.COLLAB_QUOTE, size=10.5,
             color=INK, cn_font=FONT_SERIF)
    add_footnote(s, C.COLLAB_FOOTNOTE, y=6.55, size=7.9)
    add_footer(s, 13)
    add_notes(s, C.NOTES[13])


# ---------------------------------------------------------------------------
# 14. Synthesis
# ---------------------------------------------------------------------------
def slide_synthesis(prs):
    s = new_slide(prs)
    add_header(s, "第二部分｜人的分工")
    add_title(s, "两条线的对照：同构，但不相同",
              "机器可复制、可测试；人不可复制，只能靠文档与交叉校对降低单点风险")

    add_table(
        s, ML, 1.60, [1.70, 3.10, 3.15, 4.28],
        [C.SYN_HEAD] + C.SYN_ROWS,
        font_size=9.0, header_size=9.2, min_row_h=0.55, header_h=0.38,
        first_col_bold=True,
    )
    band(s, ML, 5.45, CW, 0.62, fill=HILITE, bar=BRICK)
    add_text(s, ML + 0.20, 5.56, CW - 0.32, 0.40, C.SYN_QUOTE, size=10.5,
             color=INK, cn_font=FONT_SERIF, line_spacing=1.15)
    add_footnote(s, "本页为第 3–13 页的对照归纳。", y=6.55, size=7.9)
    add_footer(s, 14)
    add_notes(s, C.NOTES[14])


# ---------------------------------------------------------------------------
# 15. Conclusion
# ---------------------------------------------------------------------------
def slide_conclusion(prs):
    s = new_slide(prs)
    add_header(s, "结论")
    add_title(s, "结论：把“会做”变成“可组织”",
              "三条结论、三步下一步，以及一条可复核的证据链")

    xs = [0.55, 4.69, 8.83]
    for (num, text), x in zip(C.CONCLUSIONS, xs):
        add_rect(s, x, 1.65, 3.95, 1.55, fill=LIGHT)
        add_text(s, x + 0.18, 1.78, 0.60, 0.36, num, size=17.0, bold=True,
                 color=BRICK, latin_font=FONT_LATIN)
        add_text(s, x + 0.18, 2.26, 3.55, 0.82, text, size=9.3, color=INK,
                 line_spacing=1.32)

    label(s, ML, 3.45, "下一步")
    for i, text in enumerate(C.NEXT_STEPS):
        bullet(s, ML + 0.02, 3.72 + i * 0.30, CW - 0.10, text, size=8.8)

    add_text(s, ML, 4.85, CW, 0.52, C.CLOSING, size=13.2, color=GREEN,
             cn_font=FONT_SERIF, line_spacing=1.15)
    band(s, ML, 6.05, CW, 0.38, fill=LIGHT)
    add_text(s, ML, 6.10, CW, 0.26, C.EVIDENCE, size=9.0, color=GREEN,
             align=PP_ALIGN.CENTER, latin_font=FONT_MONO)
    add_text(s, ML, 6.55, CW, 0.26, C.SOURCES_LINE, size=7.9, color=GRAY,
             line_spacing=1.10)
    add_footer(s, 15)
    add_notes(s, C.NOTES[15])


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
def build() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)

    cp = prs.core_properties
    cp.title = "技能分析：技能如何被组织"
    cp.subject = "课程汇报"
    cp.author = "张信哲、靳舒、朱轶笑"
    cp.category = "课程汇报"
    cp.comments = "Claude Code Skill 机制与 MathModelAgent 同构实践；15 页。"

    slide_cover(prs)
    slide_question(prs)
    slide_skill_anatomy(prs)
    slide_adjacent_concepts(prs)
    slide_isomorphic(prs)
    slide_skill_catalog(prs)
    slide_resolve_logic(prs)
    slide_plan_case(prs)
    slide_prompt_assembly(prs)
    slide_failure_modes(prs)
    slide_transition(prs)
    slide_team(prs)
    slide_collaboration(prs)
    slide_synthesis(prs)
    slide_conclusion(prs)

    assert len(prs.slides) == 15, f"expected 15 slides, got {len(prs.slides)}"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(f"Saved: {OUT} ({len(prs.slides)} slides)")
    return OUT


if __name__ == "__main__":
    build()
