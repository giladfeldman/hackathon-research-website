"""Text measuring, colours and contrast, shared by the deck builder and the deck checker."""
import re
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

FONTS = {
    False: ("C:/Windows/Fonts/arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    True: ("C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
           "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
}
LINE = 1.2      # line height as a multiple of the font size
SLACK = 0.995   # share of the box width we allow ourselves to fill


@lru_cache(None)
def font(bold):
    for f in FONTS[bold]:
        if Path(f).is_file():
            return ImageFont.truetype(f, 200)
    raise SystemExit("Arial (or Liberation Sans) was not found, so text cannot be measured. Install one of them.")


def width(text, size, bold=False):
    """Width in inches."""
    return font(bold).getlength(text) / 200 * size / 72


def lines(runs, size, box):
    """Number of lines for [(text, bold), ...] wrapped into a box of `box` inches."""
    n = 1
    x = 0.0
    for text, bold in runs:
        for word in re.findall(r"\n|[^\s]+|[ \t]+", text):
            if word == "\n":
                n, x = n + 1, 0.0
                continue
            w = width(word, size, bold)
            if word.isspace():
                x += w
            elif x + w > box * SLACK and x > 0:
                n, x = n + 1, w
            else:
                x += w
            if not word.isspace() and w > box * SLACK:
                raise ValueError(f"the word '{word}' is wider than its box ({w:.1f} > {box:.1f} in)")
    return n


def height(runs, size, box):
    return lines(runs, size, box) * size * LINE / 72


def runs(text):
    """'plain **bold** plain' -> [(text, bold), ...]"""
    out = [(t, i % 2 == 1) for i, t in enumerate(str(text).split("**")) if t]
    return out or [("", False)]


def luminance(hexcode):
    v = [int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    v = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(a, b):
    a, b = luminance(a), luminance(b)
    return (max(a, b) + .05) / (min(a, b) + .05)


def theme_colours(prs):
    """{'dk1': 'RRGGBB', ...} from the first slide master's theme."""
    from lxml import etree
    master = prs.slide_masters[0].part
    theme = next(r.target_part for r in master.rels.values() if r.reltype.endswith("/theme"))
    root = etree.fromstring(theme.blob)
    a = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    out = {}
    for el in root.find(f".//{a}clrScheme"):
        out[el.tag.replace(a, "")] = el[0].get("val") if el[0].get("lastClr") is None else el[0].get("lastClr")
    return out
