"""Build a course deck from a text file. No design decisions are needed: the kind of slide sets the colour.

    python build_deck.py slides/deck.yaml [out.pptx]

The text format is described in references/slides.md. The build stops, naming the slide, when a text does not fit, a
picture has no description or source, or a slide has no notes. Then run check_deck.py on the result.
"""
import copy
import json
import sys
from pathlib import Path

import yaml
from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE, XL_TICK_LABEL_POSITION
from pptx.enum.dml import MSO_THEME_COLOR as TC
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deck_common import height, lines, runs, width  # noqa: E402

HERE = Path(__file__).resolve().parent
# kind -> (template layout, label). The colour says what to do now; the label says it in words as well.
KINDS = {
    "predict": ("Predict", "PREDICT"), "check": ("Predict", "CHECK"),
    "idea": ("Idea", "IDEA"), "goals": ("Idea", "YOUR GOALS"), "question": ("Idea", "QUESTION"),
    "do": ("Do", "DO"), "demo": ("Do", "WATCH"), "further": ("Do", "TAKE IT FURTHER"),
    "reveal": ("Reveal", "REVEAL"), "reflect": ("Reflect", "REFLECT"),
}
COLOURS = {"red": TC.ACCENT_1, "blue": TC.ACCENT_2, "deepred": TC.ACCENT_3, "navy": TC.ACCENT_4,
           "paleblue": TC.ACCENT_5, "palered": TC.ACCENT_6, "ink": TC.TEXT_1, "white": TC.BACKGROUND_1}
LIGHT = {"paleblue", "palered", "white"}
X0, X1, TOP, BOTTOM, FOOT, GAP = .6, 12.7, 2.6, 6.65, 6.8, .28
MARKS = {"circle": "●", "diamond": "◆"}


class DeckError(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise DeckError(msg)


def text(slide, content, x, y, w, h, size=24, bold=False, colour="ink", align=None, middle=False, name=None):
    parts = [(t, b or bold) for t, b in runs(content)]
    need(height(parts, size, w) <= h + .02, f"text does not fit: '{str(content)[:60]}'")
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    box.name = name or "Text: " + "".join(t for t, _ in parts)[:40].replace("\n", " ")
    fill_frame(box.text_frame, parts, size, colour, align, middle)
    return box


def fill_frame(tf, parts, size, colour, align=None, middle=False):
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE if middle else MSO_ANCHOR.TOP
    p = tf.paragraphs[0]
    if align:
        p.alignment = align
    for t, b in parts:
        r = p.add_run()
        r.text = t
        r.font.size, r.font.bold = Pt(size), b
        r.font.color.theme_color = COLOURS[colour]


def box(slide, content, x, y, w, h, fill, size=22, name=None, align=PP_ALIGN.CENTER, pad=.1):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.shadow.inherit = False
    s.fill.solid()
    s.fill.fore_color.theme_color = COLOURS[fill]
    s.line.fill.background()
    s.name = name or f"{content} box"
    parts = [(t, b or align == PP_ALIGN.CENTER) for t, b in runs(content)]
    need(height(parts, size, w - 2 * pad) <= h, f"text does not fit its box: '{content}'")
    fill_frame(s.text_frame, parts, size, "ink" if fill in LIGHT else "white", align, True)
    s.text_frame.margin_left = s.text_frame.margin_right = Inches(pad)
    return s


# ---- blocks: each returns the height it used ------------------------------------------------------------------------
def b_text(s, v, x, y, w, _):
    v = v if isinstance(v, dict) else {"text": v}
    size = v.get("size", 24)
    h = height(runs(v["text"]), size, w)
    text(s, v["text"], x, y, w, h, size, colour=v.get("colour", "ink"))
    return h


def b_big(s, v, x, y, w, _):
    size, c, used = v.get("size", 44), v.get("colour", "red"), 0
    mark = MARKS[v["mark"]] + " " if v.get("mark") else ""
    need(width(mark + str(v["value"]), size, True) <= w, f"'{v['value']}' is too wide at size {size}")
    h = size * 1.2 / 72
    tb = text(s, mark + str(v["value"]), x, y, w, h, size, True, c)
    if mark:   # a smaller mark, as in a chart legend
        r = tb.text_frame.paragraphs[0].runs[0]
        r.text = str(v["value"])
        m = copy.deepcopy(r._r)
        r._r.addprevious(m)
        tb.text_frame.paragraphs[0].runs[0].text = mark
        tb.text_frame.paragraphs[0].runs[0].font.size = Pt(int(size * .6))
    used = h
    if v.get("text"):
        th = height(runs(v["text"]), v.get("text_size", 20), w)
        text(s, v["text"], x, y + h + .05, w, th, v.get("text_size", 20))
        used += .05 + th
    return used


def b_steps(s, v, x, y, w, _):
    need(2 <= len(v) <= 4, "steps: use 2 to 4")
    cw = (w - .5 * (len(v) - 1)) / len(v)
    tallest = 0
    for i, (lead, desc) in enumerate(v):
        cx = x + i * (cw + .5)
        text(s, str(i + 1), cx, y - .1, 1.2, 1.2, 72, True, "red")
        text(s, lead, cx, y + 1.1, cw, .55, 30, True)
        h = height(runs(desc), 22, cw)
        text(s, desc, cx, y + 1.7, cw, h, 22)
        tallest = max(tallest, 1.7 + h)
    return tallest


def b_lead(s, v, x, y, w, _):
    """A coloured heading with one or two lines under it."""
    text(s, v["heading"], x, y, w, .56, 32, True, v.get("colour", "red"))
    h = height(runs(v["text"]), 22, w)
    text(s, v["text"], x, y + .65, w, h, 22)
    return .65 + h


def b_pairs(s, v, x, y, w, _):
    lw = max(width(a, 34, True) for a, _ in v) / .97 + .6
    need(lw < w * .55, "pairs: the bold words are too long")
    used = 0
    for lead, desc in v:
        h = max(.6, height(runs(desc), 26, w - lw))
        text(s, lead, x, y + used, lw - .2, .6, 34, True, "red")
        text(s, desc, x + lw, y + used + .08, w - lw, h, 26)
        used += h + .5
    return used - .5


def b_table(s, v, x, y, w, _):
    rows, cols = len(v), len(v[0])
    need(all(len(r) == cols for r in v), "table: every row needs the same number of cells")
    share = [max(width(str(r[c]).replace("**", ""), 20, True) for r in v) + .3 for c in range(cols)]
    widths = [w * k / sum(share) for k in share]
    hs = [max(height(runs(c), 20, cw - .24) for c, cw in zip(r, widths)) + .18 for r in v]
    t = s.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(sum(hs)))
    t.name = "Table: " + str(v[0][0])
    for c, cw in enumerate(widths):
        t.table.columns[c].width = Inches(cw)
    for r, row in enumerate(v):
        t.table.rows[r].height = Inches(hs[r])
        for c, cell in enumerate(row):
            k = t.table.cell(r, c)
            fill_frame(k.text_frame, [(a, b or r == 0) for a, b in runs(cell)], 20, "white" if r == 0 else "ink")
            k.margin_left = k.margin_right = Inches(.12)
            k.margin_top = k.margin_bottom = Inches(.08)
            k.vertical_anchor = MSO_ANCHOR.MIDDLE
            k.fill.solid()
            k.fill.fore_color.theme_color = TC.ACCENT_4 if r == 0 else (TC.BACKGROUND_2 if r % 2 == 0 else TC.BACKGROUND_1)
    return sum(hs)


def b_code(s, v, x, y, w, _):
    """Something to paste into the AI, or a line of code. Shown on pale blue, never as a picture."""
    h = height(runs(v), 20, w - .5) + .4
    box(s, v, x, y, w, h, "paleblue", 20, "To paste", PP_ALIGN.LEFT, .25)
    return h


def b_picture(s, v, x, y, w, room):
    for k in ("file", "alt", "source", "licence"):
        need(v.get(k), f"picture {v.get('file', '')}: '{k}' is missing")
    f = s.deck_dir / v["file"]
    need(f.is_file(), f"picture not found: {f}")
    pic = s.shapes.add_picture(str(f), Inches(x), Inches(y), width=Inches(w))
    cap = height(runs(v["caption"]), 18, w) + .12 if v.get("caption") else 0
    if pic.height / 914400 + cap > room:
        k = (room - cap) / (pic.height / 914400)
        pic.width, pic.height = int(pic.width * k), int(pic.height * k)
    pic.name = "Picture: " + Path(v["file"]).name
    pic._element.nvPicPr.cNvPr.set("descr", v["alt"])
    h = pic.height / 914400
    if cap:
        text(s, v["caption"], x, y + h + .12, w, cap - .12, 18)
    return h + cap


def b_diagram(s, v, x, y, w, _):
    """Boxes on a grid of 0-100 (across) by inches (down), and arrows between them."""
    bw, bh, at = v.get("box_width", 1.75), v.get("box_height", .7), {}
    for b in v["boxes"]:
        bx, by = x + (w - bw) * b["x"] / 100, y + b["y"]
        at[b.get("id", b["text"])] = (box(s, b["text"], bx, by, bw, bh, b.get("colour", "navy"), 22), bx, by)
    for a in v.get("arrows", []):
        (_, ax, ay), (_, bx, by) = at[a["from"]], at[a["to"]]
        if abs(ay - by) < .1:
            p = (ax + bw + .05, ay + bh / 2, bx - .05, by + bh / 2) if bx > ax else (ax - .05, ay + bh / 2, bx + bw + .05, by + bh / 2)
        elif by < ay:
            p = (ax + bw / 2, ay - .04, bx - .05, by + bh / 2)
        else:
            p = (ax + bw + .05, ay + bh / 2, bx + bw / 2, by - .04)
        c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, *[Inches(q) for q in p])
        c.name = f"{a['from']} to {a['to']}"
        c.line.width = Pt(4)
        c.line.color.theme_color = COLOURS[a.get("colour", "navy")]
        ln = c.line._get_or_add_ln()
        etree.SubElement(ln, qn("a:tailEnd")).set("type", "triangle")
    return max(b["y"] for b in v["boxes"]) + bh


def style_axes(ch, percent, name, titles):
    for ax in (ch.value_axis, ch.category_axis):
        ax.tick_labels.font.size = Pt(16)
        ax.tick_labels.font.color.theme_color = TC.TEXT_1
        ax.format.line.fill.background()
    for ax, key in ((ch.value_axis, "y_title"), (ch.category_axis, "x_title")):
        if titles.get(key):
            ax.has_title = True
            ax.axis_title.text_frame.text = titles[key]
            f = ax.axis_title.text_frame.paragraphs[0].runs[0].font
            f.size, f.bold = Pt(16), False
            f.color.theme_color = TC.TEXT_1
    ch.value_axis.major_gridlines.format.line.color.rgb = RGBColor.from_string("CBD2DE")
    if percent:
        ch.value_axis.tick_labels.number_format, ch.value_axis.tick_labels.number_format_is_linked = '0"%"', False


def b_chart(s, v, x, y, w, room):
    """type: bar or line (categories + series), or estimates (points with intervals, one mark per series)."""
    need(v.get("alt"), "chart: 'alt' (what it shows, in words) is missing")
    h, order = min(v.get("height", room), room), ["red", "blue", "navy", "deepred"]
    args = [Inches(q) for q in (x, y, w, h)]
    need(len(v["series"]) <= 4, "chart: at most 4 series")
    if v["type"] == "estimates":
        d, n = XyChartData(), 0
        for q in v["series"]:
            sr = d.add_series(q["name"])
            for i, est, *_ in q["points"]:
                sr.add_data_point(i, est)
                n = max(n, i)
        gf = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, *args, d)
        ch = gf.chart
        ch.category_axis.minimum_scale, ch.category_axis.maximum_scale = 0, n + 1
        ch.category_axis.has_major_gridlines = False
        ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.NONE
        marks = [XL_MARKER_STYLE.CIRCLE, XL_MARKER_STYLE.DIAMOND, XL_MARKER_STYLE.SQUARE, XL_MARKER_STYLE.TRIANGLE]
        for sr, q, c, m in zip(ch.plots[0].series, v["series"], order, marks):
            sr.format.line.fill.background()
            sr.marker.style, sr.marker.size = m, 9
            sr.marker.format.fill.solid()
            sr.marker.format.fill.fore_color.theme_color = COLOURS[c]
            sr.marker.format.line.fill.background()
            if len(q["points"][0]) == 4:
                error_bars(sr._element, q["points"], COLOURS[c])
    else:
        d = CategoryChartData()
        d.categories = v["categories"]
        for q in v["series"]:
            d.add_series(q["name"], q["values"])
        gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED if v["type"] == "bar" else XL_CHART_TYPE.LINE_MARKERS, *args, d)
        ch = gf.chart
        for sr, c in zip(ch.plots[0].series, order):
            fmt = sr.format.fill if v["type"] == "bar" else sr.format.line.fill
            fmt.solid()
            fmt.fore_color.theme_color = COLOURS[c]
            if v["type"] == "line":
                sr.smooth = False
                sr.format.line.width, sr.marker.size = Pt(3), 9
                sr.marker.format.fill.solid()
                sr.marker.format.fill.fore_color.theme_color = COLOURS[c]
        if v["type"] == "bar":
            pl = ch.plots[0]
            pl.gap_width, pl.has_data_labels = 60, True
            pl.data_labels.font.size, pl.data_labels.position = Pt(16), XL_LABEL_POSITION.OUTSIDE_END
            if v.get("percent"):
                pl.data_labels.number_format, pl.data_labels.number_format_is_linked = '0"%"', False
    style_axes(ch, v.get("percent"), v["alt"], v)
    ch.has_title = False
    ch.has_legend = bool(v.get("legend", len(v["series"]) > 1 and v["type"] != "estimates"))
    if ch.has_legend:
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(16)
    for k, a in (("min", "minimum_scale"), ("max", "maximum_scale"), ("unit", "major_unit")):
        if k in v:
            setattr(ch.value_axis, a, v[k])
    gf.name = "Chart: " + v["series"][0]["name"]
    gf._element.nvGraphicFramePr.cNvPr.set("descr", v["alt"])
    return h


def error_bars(ser, points, colour):
    c, a = "http://schemas.openxmlformats.org/drawingml/2006/chart", "http://schemas.openxmlformats.org/drawingml/2006/main"

    def lit(up):
        pts = "".join(f"<c:pt idx='{k}'><c:v>{(hi - e) if up else (e - lo):.4f}</c:v></c:pt>" for k, (_, e, lo, hi) in enumerate(points))
        return f"<c:numLit><c:formatCode>General</c:formatCode><c:ptCount val='{len(points)}'/>{pts}</c:numLit>"
    scheme = {TC.ACCENT_1: "accent1", TC.ACCENT_2: "accent2", TC.ACCENT_3: "accent3", TC.ACCENT_4: "accent4"}[colour]
    ser.find(qn("c:xVal")).addprevious(etree.fromstring(
        f"<c:errBars xmlns:c='{c}' xmlns:a='{a}'><c:errDir val='y'/><c:errBarType val='both'/><c:errValType val='cust'/>"
        f"<c:noEndCap val='1'/><c:plus>{lit(True)}</c:plus><c:minus>{lit(False)}</c:minus><c:spPr><a:ln w='22225'><a:solidFill>"
        f"<a:schemeClr val='{scheme}'><a:alpha val='55000'/></a:schemeClr></a:solidFill></a:ln></c:spPr></c:errBars>"))


BLOCKS = {"text": b_text, "lead": b_lead, "big": b_big, "steps": b_steps, "pairs": b_pairs, "table": b_table, "paste": b_code,
          "picture": b_picture, "diagram": b_diagram, "chart": b_chart}


def place(slide, blocks, x, w, bottom):
    y = TOP
    for i, b in enumerate(blocks or []):
        b = dict(b) if isinstance(b, dict) else b
        if isinstance(b, dict) and "at" in b:      # inches below the top, to line a text up with a picture
            at = TOP + b.pop("at")
            need(at >= y - GAP, "'at' would overlap the block above")
            y = at
        need(isinstance(b, dict) and len(b) == 1, f"block {i + 1}: write one block name, such as 'text:'")
        (kind, v), = b.items()
        need(kind in BLOCKS, f"unknown block '{kind}'; use one of {', '.join(BLOCKS)}")
        y += BLOCKS[kind](slide, v, x, y, w, bottom - y)
        need(y <= bottom + .02, f"the '{kind}' block runs {y - bottom:.2f} in past the bottom; cut words or split the slide")
        y += GAP


def layout(prs, name):
    return next(l for l in prs.slide_layouts if l.name == name)


def add_slide(prs, d, n, folder):
    kind = d.get("kind")
    need(d.get("title"), "'title' is missing")
    opening = kind == "opening"
    need(opening or kind in KINDS, f"kind '{kind}' is not one of opening, {', '.join(KINDS)}")
    need(len(str(d.get("notes", "")).split()) >= 15, "notes are missing or shorter than 15 words")
    lay = layout(prs, "Opening" if opening else KINDS[kind][0])
    s = prs.slides.add_slide(lay)
    s.deck_dir = folder
    title = s.shapes.title
    title.text_frame.text = d["title"]
    title.name = "Title"
    size, w, most = (66, 11.8, 2) if opening else (38, 12.1, 1)
    need(lines([(d["title"], True)], size, w) <= most, f"the title needs more than {most} line(s): shorten it")
    label = next(p for p in s.placeholders if p.placeholder_format.type == 2)
    label.name = "Label"
    if opening:
        label.text_frame.text = d["subtitle"]
        if d.get("picture"):
            v = d["picture"]
            for k in ("file", "alt", "source", "licence"):
                need(v.get(k), f"picture: '{k}' is missing")
            pic = s.shapes.add_picture(str(folder / v["file"]), Inches(X0), Inches(5.15), height=Inches(1.9))
            if pic.width > Inches(X1 - X0):
                pic.height = int(pic.height * Inches(X1 - X0) / pic.width)
                pic.width = Inches(X1 - X0)
            pic.name = "Picture: " + Path(v["file"]).name
            pic._element.nvPicPr.cNvPr.set("descr", v["alt"])
    else:
        tag = KINDS[kind][1] + (f"  {d['time']}" if d.get("time") else "")
        need(width(tag, 20, True) <= 3.2, f"label '{tag}' is too long: shorten 'time'")
        label.text_frame.text = tag
        number(s, lay)
        bottom = BOTTOM
        if d.get("finish"):
            need(lines(runs(d["finish"]), 24, X1 - X0 - .6) <= 1, "the finish line needs more than 1 line: shorten it")
            bottom = 5.65
            box(s, d["finish"], X0, 5.85, X1 - X0, .85, "red", 24, "Finish line", PP_ALIGN.LEFT, .3)
        if d.get("left") or d.get("right"):
            cut = X0 + (X1 - X0) * d.get("split", 50) / 100
            place(s, d.get("left"), X0, cut - X0 - .25, bottom)
            place(s, d.get("right"), cut + .25, X1 - cut - .25, bottom)
        place(s, d.get("body"), X0, X1 - X0, bottom)
        if d.get("foot"):
            text(s, d["foot"], X0, FOOT, 11.3, .3, 14, name="Source line")
    s.notes_slide.notes_text_frame.text = str(d["notes"]).strip()


def number(slide, lay):
    src = next(p for p in lay.placeholders if p.placeholder_format.type == 13)
    el = copy.deepcopy(src._element)
    slide.shapes._spTree.append(el)
    el.find(".//" + qn("p:cNvPr")).set("id", str(max(int(e.get("id")) for e in slide.shapes._spTree.iter(qn("p:cNvPr"))) + 1))


def build(src, out=None):
    src = Path(src).resolve()
    try:
        d = yaml.safe_load(src.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        at = getattr(e, "problem_mark", None)
        sys.exit(f"{src.name}{f', line {at.line + 1}' if at else ''}: this line cannot be read. Put text with : ? # , or brackets in quotation marks.")
    prs = Presentation(str(HERE / "template.pptx"))
    slides = d["slides"]
    for n, sl in enumerate(slides, 1):
        for key in ("left", "right", "body"):    # a block can read its values from a data file next to the deck
            for b in sl.get(key) or []:
                for v in b.values() if isinstance(b, dict) else ():
                    if isinstance(v, dict) and "series_file" in v:
                        v["series"] = json.loads((src.parent / v["series_file"]).read_text(encoding="utf-8"))
        try:
            add_slide(prs, sl, n, src.parent)
        except (DeckError, ValueError, KeyError) as e:
            why = f"'{e.args[0]}' is missing" if isinstance(e, KeyError) else e
            raise SystemExit(f"FAIL slide {n} ({sl.get('title', 'no title')}): {why}")
    c = prs.core_properties
    c.title, c.author, c.last_modified_by = d["title"], "", ""
    out = Path(out) if out else src.with_name(d.get("file", src.stem) + ".pptx")
    prs.save(str(out))
    print(f"built {out} ({len(slides)} slides)")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    build(*sys.argv[1:3])
