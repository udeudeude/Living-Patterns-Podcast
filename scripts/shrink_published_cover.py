#!/usr/bin/env python3
"""Resize only the engraved center circle of the *published* cover.

Use the previously published December 11 cover as the source, rather than
rerendering fonts. All original lettering, fine rules, spacing and colors
remain pixel-for-pixel unchanged outside the old emblem rectangle.
The center stays fixed; the emblem diameter changes from 1715 to 858 pixels.
"""
from pathlib import Path
import argparse

from PIL import Image, ImageDraw

CANVAS = (3000, 3000)
OLD_DIAMETER = 1715
NEW_DIAMETER = round(OLD_DIAMETER / 2)
ORIGINAL_TOP = 998
PAPER = (249, 239, 215)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()

    with Image.open(args.source) as im:
        cover = im.convert("RGB")
    if cover.size != CANVAS:
        raise RuntimeError("Unexpected source-cover geometry; stop rather than erase wrong area.")

    left = (CANVAS[0] - OLD_DIAMETER) // 2
    box = (left, ORIGINAL_TOP, left + OLD_DIAMETER, ORIGINAL_TOP + OLD_DIAMETER)
    original_emblem = cover.crop(box)
    # Erase only the original 1715 x 1715 emblem field.
    # The historical paper tone matches the published compositor.
    draw = ImageDraw.Draw(cover)
    draw.rectangle((box[0], box[1], box[2]-1, box[3]-1), fill=PAPER)

    # Retain the exact engraved design: only scale down the existing image.
    smaller = original_emblem.resize((NEW_DIAMETER, NEW_DIAMETER), Image.Resampling.LANCZOS)
    top = ORIGINAL_TOP + (OLD_DIAMETER - NEW_DIAMETER) // 2
    x = (CANVAS[0] - NEW_DIAMETER) // 2
    cover.paste(smaller, (x, top))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    cover.save(args.output, quality=93, subsampling=0, optimize=True)
    thumb = args.output.with_name(args.output.stem + "-160.png")
    cover.resize((160, 160), Image.Resampling.LANCZOS).save(thumb)
    print(f"New emblem: {NEW_DIAMETER}px (previously {OLD_DIAMETER}px).")
    print(f"Wrote {args.output} ({args.output.stat().st_size} bytes) and {thumb}.")


if __name__ == "__main__":
    main()
