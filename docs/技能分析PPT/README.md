# 技能分析 · 课程汇报 PPT

15 页中文课程汇报，双线叙事：Claude Code Skill 机制 + MathModelAgent 同构案例 + 三人分工。

## 构建

使用**系统 Python**（不要用 `python -I`，也不要用 `Math_agent/.venv`）：

```powershell
cd docs\技能分析PPT
python -m pip install -r requirements.txt

# 1) 事实核验（读取 Math_agent 源码；任务事件缺失时用 content/plan_event.jsonl 回退）
python src\fact_check.py --repo ..\..

# 2) 一键构建 → PDF → 200 DPI PNG → 缩略图 → QA
python src\run_all.py --version v1
```

> `output/` 下已提交最终 PPTX 与 PDF；`output/rendered/`、缩略图与 QA 报告是本地构建产物，已由 `.gitignore` 排除。
> `fact_check.py` 的团队分工原文检查依赖本工作区的 `答辩准备/q3_data.py`，缺失时会打印警告并跳过。

分步：

```powershell
python src\build_deck.py
python src\render_deck.py --pptx output\技能分析_课程汇报.pptx --pdf output\技能分析_课程汇报.pdf --outdir output\rendered\v1
python src\make_contact_sheet.py --indir output\rendered\v1 --out output\contact-sheet-v1.png
python src\check_deck.py --pptx output\技能分析_课程汇报.pptx --pdf output\技能分析_课程汇报.pdf --out output\qa_report_v1.json
```

## 产物

- `output/技能分析_课程汇报.pptx` — 可编辑源文件
- `output/技能分析_课程汇报.pdf` — 放映/传阅版
- `output/rendered/v1/slide-*.png` — 200 DPI 逐页图
- `output/contact-sheet-v1.png` — 15 页缩略图
- `output/qa_report_v1.json` — 自动 QA 报告

## 结构

- `src/theme.py` — 视觉系统（复用同机审计学通论工程的 `theme.py` 骨架，新增代码块、标签、流程图、条形图 helper）
- `src/content.py` — 15 页文案、数据、讲稿备注
- `src/build_deck.py` — 15 个 `slide_xxx()` 函数
- `src/fact_check.py` — 对 `app.skills.loader` 与 `e2e_test.jsonl` 的事实断言
- `src/check_deck.py` — 字体/色板/对比度/越界/COM 溢出/PDF 缺字/禁用词
- `src/render_deck.py` — PowerPoint COM → PDF → PNG
- `content/fact-ledger.md` — 事实与来源清单

## 边界

- 不现场运行系统、不重新截图；唯一截图是 2026-08 历史界面图，已遮挡账号名与 Task ID。
- 本项目技能系统参考 DSH `dsh-skill`，与 Claude Code 是**同构设计**，不是同一实现。
- 全部数字由 `fact_check.py` 从当前工作区实测；文档旧稿的过期口径不作为正文数字。
