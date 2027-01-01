"""Turn a student Markdown file into a Word file (students cannot open .md files). hackathon-builder skill;
first written for Hackathon 3, extended with front matter (title/subtitle) and images.

Handles the Markdown these course files use: headings, paragraphs, **bold**, *italic*, `code`, [links](url),
bullet and numbered lists, tables, ``` code blocks, --- rules, and > blocks. A > block that starts with
bold text is a NOTE box; any other > block is a PROMPT box ("copy all of it").

Images: ![caption](relative/path.png) is inserted at page width when the file exists, else the build fails
(a missing screenshot must never ship silently).

Usage:  python -I md_to_docx.py FILE.md [FILE.md ...] [--out DIR]   (default: FILE.docx next to each)
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))")


def box(par, fill: str, border: str) -> None:
    ppr = par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    ppr.append(shd)
    bdr = OxmlElement("w:pBdr")
    for side in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "6"); e.set(qn("w:space"), "4"); e.set(qn("w:color"), border)
        bdr.append(e)
    ppr.append(bdr)


def mono(r, size=9.5):
    r.font.name = "Consolas"; r.font.size = Pt(size)
    r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "Consolas")


def runs(par, text: str, as_mono: bool = False) -> None:
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            r = par.add_run(part[2:-2]); r.bold = True
        elif part.startswith("`") and part.endswith("`"):
            r = par.add_run(part[1:-1]); mono(r, 10)
        elif part.startswith("[") and "](" in part:
            t, u = part[1:-1].split("](", 1)
            r = par.add_run(t if t == u else f"{t} ({u})")
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = par.add_run(part[1:-1]); r.italic = True
        else:
            r = par.add_run(part)
        if as_mono:
            mono(r, 10)


def add_table(doc, rows):
    n = max(len(r) for r in rows)
    t = doc.add_table(rows=len(rows), cols=n)
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    # Column widths follow the content (a "#" column stays narrow, a sentence column gets room); before
    # 2026-12-04 every column was equal, which wasted half a wide table.
    sec = doc.sections[-1]
    usable = sec.page_width - sec.left_margin - sec.right_margin
    weight = []
    for j in range(n):
        longest = max((len(re.sub(r"[*`]", "", r[j].strip())) for r in rows if j < len(r)), default=1)
        weight.append(min(longest + 3, 45))   # +3: cell padding, so a short header never wraps
    widths = [int(usable * w / sum(weight)) for w in weight]
    for i, row in enumerate(rows):
        if i == 0:                                             # header row repeats on every page, shaded
            trpr = t.rows[0]._tr.get_or_add_trPr(); h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trpr.append(h)
        for j in range(n):
            c = t.cell(i, j); c.paragraphs[0].text = ""; c.width = widths[j]
            if i == 0:
                shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto")
                shd.set(qn("w:fill"), "E8EEF7"); c._tc.get_or_add_tcPr().append(shd)
            runs(c.paragraphs[0], row[j].strip() if j < len(row) else "")
            for r in c.paragraphs[0].runs:
                r.font.size = Pt(9.5)
                if i == 0:
                    r.bold = True
    doc.add_paragraph()


def split_row(line: str):
    # split on | that is not inside `code`
    cells, cur, code = [], "", False
    for ch in line.strip().strip("|"):
        if ch == "`":
            code = not code
        if ch == "|" and not code:
            cells.append(cur); cur = ""
        else:
            cur += ch
    cells.append(cur)
    return cells


BLOCK_START = re.compile(r"^(#|>|\||```|[-*] |\d+\. |!\[|-{3,})")


def join_continuation(lines, i, text):
    """Markdown soft line breaks: the next non-blank lines that start no new block belong to the same paragraph
    or list item. (Before 2026-12-04 list items did not do this, so every wrapped step in a walkthrough broke
    into a new, unindented paragraph mid-sentence.)"""
    while i < len(lines):
        nxt = lines[i].strip()
        if not nxt or BLOCK_START.match(nxt):
            break
        text += " " + nxt; i += 1
    return text, i


def convert(src: Path, out: Path) -> None:
    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, m, Cm(2.0))
    st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)

    lines = src.read_text(encoding="utf-8").splitlines()
    i, table = 0, []
    if lines and lines[0].strip() == "---":                      # YAML front matter: title and subtitle
        end = next((k for k in range(1, len(lines)) if lines[k].strip() == "---"), 0)
        meta = {}
        for ln in lines[1:end]:
            if ":" in ln:
                k, v = ln.split(":", 1); meta[k.strip()] = v.strip().strip('"')
        if meta.get("orientation") == "landscape":                # wide tables (e.g. an overview of 30 items)
            from docx.enum.section import WD_ORIENT
            sec.orientation = WD_ORIENT.LANDSCAPE
            sec.page_height, sec.page_width = Cm(21.0), Cm(29.7)
        if meta.get("title"):
            doc.add_heading(meta["title"], level=0)
        if meta.get("subtitle"):
            r = doc.add_paragraph().add_run(meta["subtitle"]); r.italic = True; r.font.size = Pt(13)
        i = end + 1
    while i < len(lines):
        raw = lines[i]; line = raw.strip(); i += 1
        if line.startswith("```"):
            code = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i]); i += 1
            i += 1
            p = doc.add_paragraph(); box(p, "F3F3F3", "BBBBBB")
            p.paragraph_format.left_indent = Cm(0.2)
            mono(p.add_run("\n".join(code)), 9.5)
            continue
        if line.startswith("|"):
            cells = split_row(line)
            if not all(set(c.strip()) <= set("-: ") for c in cells):
                table.append(cells)
            if i >= len(lines) or not lines[i].strip().startswith("|"):
                if table:
                    add_table(doc, table)
                table = []
            continue
        if not line or re.fullmatch(r"-{3,}|\*{3,}", line):
            continue
        mi = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", line)
        if mi:
            img = (src.parent / mi.group(2)).resolve()
            if not img.exists():
                raise SystemExit(f"{src.name}: image not found: {mi.group(2)}")
            doc.add_picture(str(img), width=Cm(16.5))
            if mi.group(1):
                cap = doc.add_paragraph().add_run(mi.group(1)); cap.italic = True; cap.font.size = Pt(9)
            continue
        mh = re.match(r"^(#{1,4}) (.*)", line)
        if mh:
            lvl = len(mh.group(1)) - 1
            doc.add_heading(re.sub(r"[*`]", "", mh.group(2)), level=lvl)
            continue
        if line.startswith(">"):
            parts = [line.lstrip(">").strip()]
            while i < len(lines) and lines[i].strip().startswith(">"):
                parts.append(lines[i].strip().lstrip(">").strip()); i += 1
            text = " ".join(p for p in parts if p)
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(8)
            if text.startswith("**"):
                box(p, "FFF8E1", "E0C870"); runs(p, text)
            else:
                box(p, "EEF3FB", "9DB4D6")
                lab = p.add_run("PROMPT (copy all of it)\n"); lab.bold = True; lab.font.size = Pt(8)
                lab.font.color.rgb = RGBColor(0x2F, 0x55, 0x96)
                runs(p, text)   # a prompt is plain English: normal font reads better than code font (2026-12-04)
            continue
        mb = re.match(r"^(\s*)[-*] (.*)", raw)
        if mb:
            text, i = join_continuation(lines, i, mb.group(2))
            p = doc.add_paragraph(style="List Bullet 2" if len(mb.group(1)) >= 2 else "List Bullet")
            runs(p, text); continue
        mn = re.match(r"^(\s*)(\d+)\. (.*)", raw)
        if mn:
            text, i = join_continuation(lines, i, mn.group(3))
            p = doc.add_paragraph(style="List Paragraph")
            p.paragraph_format.left_indent = Cm(0.9 + (0.6 if mn.group(1) else 0))
            p.paragraph_format.first_line_indent = Cm(-0.5)
            runs(p, f"{mn.group(2)}. {text}"); continue
        # a plain paragraph: join the following plain lines (Markdown soft line breaks). Indented (it belongs
        # to the list item above it, after a blank line): keep the list's indent instead of jumping to the margin.
        text, i = join_continuation(lines, i, line)
        p = doc.add_paragraph()
        if raw.startswith("  "):
            p.paragraph_format.left_indent = Cm(0.9)
        runs(p, text)
    modern_word(doc)
    doc.save(out)


def modern_word(doc) -> None:
    """Mark the file as a current Word document; without this Word opens it in 'Compatibility Mode'."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    settings = doc.settings.element
    compat = settings.find(qn("w:compat"))
    if compat is None:
        compat = OxmlElement("w:compat"); settings.append(compat)
    for cs in compat.findall(qn("w:compatSetting")):
        if cs.get(qn("w:name")) == "compatibilityMode":
            compat.remove(cs)
    cs = OxmlElement("w:compatSetting")
    cs.set(qn("w:name"), "compatibilityMode"); cs.set(qn("w:uri"), "http://schemas.microsoft.com/office/word"); cs.set(qn("w:val"), "15")
    compat.append(cs)


def main(argv: list[str]) -> int:
    out_dir = None
    if "--out" in argv:
        k = argv.index("--out"); out_dir = Path(argv[k + 1]); del argv[k:k + 2]
        out_dir.mkdir(parents=True, exist_ok=True)
    for a in argv:
        s = Path(a)
        out = (out_dir / s.with_suffix(".docx").name) if out_dir else s.with_suffix(".docx")
        convert(s, out)
        print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
