# -*- coding: utf-8 -*-
"""Build a contact sheet from rendered slide PNGs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
]


def load_font(size: int):
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--indir", default="output/rendered/v1")
    parser.add_argument("--out", default="output/contact-sheet-v1.png")
    parser.add_argument("--cols", type=int, default=4)
    parser.add_argument("--thumb-w", type=int, default=480)
    parser.add_argument("--gap", type=int, default=18)
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    indir = (root / args.indir).resolve() if not Path(args.indir).is_absolute() else Path(args.indir)
    out = (root / args.out).resolve() if not Path(args.out).is_absolute() else Path(args.out)

    files = sorted(indir.glob("slide-*.png"))
    if not files:
        print(f"ERROR: no slide-*.png in {indir}")
        return 1

    thumb_w = args.thumb_w
    thumb_h = int(thumb_w * 9 / 16)
    label_h = 28
    cols = args.cols
    rows = (len(files) + cols - 1) // cols
    gap = args.gap
    title_h = 46

    width = cols * thumb_w + (cols + 1) * gap
    height = title_h + rows * (thumb_h + label_h) + (rows + 1) * gap
    sheet = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(sheet)

    title_font = load_font(22)
    label_font = load_font(16)
    draw.text((gap, 12), "技能分析 · 课程汇报｜Contact Sheet", fill="#14213D", font=title_font)

    for idx, f in enumerate(files):
        r, c = divmod(idx, cols)
        x = gap + c * (thumb_w + gap)
        y = title_h + gap + r * (thumb_h + label_h + gap)
        img = Image.open(f).convert("RGB")
        img.thumbnail((thumb_w, thumb_h), Image.LANCZOS)
        # center thumbnail
        ox = x + (thumb_w - img.width) // 2
        oy = y + (thumb_h - img.height) // 2
        sheet.paste(img, (ox, oy))
        draw.rectangle([x, y, x + thumb_w, y + thumb_h], outline="#D9DEE7", width=1)
        draw.text((x, y + thumb_h + 4), f.stem.replace("slide-", "Slide "), fill="#5C677D", font=label_font)

    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=92)
    print(f"Saved contact sheet: {out}  ({len(files)} slides, {sheet.size[0]}x{sheet.size[1]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
