# -*- coding: utf-8 -*-
"""Run build -> render -> contact sheet -> QA in one go."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def run(cmd: list[str], cwd: Path) -> None:
    print("\n$", " ".join(cmd))
    subprocess.run(cmd, cwd=str(cwd), check=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="v1")
    parser.add_argument("--skip-com", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    py = sys.executable

    run([py, "src/build_deck.py"], root)
    run([
        py, "src/render_deck.py",
        "--pptx", "output/技能分析_课程汇报.pptx",
        "--pdf", "output/技能分析_课程汇报.pdf",
        "--outdir", f"output/rendered/{args.version}",
    ], root)
    run([
        py, "src/make_contact_sheet.py",
        "--indir", f"output/rendered/{args.version}",
        "--out", f"output/contact-sheet-{args.version}.png",
    ], root)
    check_cmd = [
        py, "src/check_deck.py",
        "--pptx", "output/技能分析_课程汇报.pptx",
        "--pdf", "output/技能分析_课程汇报.pdf",
        "--out", f"output/qa_report_{args.version}.json",
    ]
    if args.skip_com:
        check_cmd.append("--skip-com")
    run(check_cmd, root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
