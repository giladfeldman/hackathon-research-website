"""Check this hackathon. One command, no AI, no account, nothing is sent anywhere.

    python tools/check.py               all quick checks
    python tools/check.py --tests       and the tests listed in tools/check.json
    python tools/check.py --online      and whether every web address answers
    python tools/check.py --release     everything; here NOT RUN counts as a failure
    python tools/check.py --self-test   plants one fault per check in a copy and sees that the check finds it
    python tools/check.py --only NAME   one check

The ids in brackets (L2, K5) are the items of the course standard. Your user name and folder are hidden in the output, so you
can paste it into an issue. Exit code 0 = passed, 1 = something to fix.
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOWIN = 0x08000000 if os.name == "nt" else 0
TEXT = {".md", ".txt", ".py", ".r", ".rmd", ".json", ".jsonc", ".yaml", ".yml", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".mts", ".css", ".html", ".csv",
        ".tsv", ".sh", ".command", ".cmd", ".ps1", ".cff", ".toml", ".svg", ""}
OFFICE = {".docx", ".pptx", ".xlsx", ".zip"}
ASSETS = {".csv", ".tsv", ".xlsx", ".rds", ".rdata", ".sav", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".pdf", ".ttf",
          ".otf", ".woff", ".woff2", ".mp4", ".mp3"}
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".next", "my-work", "tmp", ".pytest_cache"}
SKILLS = ("review", "qa", "cleanup", "deploy", "demo")
FILES = ["README.md", "LEARN.md", "TEACH.md", "PRIVACY.md", "TEST-RESULTS.md", "TODO.md", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md",
         "SECURITY.md", "THIRD-PARTY.md", "CHANGELOG.md", "CITATION.cff", "LICENSE", ".gitignore", "free-ai.json",
         ".github/PULL_REQUEST_TEMPLATE.md", ".github/ISSUE_TEMPLATE/problem.yml", ".github/ISSUE_TEMPLATE/idea.yml",
         "START-WINDOWS.cmd", "START-MAC.command", "start/start.py", "start/start.json", "share/share.py", "free-ai/free_ai.py",
         "tools/check.py", "tools/check.json", "tools/words.json", "tasks/before.md", "tasks/after.md",
         "answers/tasks-key.md", "slides/deck.yaml", "kit", "answers"]
LABELS = ("STUB", "STAND-IN", "LOCAL-OS", "REAL-OS", "REAL-AI", "SIMULATED-LEARNER", "CLASS")
VAGUE = r"^(understand|know|learn|be aware|be familiar|appreciate|realise|realize|see)\b"
PRIVATE = [
    ("an e-mail address", re.compile(r"[\w.+-]+@(?!example\.(com|org)\b)(?:[\w-]+\.)+[a-z]{2,}\b", re.I)),
    ("a home folder path", re.compile(r"(?:(?i:[A-Z]:[\\/]+Users[\\/]+)|(?<![\w.~-])/(?:Users|home)/)(?!(?i:you|your-?name|name|user|student|runner|vscode|codespace|Public)\b)[\w.-]+")),
    ("a key", re.compile(r"(?<![A-Za-z0-9])(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|gsk_\w{30,}|nvapi-[\w-]{30,})")),
    ("a private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("a link to a shared private document", re.compile(r"https?://(?:docs|drive|forms)\.(?:google|office)\.com/\S+|https?://forms\.gle/\S+|https?://1drv\.ms/\S+", re.I)),
]
FAMILY = r"(?:claude|gpt|gemini|gemma|llama|qwen|deepseek|mistral|mixtral|nemotron|mimo|glm|kimi|grok)"
SERVICE = r"(?:opencode|openrouter|groq|nvidia|google|requesty|zai|cloudflare-workers-ai|sambanova|cohere|cerebras|mistral|anthropic|openai)"
MODEL = re.compile(rf"(?<![\w/.@-]){SERVICE}/[\w.@/-]*\w(?::free)?"                              # service/model
                   rf"|(?<![\w/.@-])@?[\w./-]*[\d/][\w./-]*(?::free|-free)\b"                   # nova-9-free
                   rf"|(?<![\w/.@-])(?:{FAMILY}[\w.]*|\w+-\w+)(?:-[\w.]+)*-free\b"              # mimo-flash-free, x-y-free
                   rf"|(?<![\w/.@-]){FAMILY}[\w.-]*\d[\w.-]*\b|\bbig-pickle\b", re.I)          # gpt-6, llama-4-scout


class Stop(Exception):
    """A check that could not run."""


class Repo:
    def __init__(self, root, release=False):
        self.root, self.release = Path(root), release
        self.cfg = json.loads(self.read("tools/check.json") or "{}")
        self.files = sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*")
                            if p.is_file() and not SKIP_DIRS & set(p.relative_to(self.root).parts))

    def read(self, f):
        p = self.root / f
        return p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n") if p.is_file() else ""

    def text_files(self):
        return [f for f in self.files if Path(f).suffix.lower() in TEXT and not f.startswith("LICENSE")]

    def allowed(self, check, f, text):
        """An exception needs a reason of at least four words."""
        for a in self.cfg.get("allow", []):
            if a["check"] == check and fnmatch.fnmatch(f, a["file"]) and a["text"].lower() in text.lower() and len(a["reason"].split()) >= 4:
                return True
        return False

    def zips(self):
        return [f for f in self.files if f.startswith("dist/") and f.endswith(".zip")]


CHECKS, FAULTS = {}, {}


def check(name, ids, fault):
    def add(fn):
        CHECKS[name] = (fn, ids)
        FAULTS[name] = fault
        return fn
    return add


def place(root, f):
    if "{name}" in f:
        f = f.replace("{name}", json.loads((root / "tools/check.json").read_text(encoding="utf-8"))["name"])
    return root / f


def edit(f, old, new, count=1):
    def go(root):
        p = place(root, f)
        s = p.read_text(encoding="utf-8").replace("\r\n", "\n")
        assert old in s, f"the fault cannot be planted: '{old}' is not in {f}"
        p.write_text(s.replace(old, new, count), encoding="utf-8", newline="\n")
    return go


def append(f, text):
    def go(root):
        p = place(root, f)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8", newline="\n") as h:
            h.write(text)
    return go


def remove(f):
    return lambda root: (root / f).unlink()


def fingerprint(text):
    """What a Word copy says about the text it was made from."""
    return "source-" + hashlib.sha256(text.replace("\r\n", "\n").encode()).hexdigest()[:20]


def section(text, heading):
    m = re.search(rf"^##+ [^\n]*{heading}[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S | re.I)
    return m.group(1).strip() if m else ""


@check("layout", "G1", [remove("SECURITY.md"), append("TEACH.md", "\n{{TITLE}}\n")])
def layout(r):
    for f in FILES:
        if not (r.root / f).exists():
            yield f"{f} is missing"
    for f in r.text_files():
        if f != "tools/check.py" and re.search(r"\{\{[A-Z_]+\}\}", r.read(f)):
            yield f"{f} still has a blank to fill in: {re.search(r'{{[A-Z_]+}}', r.read(f)).group(0)}"


@check("readme", "L1 L2 L3 G3 K12", [edit("README.md", "**The lesson:**", "**Lesson**"), edit("README.md", "- **O1** ", "- **O1** understand "),
                                     edit("README.md", "scirenity.com", "example.org", 99),
                                     edit("tools/check.json", '"video": ""', '"video": "https://github.com/x/demo.mp4"')])
def readme(r):
    t = r.read("README.md")
    if r.cfg.get("video") and r.cfg["video"] not in t:
        yield "README.md does not show the video named in tools/check.json"
    m = re.search(r"\*\*The lesson:\*\*\s*(\S.+)", t)
    if not m or len(m.group(1).split()) < 6:
        yield "README.md needs one line that starts with **The lesson:** and says it in one sentence"
    obj = re.findall(r"^- \*\*(O\d)\*\* (.+)$", t, re.M)
    if not 3 <= len(obj) <= 5:
        yield f"README.md needs 3 to 5 objectives written as '- **O1** finds ...'; found {len(obj)}"
    for o, what in obj:
        if re.match(VAGUE, what.strip(), re.I):
            yield f"objective {o} cannot be observed: '{what[:50]}'. Say what the learner does"
    for need, why in (("scirenity.com", "a link to scirenity.com"), ("AGPL", "the licence"), ("must share its source", "the sentence that a published site or tool built from the kit must share its source"),
                      ("never enter a card", "the warning 'never enter a card'")):
        if need.lower() not in t.lower():
            yield f"README.md lacks {why}"
    for h in ("What you need to know first", "Start here", "Known problems", "License and citation"):
        if not section(t, h):
            yield f"README.md lacks the section '{h}'"


def parts(r):
    return re.findall(r"^## (Part \d+[^\n]*)\n(.*?)(?=^## |\Z)", r.read("LEARN.md"), re.M | re.S)


@check("learn", "L5 L7 L8 L9 R3 K2", [edit("LEARN.md", "**Finish line:**", "Finish:", -1), edit("LEARN.md", "**Without the AI:**", "By hand:", -1),
                                      edit("LEARN.md", "*Serves: O1", "*Serves: O9"), edit("LEARN.md", "**You should see:**", "Then:", -1),
                                      edit("LEARN.md", "**Check yourself:**", "Think:", -1), edit("LEARN.md", "## Your own idea", "## Bye"),
                                      edit("LEARN.md", "## The free AI:", "## About:")])
def learn(r):
    t, ps = r.read("LEARN.md"), parts(r)
    objectives = set(re.findall(r"^- \*\*(O\d)\*\*", r.read("README.md"), re.M))
    if not ps:
        yield "LEARN.md has no parts: use headings such as '## Part 1: ...'"
    if not section(t, "The free AI: get it, open it, change it"):
        yield "LEARN.md lacks the section 'The free AI: get it, open it, change it' (standard K5)"
    served = set()
    for name, body in ps:
        got = set(re.findall(r"O\d", (re.search(r"^\*Serves: ([^*]+)\*", body, re.M) or [0, ""])[1]))
        served |= got
        if not got or not got <= objectives:
            yield f"{name}: '*Serves: O1*' is missing or names an objective that the README does not have"
        for need in ("**Finish line:**", "**Check yourself:**"):
            if need not in body:
                yield f"{name}: '{need}' is missing"
        for title, step in re.findall(r"^### ([^\n]+)\n(.*?)(?=^### |\Z)", body, re.M | re.S):
            if "**Ask the AI:**" in step and "**Without the AI:**" not in step:
                yield f"{title}: no way to do it '**Without the AI:**'"
            if "**You should see:**" not in step:
                yield f"{title}: '**You should see:**' is missing"
    for o in sorted(objectives - served):
        yield f"objective {o} is not served by any part"
    for h in ("Before you start", "Where was the AI wrong", "Your own idea", "If something goes wrong"):
        if not section(t, h):
            yield f"LEARN.md lacks the section '{h}'"


NAMED = re.compile(r"`((?:kit|slides|answers|tasks|share|tools|build|start|tests|free-ai|docs)/[\w./*-]*[\w*]\.\w+|[A-Z][A-Z-]+\.(?:md|cmd|command)|(?:LEARN|TEACH)\.docx)`")


@check("named-files", "L5 G4", [append("LEARN.md", "\nOpen `kit/not-there.txt`.\n"), append("THIRD-PARTY.md", "\n| `slides/gone.pdf` | x | y | z |\n"),
                                append("LEARN.md", "\nOpen `tools/check.py`.\n"), append("LEARN.md", "\nOpen `docs/*.pdf`.\n"), append("LEARN.md", "\nOpen `GONE.md`.\n")])
def named_files(r):
    """A text must not send people to a file that is not there; and what the learner's guide names must be in the zip."""
    leave = r.cfg.get("zip", {}).get("leave_out", [])
    for f in ("README.md", "LEARN.md", "TEACH.md", "THIRD-PARTY.md", "TODO.md", *r.cfg.get("learner_docs", [])):
        for name in dict.fromkeys(NAMED.findall(r.read(f))):
            if r.allowed("named-files", f, name):
                continue
            if not any(fnmatch.fnmatch(x if "/" in name else x.split("/")[-1], name) for x in r.files):
                yield f"{f} names `{name}`, which does not exist"
            elif f in r.cfg.get("learner_docs", []) and (name.startswith(("tools/", "build/", "tests/")) or any(fnmatch.fnmatch(name, x) for x in leave)):
                yield f"{f} names `{name}`, which is not in the zip that learners have"


@check("teach", "R4", [edit("TEACH.md", "## Minute plan", "## Plan"), edit("TEACH.md", "## Five questions after class", "## End")])
def teach(r):
    t = r.read("TEACH.md")
    for h in ("Prepare", "Minute plan", "When the AI or the network fails", "Answers", "Assessment", "Make it shorter or change it", "Five questions after class"):
        if not section(t, h):
            yield f"TEACH.md lacks the section '{h}'"
    if len(re.findall(r"^\d\. ", section(t, "Five questions after class"), re.M)) != 5:
        yield "TEACH.md needs five numbered questions after class"


@check("tasks", "L10", [lambda root: shutil.copy(root / "tasks/before.md", root / "tasks/after.md"), edit("answers/tasks-key.md", "## After", "## Later"),
                       lambda root: (root / "answers/tasks-key.md").write_text("# Key\n\n## Before\n1 point\n\n## After\n1 point\n")])
def tasks(r):
    a, b, k = r.read("tasks/before.md"), r.read("tasks/after.md"), r.read("answers/tasks-key.md")
    if len(a.split()) < 30 or len(b.split()) < 30:
        yield "tasks/before.md and tasks/after.md each need a real task (at least 30 words)"
    if a.split("\n", 1)[-1].strip() == b.split("\n", 1)[-1].strip():
        yield "the task after is the same as the task before; it needs new material"
    for h in ("Before", "After"):
        if not re.search(r"\d", section(k, h)):
            yield f"answers/tasks-key.md needs a section '{h}' with the key and the points"
    if section(k, "Before") and section(k, "Before") == section(k, "After"):
        yield "answers/tasks-key.md gives the same key for both tasks"


@check("words", "K1 K4 K8 R1 H6", [append("LEARN.md", "\nOpen a terminal and wait.\n"), append("kit/AGENTS.md", "\nTell the learner to wait and stop.\n"),
                                   append("LEARN.md", "\nAs we saw, it works.\n"), append("TEACH.md", "\nThis is fraud.\n"), append("LEARN.md", "\nType 'done' now.\n")])
def words(r):
    w = json.loads(r.read("tools/words.json"))
    learner = [f for f in r.files if f.endswith(".md") and (f in ("LEARN.md", "README.md") or f.startswith(("kit/", "tasks/"))) and Path(f).name != "AGENTS.md"]
    ai = [f for f in r.files if Path(f).name in ("AGENTS.md", "CLAUDE.md") or (f.startswith("kit/") and "/skills/" in f)]
    every = [f for f in r.files if Path(f).suffix.lower() in (".md", ".yaml") and not f.startswith(".claude/")]
    n = 0
    for kind, rule in w.items():
        if kind == "about":
            continue
        for f in {"learner": learner, "ai": ai, "all": every}[rule["in"]]:
            n += 1
            for no, line in enumerate(r.read(f).split("\n"), 1):
                for pat in rule["patterns"]:
                    m = re.search(pat, line, re.I)
                    if m and not r.allowed("words", f, line):
                        yield f"{f}:{no}: '{m.group(0)}'. {rule['why']}"
    if not n:
        yield "no documents were searched"


@check("documents", "R6", [remove("LEARN.docx"), append("LEARN.md", "\nOne more sentence.\n")])
def documents(r):
    docs = r.cfg.get("learner_docs", [])
    if not docs:
        yield "tools/check.json lists no learner_docs"
    for f in docs:
        copy = (r.root / f).with_suffix(".docx")
        if not copy.is_file():
            yield f"{f} has no Word copy, and many learners cannot open .md files: run python tools/word_copies.py"
        else:
            with zipfile.ZipFile(copy) as z:
                if fingerprint(r.read(f)) not in z.read("docProps/core.xml").decode("utf-8", "replace"):
                    yield f"{copy.name} was not made from {f} as it is now: run python tools/word_copies.py"


@check("start", "K1", [edit("start/start.json", "LEARN.docx", "LEARNING.docx"), edit("START-MAC.command", "start/start.py", "start/begin.py", 99)])
def start(r):
    s = json.loads(r.read("start/start.json"))
    if not s.get("open") and not s.get("run"):
        yield "start/start.json opens nothing"
    for f in s.get("open", []) + [a for k in ("check", "run") for a in s.get(k, []) if "/" in a]:
        if not (r.root / f).is_file():
            yield f"start/start.json names {f}, which does not exist"
    for f in ("START-WINDOWS.cmd", "START-MAC.command"):
        if "start.py" not in r.read(f):
            yield f"{f} does not start start/start.py"


@check("free-ai", "K5", [append("kit/AGENTS.md", "\nUse opencode/some-paid-model now.\n"), append("LEARN.md", "\nChoose nova-9-free.\n"), append("LEARN.md", "\nChoose gpt-6-mini.\n"), append("LEARN.md", "\nChoose big-pickle.\n"), edit("free-ai.json", '"opencode_free": [', '"opencode_free": ["claude-9-free", ')])
def free_ai(r):
    doc = json.loads(r.read("free-ai.json"))
    names = set(doc["opencode_free"])
    if not names:
        yield "free-ai.json lists no models"
    if re.search(r"claude|anthropic", json.dumps([doc["opencode_free"], doc["providers"]]), re.I):
        yield "free-ai.json names a model that is never free"
    for p in doc["providers"]:
        names |= set(p.get("free_models", []))
    low = {n.lower() for n in names}
    for f in r.text_files():
        if f in ("free-ai.json", "tools/check.py", "CHANGELOG.md", "TEST-RESULTS.md", "CONTRIBUTING.md") or f.startswith(("share/", "free-ai/", "tests/")):
            continue
        for no, line in enumerate(r.read(f).split("\n"), 1):
            for m in MODEL.findall(line):
                bare = m.lower().split("/", 1)[-1]
                if not {m.lower(), bare} & low and not m.lower().endswith(":free") and not r.allowed("free-ai", f, line):
                    yield f"{f}:{no}: '{m}' is not in free-ai.json"


@check("third-party", "P1 P3", [append("kit/data/new.csv", "a,b\n1,2\n"), append("THIRD-PARTY.md", "\n| `kit/x.png` | | | |\n")])
def third_party(r):
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in r.read("THIRD-PARTY.md").split("\n") if l.startswith("| `")]
    globs = [re.findall(r"`([^`]+)`", c[0]) for c in rows]
    for c in rows:
        if len(c) < 4 or not all(c[:4]) or re.search(r"\b(unclear|unknown|tbd|\?)", " ".join(c[1:4]), re.I):
            yield f"THIRD-PARTY.md: the row for {c[0]} needs a source, a licence and why we may share it"
    known = [g for gs in globs for g in gs]
    for f in r.files:
        if Path(f).suffix.lower() in ASSETS and not f.startswith("dist/") and not any(fnmatch.fnmatch(f, g) for g in known):
            yield f"{f} has no row in THIRD-PARTY.md (also needed when you made it yourself)"


def texts_in(name, blob, depth=0):
    """(name, text) of everything readable in a file, also inside Office files and zips."""
    ext = Path(name).suffix.lower()
    if ext in OFFICE and depth < 4:
        try:
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                for i in z.infolist():
                    if not i.is_dir():
                        yield from texts_in(f"{name} > {i.filename}", z.read(i), depth + 1)
        except zipfile.BadZipFile:
            yield name, "\x00not a readable file"
    elif ext in (".xml", ".rels"):
        s = blob.decode("utf-8", "replace")
        links = " ".join(re.findall(r'(?:Target|descr|title|name)="([^"]*)"', s))
        yield name, re.sub(r"<[^>]+>", "", re.sub(r"</(?:a:p|w:p|si|dc:\w+|cp:\w+)>", " ", s)) + " " + links
    elif ext in TEXT:
        yield name, blob.decode("utf-16" if blob[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "replace")
    else:
        yield name, " ".join(m.decode("ascii") for m in re.findall(rb"[\x20-\x7e]{8,}", blob))


def nested_plant(root):
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as z:
        z.writestr("word/document.xml", "<w:p><w:t>jane.placeholder@</w:t><w:t>uni-place.edu</w:t></w:p>")
    (root / "dist").mkdir(exist_ok=True)
    with zipfile.ZipFile(root / "dist/extra.zip", "w") as z:
        z.writestr("a/b.docx", inner.getvalue())


def author_plant(root):
    with zipfile.ZipFile(root / "kit/x.docx", "w") as z:
        z.writestr("docProps/core.xml", "<cp:coreProperties><dc:creator>Jane Placeholder</dc:creator></cp:coreProperties>")


@check("private", "P2", [append("LEARN.md", "\nWrite to jane.placeholder@uni-place.edu\n"), append("kit/a.R", "\nx <- 'C:/Users/janep/file'\n"), nested_plant, author_plant,
                         append("LEARN.md", "\nhttps://docs.google.com/spreadsheets/d/abc123\n"), append("kit/k.json", '\n{"k": "sk-' + "a1" * 15 + '"}\n')])
def private(r):
    n = 0
    for f in r.files:
        if f == "tools/check.py" or f.startswith("LICENSE"):
            continue
        for name, text in texts_in(f, (r.root / f).read_bytes()):
            n += 1
            if text == "\x00not a readable file":
                yield f"{name} could not be opened, so it was not checked"
            for what, pat in PRIVATE:
                m = pat.search(text)
                if m and not r.allowed("private", f, m.group(0)):
                    yield f"{name}: {what} ('{m.group(0)[:12]}...')"
        if Path(f).suffix.lower() in OFFICE | {".zip"}:
            for name, who in authors(f, (r.root / f).read_bytes()):
                yield f"{name}: the file properties name a person ('{who[:3]}...'); empty them"
    if n < 5:
        yield "almost nothing was searched"


def authors(name, blob, depth=0):
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            for i in z.namelist():
                if i.endswith("docProps/core.xml"):
                    for who in re.findall(r"<(?:dc:creator|cp:lastModifiedBy)>([^<]+)<", z.read(i).decode("utf-8", "replace")):
                        if who.strip() not in ("", "python-docx", "PptxGenJS"):
                            yield name, who
                elif Path(i).suffix.lower() in OFFICE and depth < 4:
                    yield from authors(f"{name} > {i}", z.read(i), depth + 1)
    except zipfile.BadZipFile:
        return


URL = re.compile(r"https?://[^\s\"'<>)\]}`|\\]+")


def urls(r):
    """Addresses in this hackathon's own files. The shared files are checked once, in the course repository."""
    same = set(json.loads(r.read("tools/shared.json") or "{}").get("files", {}))
    for f in r.text_files():
        if f in same or f in ("tools/check.json", "tools/shared.json"):
            continue
        for u in URL.findall(r.read(f)):
            yield f, u.rstrip(".,;:*")


@check("links", "G4", [append("LEARN.md", "\nhttps://not-on-the-list.example.net/x\n")])
def links(r):
    ok = r.cfg.get("sites", [])
    for f, u in urls(r):
        host = re.sub(r"^https?://([^/:?#]+).*", r"\1", u).lower()
        if not any(host == s or host.endswith("." + s) for s in ok):
            yield f"{f}: {host} is not in 'sites' of tools/check.json"


@check("privacy", "P4", [edit("PRIVACY.md", "nothing", "something"), edit("PRIVACY.md", "\n", "\nExtra promise.\n")])
def privacy(r):
    s = r.root / "share" / "privacy.py"
    if not s.is_file():
        yield "share/ is missing: the statistics question and PRIVACY.md come from it"
        return
    p = subprocess.run([sys.executable, str(s)], capture_output=True, creationflags=NOWIN)
    if p.returncode or p.stdout.decode("utf-8").replace("\r\n", "\n").strip() != r.read("PRIVACY.md").strip():
        yield "PRIVACY.md is not the text that share/privacy.py writes: run 'python share/privacy.py > PRIVACY.md' (the program and the promise must be the same)"


def chart_plant(root):
    """A picture or chart changed inside the slide file, which the slide texts do not show."""
    f = root / "slides/deck.pptx"
    with zipfile.ZipFile(f, "a") as z:
        z.writestr("ppt/media/image99.png", b"changed by hand")


@check("slides", "S1 P5", [edit("slides/deck.yaml", "title: ", "title: New ", 99), remove("slides/deck.pptx"), chart_plant])
def slides(r):
    tool = r.root / "slides/system/check_deck.py"
    decks = [f for f in r.files if f.startswith("slides/") and f.endswith(".pptx") and not f.startswith("slides/system/")]
    if not decks:
        yield "there is no .pptx in slides/: run python slides/system/build_deck.py slides/deck.yaml"
        return
    try:
        import pptx  # noqa: F401
        import yaml  # noqa: F401
        import PIL  # noqa: F401
    except ImportError as e:
        raise Stop(f"needs a package: pip install -r slides/system/requirements.txt ({e.name})")
    p = subprocess.run([sys.executable, str(tool), *[str(r.root / f) for f in decks]], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NOWIN)
    for l in p.stdout.split("\n"):
        if l.startswith("  - "):
            yield l[4:]
    if p.returncode and "  - " not in p.stdout:
        yield (p.stderr or p.stdout).strip()[-300:]
    with tempfile.TemporaryDirectory() as t:
        for d in decks:
            text = str(Path(d).with_suffix(".yaml").as_posix())
            if not (r.root / text).is_file():
                yield f"{d} has no {text}: every slide file is built from a text file"
                continue
            q = subprocess.run([sys.executable, str(tool.with_name("build_deck.py")), str(r.root / text), f"{t}/d.pptx"], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NOWIN)
            if q.returncode:
                yield (q.stderr or q.stdout).strip()[-300:]
                continue
            with zipfile.ZipFile(f"{t}/d.pptx") as a, zipfile.ZipFile(r.root / d) as b:
                part = lambda z: {n: z.read(n) for n in z.namelist() if re.match(r"ppt/(slides|notesSlides|charts|media)/[^/]+$", n)}  # noqa: E731
                if part(a) != part(b):
                    yield f"{d} is not what {text} builds: change the text file and build again"


@check("evidence", "H1 H2 R5", [edit("TEST-RESULTS.md", "SHA-256: ", "SHA-256: 0"), append("TEST-RESULTS.md", "\n| Whole route | Mac | it worked | fine | today |\n"),
                                append("kit/AGENTS.md", "\nOne more line.\n")])
def evidence(r):
    t, zs = r.read("TEST-RESULTS.md"), r.zips()
    if not zs:
        raise Stop("no zip in dist/ yet: build it with the deploy skill or the command in CONTRIBUTING.md")
    for z in zs:
        h = hashlib.sha256((r.root / z).read_bytes()).hexdigest()
        if f"SHA-256: {h}" not in t:
            yield f"TEST-RESULTS.md does not name {z} as it is now (SHA-256: {h})"
        with zipfile.ZipFile(r.root / z) as q:
            if q.testzip():
                yield f"{z} is damaged"
            if not any("answers/" in n for n in q.namelist()):
                yield f"{z} has no answers/ folder; nothing is held back"
            inside = {n.split("/", 1)[-1] for n in q.namelist()}
            for need in ("START-WINDOWS.cmd", "START-MAC.command", "start/start.py", "LEARN.docx", "PRIVACY.md"):
                if need not in inside:
                    yield f"{z} lacks {need}"
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run([sys.executable, str(r.root / "tools/build_zip.py"), f"{tmp}/again.zip"], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NOWIN)
            if p.returncode or hashlib.sha256(Path(f"{tmp}/again.zip").read_bytes()).hexdigest() != h:
                yield f"{z} was not built from the files as they are now: run python tools/build_zip.py and test again"
    rows = [l for l in t.split("\n") if l.startswith("|") and not re.match(r"\|\s*(-|:|What)", l)]
    if not rows:
        yield "TEST-RESULTS.md has no results"
    for l in rows:
        if not re.search(r"\b(" + "|".join(LABELS) + r"|NOT RUN)\b", l):
            yield f"TEST-RESULTS.md: a row without a label ({', '.join(LABELS)} or NOT RUN): {l[:60]}"
    if r.release:
        for system in ("Windows", "Mac"):
            ran = any(system in l and re.search(r"\b(LOCAL-OS|REAL-OS)\b", l) and "NOT RUN" not in l for l in rows)
            why = r.cfg.get("not_supported", {}).get(system, "")
            if not ran and len(why.split()) < 4:
                yield f"never tried on a {system} computer: TEST-RESULTS.md needs a row marked LOCAL-OS or REAL-OS, or tools/check.json says under not_supported why {system} is left out"


@check("known-problems", "H7", [edit("TODO.md", "## Serious\n", "## Serious\n- The start file does nothing on a Mac.\n"), edit("TODO.md", "## Small", "## Tiny")])
def known(r):
    t = r.read("TODO.md")
    for h in ("Serious", "Worth fixing", "Small"):
        m = re.search(rf"^## {h}\n(.*?)(?=^## |\Z)", t, re.M | re.S)
        if not m:
            yield f"TODO.md lacks the section '## {h}'"
        elif h == "Serious" and re.search(r"^- ", m.group(1), re.M):
            yield "TODO.md: a serious problem is open; fix it before a release"
        elif not m.group(1).strip():
            yield f"TODO.md: '{h}' is empty; write 'None known.' if that is so"


@check("skills", "G2", [edit(".claude/skills/{name}-qa/SKILL.md", "tools/check.py", "tools/gone.py"), append(".claude/skills/{name}-review/SKILL.md", "\nRead ~/.claude/skills/x.\n")])
def skills(r):
    name = r.cfg.get("name", "")
    for k in SKILLS:
        f = f".claude/skills/{name}-{k}/SKILL.md"
        t = r.read(f)
        if not re.match(r"---\nname: " + re.escape(f"{name}-{k}") + r"\ndescription: \S", t):
            yield f"{f} is missing, or does not start with its name and description"
        if re.search(r"~/\.claude|_shared/|\$HOME/\.claude", t):
            yield f"{f} uses something outside this repository"
        for p in set(re.findall(r"(?<![\w/.-])((?:tools|slides|tests|share|kit|answers|\.github)/[\w./-]+)", t)):
            if not (r.root / p.rstrip("/.")).exists():
                yield f"{f} names {p}, which does not exist"


@check("licence", "G3", [append("LICENSE", "\nExcept on Sundays.\n"), edit("CITATION.cff", "license: AGPL-3.0", "license: MIT")])
def licence(r):
    h = hashlib.sha256(" ".join(r.read("LICENSE").split()).encode()).hexdigest()
    if h != "2cd0fb7883a3b3553dedbb0bad171646d46f51e2642951aae7c59cb5cec86c46":
        yield "LICENSE is not the unchanged text of the GNU AGPL, version 3"
    if not re.search(r"^license: AGPL-3\.0", r.read("CITATION.cff"), re.M):
        yield "CITATION.cff names another licence"
    v = (re.search(r"^version: [\"']?([\d.]+)", r.read("CITATION.cff"), re.M) or [0, None])[1]
    if f"## {v}" not in r.read("CHANGELOG.md") or v != r.cfg.get("version"):
        yield f"the version differs between CITATION.cff ({v}), CHANGELOG.md and tools/check.json ({r.cfg.get('version')})"


@check("syntax", "K3", [append("kit/a.py", "\ndef broken(:\n"), append("kit/b.json", '{"a": }')])
def syntax(r):
    for f in r.files:
        try:
            if f.endswith(".py"):
                ast.parse(r.read(f))
            elif f.endswith(".json"):
                json.loads(r.read(f))
        except (SyntaxError, ValueError) as e:
            yield f"{f}: {e}"


@check("shared-files", "G1", [append("tools/words.json", " ")])
def shared(r):
    d = json.loads(r.read("tools/shared.json") or "{}")
    if not d.get("files"):
        yield "tools/shared.json is missing: it records the files that all hackathons share"
    for f, h in d.get("files", {}).items():
        now = hashlib.sha256(r.read(f).encode()).hexdigest()
        if now != h:
            yield f"{f} differs from the course's shared copy {d.get('version')}; change it in the course repository, then update every hackathon"


# pytest: "1 skipped" · unittest: "OK (skipped=1)" · node: "# skipped 1" · R testthat: "SKIP 1"
SKIPPED = re.compile(r"\b[1-9]\d* skipped\b|skipped[= ][1-9]\d*|\bSKIP [1-9]\d*|no tests ran|\bRan 0 tests\b|^\W*tests 0$", re.M)


def run_tests(r):
    ts = r.cfg.get("tests", [])
    if not ts:
        yield "tools/check.json lists no tests"
    for t in ts:
        cmd = [sys.executable if c == "{python}" else c for c in t["cmd"]]
        try:
            p = subprocess.run(cmd, cwd=r.root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=t.get("timeout", 600), creationflags=NOWIN)
        except FileNotFoundError:
            yield f"test '{t['name']}': {cmd[0]} is not installed here"
            continue
        except subprocess.TimeoutExpired:
            yield f"test '{t['name']}' took longer than {t.get('timeout', 600)} s"
            continue
        out = p.stdout + p.stderr
        if p.returncode:
            yield f"test '{t['name']}' failed: ...{out.strip()[-60_000 if os.environ.get('CI') else -600:]}"
        elif SKIPPED.search(out):
            yield f"test '{t['name']}' skipped something: {SKIPPED.search(out).group(0)}"


def online(r):
    seen = {}
    for f, u in urls(r):
        seen.setdefault(u, f)

    def answers(u):
        try:
            urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (link check)"}), timeout=20).close()
        except Exception as e:
            code = getattr(e, "code", None)
            return None if code in (401, 403, 405, 429) else code or type(e).__name__     # those sites are there, but do not answer programs

    with ThreadPoolExecutor(8) as pool:
        for u, why in zip(seen, pool.map(answers, seen)):
            if why:
                yield f"{seen[u]}: {u} does not answer ({why})"


def hide(s):
    home = str(Path.home())
    for h in {home, home.replace("\\", "/"), home.replace("\\", "\\\\"), str(ROOT)}:
        s = s.replace(h, "~")
    return re.sub(re.escape(Path.home().name) + r"(?=[\\/])", "you", s)


def run(r, names, extra=(), release=False):
    bad = 0
    jobs = [(n, *CHECKS[n]) for n in names] + list(extra)
    for name, fn, ids in jobs:
        try:
            found = list(dict.fromkeys(fn(r)))
        except Stop as e:
            print(hide(f"NOT RUN {name} ({ids}): {e}"))
            bad += release
            continue
        except Exception as e:      # a check that breaks is not a pass
            found = [f"the check itself broke: {type(e).__name__}: {e}"]
        bad += bool(found)
        print(f"{'FAIL' if found else 'PASS'} {name} ({ids})")
        for x in found[:25]:
            print("   -", hide(x))
        if len(found) > 25:
            print(f"   - and {len(found) - 25} more")
    return bad


def self_test(root):
    """Each fault in its own copy; a check that already complains must complain about something new."""
    def found(c, i, plant, before):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "copy"
            shutil.copytree(root, d, ignore=shutil.ignore_patterns(*SKIP_DIRS))
            plant(d)
            return bool(set(CHECKS[c][0](Repo(d))) - before)

    jobs, missed = [], 0
    with ThreadPoolExecutor(4) as pool:
        for c, faults in FAULTS.items():
            try:
                before = set(CHECKS[c][0](Repo(root)))
            except Stop as e:
                print(f"NOT RUN {c}: {e}")
                continue
            jobs += [(c, i, pool.submit(found, c, i, plant, before)) for i, plant in enumerate(faults, 1)]
        for c, i, job in jobs:
            ok = job.result()
            missed += not ok
            print(f"{'found ' if ok else 'MISSED'} {c} fault {i}")
    print("every planted fault was found" if not missed else f"{missed} fault(s) were missed")
    return missed


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for o in ("tests", "online", "release", "self-test"):
        a.add_argument("--" + o, action="store_true")
    a.add_argument("--only", choices=list(CHECKS))
    a.add_argument("--root", default=str(ROOT), help=argparse.SUPPRESS)
    o = a.parse_args()
    if o.self_test:
        return bool(self_test(Path(o.root)))
    extra = [("tests", run_tests, "H3")] * (o.tests or o.release) + [("online", online, "G4")] * (o.online or o.release)
    bad = run(Repo(o.root, o.release), [o.only] if o.only else list(CHECKS), extra, o.release)
    print("\nEverything is there and fits together. This does not show that the lesson is good: a reader has to judge that." if not bad else f"\n{bad} check(s) to fix.")
    if not o.release:
        print("Not covered here: " + ", ".join(x for x, y in (("the tests (--tests)", o.tests), ("web addresses (--online)", o.online)) if not y) + "." if not (o.tests and o.online) else "")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
