#!/usr/bin/env python3
"""Restore the ORIGINAL approved Living Patterns lettering, without moving art.

The first locally-approved December 2026 provisional artwork used EB Garamond
08 Regular for the two title lines and EB Garamond 12 Regular for the caption.
The first GitHub-published cover inadvertently substituted a visibly different
font. Later changes to emblem size/position perpetuated that substitution.

Use the last published (already correctly centered) 3000px JPEG and replace
ONLY the two title lines and the caption with the original font and geometry.
All other pixels, especially the center at (1500,1500), remain unchanged
before final JPEG encoding.

Temporary font files are used by the build only, never committed or shipped.
"""
from pathlib import Path
import argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SIZE = 3000
PAPER = (249,239,215)
INK = (30,26,22)
# Strictly disjoint from the red horizontal rule, frame, and engraved circle.
TITLE_RECT = (400,200,2600,860)
CAPTION_RECT = (650,2740,2350,2850)

EXPECTED = {
    "LIVING": (1013,273,1985,465),
    "PATTERNS": (789,566,2208,760),
    "caption": (845,2772,2152,2821),
}

def dark_extent(cover, bounds):
    x0,y0,x1,y1 = bounds
    a=np.asarray(cover.crop(bounds))
    mask=(a[:,:,0]<105)&(a[:,:,1]<105)&(a[:,:,2]<105)
    yy,xx=np.nonzero(mask)
    if not len(xx):
        raise RuntimeError("Rendered lettering is missing")
    return (int(xx.min()+x0),int(yy.min()+y0),
            int(xx.max()+x0),int(yy.max()+y0)),int(mask.sum())

def assert_target(name, actual):
    expected=EXPECTED[name]
    deltas=[abs(x-y) for x,y in zip(actual,expected)]
    if max(deltas)>16:
        raise RuntimeError(
            f"Original font metrics not reproduced: {name}: "
            f"{actual} rather than expected {expected}"
        )

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--title-font",type=Path,required=True)
    parser.add_argument("--caption-font",type=Path,required=True)
    args=parser.parse_args()

    with Image.open(args.source) as source_image:
        original=source_image.convert("RGB")
    if original.size!=(SIZE,SIZE):
        raise RuntimeError("Unexpected cover size")
    assert args.title_font.is_file() and args.caption_font.is_file()
    title=ImageFont.truetype(str(args.title_font),306)
    caption=ImageFont.truetype(str(args.caption_font),69)
    if "garamond" not in title.getname()[0].lower():
        raise RuntimeError("Wrong title font")
    if "garamond" not in caption.getname()[0].lower():
        raise RuntimeError("Wrong caption font")
    output=original.copy()
    draw=ImageDraw.Draw(output)

    # Erase only existing lettering, not the rule, border, circle or paper
    # elsewhere. The original artwork background is uniform cream here.
    draw.rectangle((TITLE_RECT[0], TITLE_RECT[1],
                    TITLE_RECT[2]-1, TITLE_RECT[3]-1),fill=PAPER)
    draw.rectangle((CAPTION_RECT[0], CAPTION_RECT[1],
                    CAPTION_RECT[2]-1, CAPTION_RECT[3]-1),fill=PAPER)

    def center(text,y,font,letter_spacing=0):
        widths=[draw.textlength(ch,font=font) for ch in text]
        measured=sum(widths)+letter_spacing*(len(text)-1)
        x=(SIZE-measured)/2
        if letter_spacing==0:
            bbox=draw.textbbox((0,0),text,font=font)
            draw.text((x,y-bbox[1]),text,font=font,fill=INK)
        else:
            for char,width in zip(text,widths):
                draw.text((int(x),y),char,font=font,fill=INK)
                x+=width+letter_spacing

    center("LIVING",272,title)
    center("PATTERNS",565,title)
    center("REFLECTIONS ON THE LIFE OF PLACES",2772,caption,2.7)

    # Ensure no detached fragments of the old, wider font survived in
    # the left or right margins of the title block. The new title begins
    # no further left than x=789 and ends no further right than x=2208.
    for x0,x1 in [(260,740),(2260,2740)]:
        region=np.asarray(output.crop((x0,250,x1,815)))
        if np.any(np.all(region < 125,axis=2)):
            raise RuntimeError(f"Stray old lettering remains in title margin {x0}:{x1}")

    for name,box in [
        ("LIVING",(700,260,2300,505)),
        ("PATTERNS",(700,555,2300,815)),
        ("caption",(700,2750,2300,2840)),
    ]:
        bbox,n=dark_extent(output,box)
        assert_target(name,bbox)
        print(f"Verified original {name} letterform placement: {bbox}; pixels={n}")

    old=np.asarray(original)
    new=np.asarray(output)
    unaffected=np.ones((SIZE,SIZE),dtype=bool)
    unaffected[TITLE_RECT[1]:TITLE_RECT[3],TITLE_RECT[0]:TITLE_RECT[2]]=False
    unaffected[CAPTION_RECT[1]:CAPTION_RECT[3],CAPTION_RECT[0]:CAPTION_RECT[2]]=False
    if not np.array_equal(old[unaffected],new[unaffected]):
        raise RuntimeError("Unintended changes to the illustration, border or red rule.")
    # Also explicitly verify the exact complete central circle region is intact.
    if not np.array_equal(old[1071:1929,1071:1929],
                          new[1071:1929,1071:1929]):
        raise RuntimeError("The circle or its center moved unexpectedly.")

    args.output.parent.mkdir(parents=True,exist_ok=True)
    output.save(args.output,quality=94,subsampling=0,optimize=True)
    thumb=args.output.with_name(args.output.stem+"-160.png")
    output.resize((160,160),Image.Resampling.LANCZOS).save(thumb)
    print(f"Restored approved font; written {args.output} and {thumb}")

if __name__=="__main__":
    main()
