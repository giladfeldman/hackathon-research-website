"""Check a finished .pptx, whoever made it. Exit 0 only when every check passes.

    python check_deck.py deck.pptx [--forbid words.txt]

Checks: notes on every slide, a description on every picture and chart, text at least 14 point, text that fits its box,
text contrast, no overlap between text boxes, one-line titles, no hidden slides, no personal file properties, no web links
except scirenity.com and github.com, and the licence line on the last slide. `--forbid` takes a private list of words
(one per line) that must not appear anywhere, notes included. That list itself is never published.
"""
import re
import sys
import zipfile
from pathlib import Path

from pptx import Presentation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deck_common import LINE, contrast, lines, theme_colours  # noqa: E402

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
ALIAS = {"bg1": "lt1", "tx1": "dk1", "bg2": "lt2", "tx2": "dk2"}
SITES = ("scirenity.com", "github.com")


def solid(el, theme):
    """Colour of a direct <a:solidFill> child, or None."""
    f = el.find(A + "solidFill") if el is not None else None
    if f is None or not len(f):
        return None
    v = f[0].get("val")
    return theme.get(ALIAS.get(v, v), v)


def flat(shapes):
    """Every shape, also those inside groups."""
    for sh in shapes:
        if sh.shape_type == 6:
            yield from flat(sh.shapes)
        else:
            yield sh


def cells(sh, theme, under, say):
    """Size and contrast of the text in a table; its height is not checked. Returns how many pieces were looked at."""
    n = 0
    for row in sh.table.rows:
        for c in row.cells:
            fill = solid(c._tc.tcPr, theme) or under
            for r in (r for p in c.text_frame.paragraphs for r in p.runs if r.text.strip()):
                n += 1
                if not r.font.size:
                    say(f"'{sh.name}': text without a size in a table")
                elif r.font.size.pt < 14:
                    say(f"'{sh.name}' has text of {r.font.size.pt:g} point in a table; the least is 14")
                colour = solid(r._r.rPr, theme) or theme["dk1"]
                if fill and contrast(colour, fill) < 4.5:
                    say(f"'{sh.name}': contrast {contrast(colour, fill):.1f} in a table, needs 4.5")
    return n


def rect(sh):
    return tuple(v / 914400 for v in (sh.left, sh.top, sh.left + sh.width, sh.top + sh.height))


def inherited(sh, slide, what):
    """Size, colour or bold of a placeholder, from its layout twin."""
    twin = next((p for p in slide.slide_layout.placeholders if p.placeholder_format.idx == sh.placeholder_format.idx), None)
    if twin is None:
        return None
    for pr in twin._element.iter(A + "lvl1pPr", A + "rPr", A + "defRPr"):
        d = pr.find(A + "defRPr") if pr.tag == A + "lvl1pPr" else pr
        if d is None:
            continue
        if what == "size" and d.get("sz"):
            return int(d.get("sz")) / 100
        if what == "bold" and d.get("b"):
            return d.get("b") == "1"
        if what == "colour" and d.find(A + "solidFill") is not None:
            return d
    return None


def inset(sh, slide, side):
    """Inner margin in inches: the shape's own, else its layout twin's, else PowerPoint's standard one."""
    els = [sh._element]
    if sh.is_placeholder:
        els += [p._element for p in slide.slide_layout.placeholders if p.placeholder_format.idx == sh.placeholder_format.idx]
    for el in els:
        v = next(el.iter(A + "bodyPr")).get(side)
        if v is not None:
            return int(v) / 914400
    return .1 if side in ("lIns", "rIns") else .05


def check(path, forbid=()):
    prs, bad = Presentation(path), []
    theme = theme_colours(prs)
    W, H = prs.slide_width / 914400, prs.slide_height / 914400
    count = 0
    for n, s in enumerate(prs.slides, 1):
        say = lambda m: bad.append(f"slide {n}: {m}")  # noqa: E731
        if s._element.get("show") == "0":
            say("is hidden")
        notes = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""
        if len(notes.split()) < 15:
            say("has no real notes (fewer than 15 words)")
        bg = next((solid(b, theme) for o in (s, s.slide_layout) for b in o._element.iter(P + "bgPr")), theme["lt1"])
        fills = [(rect(sh), solid(sh._element.spPr, theme)) for sh in s.slide_layout.shapes if not sh.is_placeholder and hasattr(sh._element, "spPr")]
        texts = []
        for sh in flat(s.shapes):
            own = solid(sh._element.spPr, theme) if hasattr(sh._element, "spPr") else None
            pic = sh.shape_type == 13 or sh.has_chart
            if pic and len(sh._element.xpath(".//p:cNvPr")[0].get("descr", "").split()) < 4:
                say(f"'{sh.name}' has no description for people who cannot see it")
            num = sh.is_placeholder and sh.placeholder_format.type == 13
            if num:
                continue
            x0, y0, x1, y1 = rect(sh)
            if x0 < 0 or y0 < 0 or x1 > W + .01 or y1 > H + .01:
                say(f"'{sh.name}' runs off the slide")
            if own:
                fills.append(((x0, y0, x1, y1), own))
            if sh.has_text_frame and sh.text_frame.text.strip():
                tf = sh.text_frame
                ph = sh.is_placeholder
                size0 = inherited(sh, s, "size") if ph else None
                box = sh.width / 914400 - inset(sh, s, "lIns") - inset(sh, s, "rIns")
                need = inset(sh, s, "tIns") + inset(sh, s, "bIns")
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                under = next((c for (a, b, c1, d), c in reversed(fills) if c and a <= cx <= c1 and b <= cy <= d), bg)
                for p in tf.paragraphs:
                    rs = [r for r in p.runs if r.text]
                    if not rs:
                        continue
                    sizes = [r.font.size.pt if r.font.size else size0 for r in rs]
                    if None in sizes:
                        say(f"'{sh.name}': text without a size")
                        continue
                    bolds = [r.font.bold if r.font.bold is not None else bool(ph and inherited(sh, s, "bold")) for r in rs]
                    try:
                        k = lines([(r.text.replace("\v", "\n"), b) for r, b in zip(rs, bolds)], max(sizes), box)
                    except ValueError as e:
                        say(f"'{sh.name}': {e}")
                        continue
                    need += k * max(sizes) * LINE / 72
                    if min(sizes) < 14:
                        say(f"'{sh.name}' has text of {min(sizes):g} point; the least is 14")
                    if ph and sh.placeholder_format.type == 1 and k > (2 if s.slide_layout.name == "Opening" else 1):
                        say("the title needs more than one line")
                    for r in rs:
                        c = solid(r._r.rPr, theme) or (solid(inherited(sh, s, "colour"), theme) if ph else theme["dk1"])
                        count += 1
                        if c and under and contrast(c, under) < 4.5:
                            say(f"'{sh.name}': contrast {contrast(c, under):.1f}, needs 4.5")
                if need > sh.height / 914400 + .06:
                    say(f"'{sh.name}': the text is {need - sh.height / 914400:.2f} in taller than its box")
                texts.append((sh.name, x0, y0, x1, max(y1, y0 + need)))
            elif pic or sh.has_table:
                if sh.has_table:
                    count += cells(sh, theme, bg, say)
                texts.append((sh.name, x0, y0, x1, y1))
        for i, a in enumerate(texts):
            for b in texts[i + 1:]:
                if min(a[3], b[3]) - max(a[1], b[1]) > .03 and min(a[4], b[4]) - max(a[2], b[2]) > .06:
                    say(f"'{a[0]}' and '{b[0]}' overlap")
    if not len(prs.slides) or not count:
        bad.append("nothing was checked: no slides or no text")
    else:
        last = " ".join(sh.text_frame.text for sh in prs.slides[len(prs.slides) - 1].shapes if sh.has_text_frame)
        if "AGPL" not in last or "scirenity.com" not in last:
            bad.append("the last slide lacks the licence line and scirenity.com")
    cp = prs.core_properties
    for k in ("author", "last_modified_by", "comments", "keywords"):
        if getattr(cp, k):
            bad.append(f"file property '{k}' is filled in")
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.endswith((".xml", ".rels")):
                continue
            x = z.read(name).decode("utf-8", "replace")
            for u in re.findall(r'Target="(https?://[^"]+)"', x):
                if not re.match(r"https://([\w-]+\.)*(" + "|".join(re.escape(q) for q in SITES) + r")(/|$)", u):
                    bad.append(f"{name}: web link {u}")
            plain = re.sub(r"<[^>]+>", "", re.sub(r"</a:p>", " ", x)) + " " + " ".join(re.findall(r'(?:descr|name|title)="([^"]*)"', x))
            for w in forbid:
                if re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", plain, re.I):
                    bad.append(f"{name}: contains the forbidden word '{w}'")
    return bad, len(prs.slides), count


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    words = []
    if "--forbid" in a:
        i = a.index("--forbid")
        words = [w.strip() for w in Path(a[i + 1]).read_text(encoding="utf-8").splitlines() if w.strip() and not w.startswith("#")]
        if not words:
            raise SystemExit("FAIL: the list of forbidden words is empty")
        del a[i:i + 2]
    failed = False
    for f in a:
        bad, n, k = check(f, words)
        failed |= bool(bad)
        print(f"{'FAIL' if bad else 'PASS'} {f}: {n} slides, {k} pieces of text checked, {len(bad)} problem(s)")
        for b in dict.fromkeys(bad):
            print("  -", b)
    sys.exit(failed)
