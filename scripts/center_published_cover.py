#!/usr/bin/env python3
"""Center the already-approved small village emblem on the complete cover.

The current published 3000x3000 image has an 858-pixel square containing the
red circular engraving, whose center is y=1855. That is centered in the space
between title and subtitle, not the square cover. Preserve all typography,
rules, and illustration pixels while moving only this region to (1500,1500).
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SIZE = 3000
EMBLEM_SIZE = 858
OLD_TOP = 998 + (1715 - EMBLEM_SIZE) // 2
NEW_TOP = (SIZE - EMBLEM_SIZE) // 2
LEFT = (SIZE - EMBLEM_SIZE) // 2
PAPER = (249, 239, 215)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    with Image.open(args.source) as img:
        cover = img.convert("RGB")
    if cover.size != (SIZE, SIZE):
        raise RuntimeError(f"Unexpected artwork size {cover.size}")

    original = np.asarray(cover).copy()
    old_box = (LEFT, OLD_TOP, LEFT + EMBLEM_SIZE, OLD_TOP + EMBLEM_SIZE)
    part = cover.crop(old_box)
    ImageDraw.Draw(cover).rectangle(
        (LEFT, OLD_TOP, LEFT + EMBLEM_SIZE - 1, OLD_TOP + EMBLEM_SIZE - 1),
        fill=PAPER,
    )
    cover.paste(part, (LEFT, NEW_TOP))

    # Exact positional and non-destructive assertions before JPEG compression.
    if NEW_TOP + EMBLEM_SIZE / 2 != SIZE / 2:
        raise RuntimeError("The circle is not centered on the entire 3000px square.")
    arr = np.asarray(cover)
    preserved = np.ones((SIZE, SIZE), dtype=bool)
    preserved[OLD_TOP:OLD_TOP + EMBLEM_SIZE, LEFT:LEFT + EMBLEM_SIZE] = False
    preserved[NEW_TOP:NEW_TOP + EMBLEM_SIZE, LEFT:LEFT + EMBLEM_SIZE] = False
    if not np.array_equal(arr[preserved], original[preserved]):
        raise RuntimeError("Unexpected change to title, border, subtitle or other artwork.")
    emblem = arr[NEW_TOP:NEW_TOP + EMBLEM_SIZE, LEFT:LEFT + EMBLEM_SIZE]
    # Red linework needs to remain present after the copy.
    red = (emblem[:, :, 0] > emblem[:, :, 1] * 1.27) & (
        emblem[:, :, 0] > emblem[:, :, 2] * 1.23)
    if int(red.sum()) < 2500:
        raise RuntimeError("The original red engraved circle was not preserved.")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    cover.save(args.output, quality=93, subsampling=0, optimize=True)
    thumb = args.output.with_name(args.output.stem + "-160.png")
    cover.resize((160, 160), Image.Resampling.LANCZOS).save(thumb)
    print(f"Centered emblem at {(SIZE/2, SIZE/2)}; moved {OLD_TOP-NEW_TOP}px upward.")
    print(f"Wrote {args.output} ({args.output.stat().st_size} bytes) and {thumb}")


if __name__ == "__main__":
    main()
