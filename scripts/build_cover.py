#!/usr/bin/env python3
"""Reproducible provisional book-inspired square cover using a supplied image.

Reference: Christopher Alexander's book-cover typography and quiet framing.
The supplied village-and-water engraving is incorporated faithfully, without
re-illustration. Requires Pillow: python -m pip install pillow.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SIZE = 3000


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True,
                        help="Unaltered user-supplied red circular village illustration")
    parser.add_argument("--output", type=Path, default=Path("living-patterns-cover.jpg"))
    parser.add_argument("--font", type=Path, required=True,
                        help="Old-style book serif font installed by the builder")
    parser.add_argument("--caption-font", type=Path, required=True)
    args = parser.parse_args()

    if not args.source.is_file():
        parser.error("Missing source image. Do not replace it with another illustration.")
    original = Image.open(args.source).convert("RGB")
    if original.width != original.height:
        parser.error("The source must be square and contain its original double ring.")
    # The source transferred to this publishing workspace is a compressed
    # derivative of the supplied engraving. Reconstruct its historical two-ink
    # separation from luminance so JPEG color blocks cannot appear as yellow/
    # green stains in the finished cover. This is a *provisional* treatment.
    raster = np.asarray(original, dtype=np.float32)
    shade = (raster[:, :, 0] * .21 + raster[:, :, 1] * .72 +
             raster[:, :, 2] * .07) < 180
    two_ink = np.empty(raster.shape, dtype=np.uint8)
    two_ink[:] = (249, 239, 215)
    two_ink[shade] = (209, 114, 94)
    original = Image.fromarray(two_ink, "RGB")
    width = SIZE
    pixels = np.asarray(original, dtype=np.float32)
    c = np.concatenate([
        pixels[:13, :13].reshape(-1, 3), pixels[:13, -13:].reshape(-1, 3),
        pixels[-13:, :13].reshape(-1, 3), pixels[-13:, -13:].reshape(-1, 3)
    ])
    paper = tuple(int(v) for v in np.median(c, axis=0))
    cover = Image.new("RGB", (width, width), paper)
    draw = ImageDraw.Draw(cover)
    vermilion, ink = (198, 59, 42), (30, 26, 22)
    draw.rectangle((129, 129, width - 129, width - 129), outline=vermilion, width=5)

    title_font = ImageFont.truetype(str(args.font), 306)
    caption_font = ImageFont.truetype(str(args.caption_font), 69)

    def center_text(text, y, font, spacing=0):
        advances = [draw.textlength(ch, font=font) for ch in text]
        total = sum(advances) + max(0, len(text) - 1) * spacing
        if not spacing:
            box = draw.textbbox((0, 0), text, font=font)
            draw.text(((width - total) / 2, y - box[1]), text, font=font, fill=ink)
        else:
            cursor = (width - total) / 2
            for char, advance in zip(text, advances):
                draw.text((int(cursor), y), char, font=font, fill=ink)
                cursor += advance + spacing

    center_text("LIVING", 272, title_font)
    center_text("PATTERNS", 565, title_font)
    draw.line((820, 952, 2180, 952), fill=(186, 72, 53), width=3)

    # Listener-approved adjustment: reduce the circular village engraving
    # to approximately HALF its previous 1715-pixel diameter, without moving
    # the title, border or subtitle. Keep its original center (y=1855.5).
    old_emblem_size = 1715
    emblem_size = round(old_emblem_size / 2)
    # Center on the whole square (1500,1500), not between title and subtitle.
    emblem_top = (width - emblem_size) // 2
    emblem = original.resize((emblem_size, emblem_size), Image.Resampling.LANCZOS)
    # Feather only the outer 12 pixels of the enlarged square, not the rings.
    yy, xx = np.ogrid[:emblem_size, :emblem_size]
    distance = np.minimum.reduce(np.broadcast_arrays(
        xx, yy, emblem_size - 1 - xx, emblem_size - 1 - yy))
    mask = Image.fromarray(
        np.uint8(np.clip(distance.astype(np.float32) / 12, 0, 1) * 255))
    cover.paste(emblem, ((width - emblem_size) // 2, emblem_top), mask)
    center_text("REFLECTIONS ON THE LIFE OF PLACES", 2772, caption_font, spacing=2.7)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    cover.save(args.output, quality=93, subsampling=0, optimize=True)
    thumb = args.output.with_name(args.output.stem + "-160.png")
    cover.resize((160, 160), Image.Resampling.LANCZOS).save(thumb)
    print(f"Created {args.output} ({args.output.stat().st_size} bytes) and {thumb}")


if __name__ == "__main__":
    main()
