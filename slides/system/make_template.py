"""Turn a designed .pptx into the empty course template (run once per design change).

    python make_template.py designed.pptx template.pptx
"""
import sys
from pptx import Presentation

src, out = sys.argv[1:3]
prs = Presentation(src)
ids = prs.slides._sldIdLst
for s in list(ids):
    prs.part.drop_rel(s.rId)
    ids.remove(s)
sections = prs.part._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}extLst")
if sections is not None:
    prs.part._element.remove(sections)
for layout in prs.slide_layouts:
    for shape in layout.placeholders:
        kind = str(shape.placeholder_format.type).split(" ")[0]
        shape.name = {"TITLE": "Title", "BODY": "Label", "SLIDE_NUMBER": "Slide number"}[kind]
        ph = shape._element.nvSpPr.nvPr[0]
        ph.set("idx", {"TITLE": "0", "BODY": "1", "SLIDE_NUMBER": "12"}[kind])   # PowerPoint's own numbers
        body = shape._element.txBody.bodyPr
        for side in ("lIns", "rIns", "tIns", "bIns"):
            body.set(side, "0")
        body.set("anchor", "ctr" if kind == "BODY" and layout.name != "Opening" else "t")
        for fit in list(body):
            body.remove(fit)
    for shape in layout.shapes:
        if not shape.is_placeholder:
            shape.name = "Colour block"
c = prs.core_properties
c.author = c.last_modified_by = c.title = c.subject = c.keywords = c.comments = ""
prs.save(out)
print(out, [l.name for l in prs.slide_layouts])
