"""Make the Word copies of the texts that learners open (many cannot open .md files).

    python tools/word_copies.py          needs: pip install python-docx

It converts every text in 'learner_docs' of tools/check.json and writes into each copy which text it was made from,
so that tools/check.py can tell when a copy is out of date.
"""
import json
import sys
from pathlib import Path

from docx import Document

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import ROOT, fingerprint  # noqa: E402
from md_to_docx import convert  # noqa: E402


def main():
    for f in json.loads((ROOT / "tools/check.json").read_text(encoding="utf-8"))["learner_docs"]:
        src, out = ROOT / f, (ROOT / f).with_suffix(".docx")
        convert(src, out)
        d = Document(out)
        d.core_properties.author = d.core_properties.comments = ""
        d.core_properties.identifier = fingerprint(src.read_text(encoding="utf-8"))
        d.save(out)
        print("wrote", out.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    sys.exit(main())
