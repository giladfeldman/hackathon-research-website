"""Build the zip that learners download, always the same way: the same files give the same zip.

    python tools/build_zip.py [other.zip]

It writes dist/<name>.zip and prints its SHA-256. In a git repository only files that git knows are taken, so a forgotten
draft or private note never gets in; the others are named. 'zip' in tools/check.json may name extra files to leave out.
"""
import hashlib
import io
import json
import re
import subprocess
import sys
import zipfile
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAKE = ["kit/*", "slides/[!/]*.pptx", "slides/[!/]*.pdf", "answers/*", "tasks/*", "share/*", "start/*", "free-ai/*", "free-ai.json", "LEARN.*", "TEACH.*", "PRIVACY.md", "LICENSE*",
        "THIRD-PARTY.md", "START-*", "README.md", "TODO.md", "CITATION.cff"]
LEAVE = ["*__pycache__*", "*.pyc", "share/sent/*", "*/.DS_Store", "*Thumbs.db", "*~$*", "start/release.json", "start/started.txt"]
CRLF, UNIX = (".cmd", ".bat"), (".sh", ".command")
TEXT = (".md", ".txt", ".py", ".r", ".rmd", ".qmd", ".json", ".jsonc", ".yaml", ".yml", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".mts", ".css", ".html", ".toml", ".svg", ".command", ".sh", ".cff", ".gitignore", ".sealed")


def wanted(f, leave):
    if f.startswith("slides/") and f.count("/") > 1:
        return False
    return any(fnmatch(f, t) for t in TAKE) and not any(fnmatch(f, x) for x in leave)


def chosen(cfg):
    """(files to take, files that git does not know)"""
    leave = LEAVE + cfg.get("zip", {}).get("leave_out", [])
    files = sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.relative_to(ROOT).parts)
    files = [f for f in files if wanted(f, leave)]
    if not (ROOT / ".git").exists():
        return files, []
    known = set(subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8").split("\0"))
    return [f for f in files if f in known], [f for f in files if f not in known]


def content(f):
    data = (ROOT / f).read_bytes()
    if f.lower().endswith(CRLF):       # Windows needs one kind of line end, Mac and Linux the other
        return data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    if f.lower().endswith(TEXT) or f.startswith("LICENSE"):
        return data.replace(b"\r\n", b"\n")
    return data                        # data tables and pictures stay exactly as they are


def build(cfg):
    files, unknown = chosen(cfg)
    if not any(f.startswith("kit/") for f in files):
        raise SystemExit("FAIL: kit/ is empty" + (" (git does not know its files yet: git add them)" if unknown else ""))
    parts = {f: content(f) for f in files}
    parts["start/release.json"] = (json.dumps({"name": cfg["name"], "version": cfg["version"], "files": sorted(parts)}, indent=1) + "\n").encode()
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        for f, data in sorted(parts.items()):
            i = zipfile.ZipInfo(f"{cfg['name']}/{f}", (2026, 1, 1, 0, 0, 0))
            i.compress_type, i.create_system = zipfile.ZIP_STORED, 3      # not compressed: versions of Python compress differently
            i.external_attr = (0o755 if f.endswith(UNIX) else 0o644) << 16
            z.writestr(i, data)
    return out.getvalue(), len(parts), unknown


def main():
    cfg = json.loads((ROOT / "tools/check.json").read_text(encoding="utf-8"))
    if not re.fullmatch(r"[a-z0-9-]+", cfg["name"]):
        raise SystemExit("FAIL: 'name' in tools/check.json may hold small letters, digits and - only")
    data, n, unknown = build(cfg)
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / f"{cfg['name']}.zip"
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(data)
    print(f"{out.name}: {n} files")
    for f in unknown:
        print(f"LEFT OUT, git does not know it: {f}")
    print("SHA-256:", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    sys.exit(main())
