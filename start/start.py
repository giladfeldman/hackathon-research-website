"""What happens after the double-click: checks the folder, asks once about sharing, looks at what this computer has, opens the guide.

Everything it does can also be done by hand: open LEARN.docx and follow it. A problem here never stops the hackathon.
start.json says what this hackathon needs: "check" (a command that looks for missing tools), "open" (files), "run" (a command at the end).
"""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOWIN = 0x08000000 if os.name == "nt" else 0


def load(f, default):
    try:
        return json.loads((ROOT / f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def module(f):
    try:
        spec = importlib.util.spec_from_file_location(Path(f).stem, ROOT / f)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    except Exception:
        return None


def show(f):
    """Opens a file with the program the person normally uses, and says so."""
    p = ROOT / f
    if os.environ.get("HACKATHON_NO_BROWSER"):
        print(f"  (would open {f})")
    elif os.name == "nt":
        os.startfile(p)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not os.environ.get("HACKATHON_NO_BROWSER"):
        print(f"  Opened {f}.")


def command(c):
    return [sys.executable if a == "{python}" else a for a in c]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    release, me = load("start/release.json", {}), load("start/start.json", {})
    gone = [f for f in release.get("files", []) if not (ROOT / f).is_file()]
    if gone:
        print("  Some files are missing, so the zip was not unpacked completely:\n    " + "\n    ".join(gone[:6]) +
              "\n  Unpack the whole zip again, best in Documents, and start the file in the new folder.")
        return 2
    marker = ROOT / "start" / "started.txt"
    again = marker.exists()
    share, free = module("share/share.py"), module("free-ai/free_ai.py")

    def tell(event, **more):
        if share and release:
            share.event(ROOT, event=event, hackathon=release["name"], version=release["version"], run="again" if again else "first", **more)
    if share:
        share.ask_if_needed()                # the question comes before anything goes over the internet
    if free:
        free.refresh()
    tell("start")
    try:
        marker.write_text("The hackathon was started here before.\n")
    except OSError:
        print("  This folder cannot be written to. Move it to Documents and start again.")
        tell("setup_failed", error="permission")
        return 2
    if me.get("check"):
        try:
            ok = subprocess.run(command(me["check"]), cwd=ROOT, timeout=300).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            ok = False
        tell("setup_ok" if ok else "setup_failed", error="none" if ok else "missing_tool")
        if not ok:
            print("  Something is missing on this computer. Show the lines above to the AI in OpenCode and ask it to repair this.\n  The guide opens anyway: every step also has a way without the AI.")
    else:
        tell("setup_ok")
    for f in me.get("open", ["LEARN.docx"]):
        try:
            show(f)
        except OSError:
            print(f"  Open {f} in this folder yourself: {ROOT}")
    if me.get("run"):
        try:
            return subprocess.run(command(me["run"]), cwd=ROOT).returncode
        except KeyboardInterrupt:
            return 0
        except OSError:
            print(f"  {me['run'][0]} was not found on this computer. Follow LEARN.docx; it shows the way without it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
