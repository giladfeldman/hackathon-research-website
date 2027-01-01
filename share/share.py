"""Asks once whether short messages may be sent, sends them only after a yes, and never gets in the way.

    python share/share.py status        what was answered, and what would be sent
    python share/share.py ask           open the question page
    python share/share.py off           stop sending (always works)
    python share/share.py report FILE   show a problem report, and send it only if you say so
    python share/share.py delete CODE   delete a report you sent

What a message contains is written in message.json and nowhere else. A yes can only be given on the page.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import platform
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

HERE = Path(__file__).resolve().parent
NOWIN = 0x08000000 if os.name == "nt" else 0


def message():
    return json.loads((HERE / "message.json").read_text(encoding="utf-8"))


def state_file():
    return Path(os.environ.get("HACKATHON_SHARE_FILE") or Path.home() / ".config" / "metascience" / "share.json")


def receiver():
    return os.environ.get("HACKATHON_SHARE_TEST_RECEIVER") or message()["receiver"]


def answer():
    """'yes', 'no', or None when there is no valid answer to the present text."""
    if os.environ.get("HACKATHON_SHARE", "").lower() in ("off", "no", "0") or os.environ.get("CI"):
        return "no"
    try:
        s = json.loads(state_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(s, dict) or s.get("answer") not in ("yes", "no"):
        return None
    if s["answer"] == "yes" and s.get("text_version") != message()["text_version"]:
        return None
    return s["answer"]


def _save(a):
    f = state_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"answer": a, "text_version": message()["text_version"], "day": dt.date.today().isoformat()}), encoding="utf-8")


# ---- what is sent ---------------------------------------------------------------------------------------------------
def models():
    """Every name on the kit's own list and on the newer one, when there is one."""
    out = set()
    newer = Path(os.environ.get("HACKATHON_FREE_AI_CACHE") or Path.home() / ".config" / "metascience" / "free-ai.json")
    for f in (HERE.parent / "free-ai.json", HERE / "free-ai.json", newer):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            out |= {*d["opencode_free"], *(m for p in d["providers"] for m in p.get("free_models", []))}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    return out


def system():
    if os.environ.get("CODESPACES") == "true":
        return "codespace"
    if sys.platform == "win32":
        return "windows-11" if sys.getwindowsversion().build >= 22000 else "windows-10"
    if sys.platform == "darwin":
        v = "mac-" + platform.mac_ver()[0].split(".")[0]
        return v if v in next(f for f in message()["fields"] if f["name"] == "system")["values"] else "mac-other"
    return "linux" if sys.platform.startswith("linux") else "other"


def bucket_minutes(m):
    return "unknown" if m is None else next((n for top, n in ((5, "0-5"), (15, "6-15"), (30, "16-30"), (60, "31-60")) if m <= top), "60+")


def bucket_attempt(n):
    return "1" if n <= 1 else "2-3" if n <= 3 else "4+"


def build(**given):
    """Only known fields with allowed values. Anything else becomes 'other', 'unknown' or empty; it is never passed on."""
    m, out = message(), {}
    given = {"system": system(), "text_version": str(m["text_version"]), **given}
    for f in m["fields"]:
        v = str(given.get(f["name"], ""))
        if "values" in f:
            v = v if v in f["values"] else next((d for d in ("other", "unknown", "none", "first") if d in f["values"]), f["values"][0])
        elif "values_from" in f:
            v = v if v in models() else "unknown"
        elif not re.fullmatch(f["pattern"], v):
            v = ""
        out[f["name"]] = v
    if not out["event"] or not out["hackathon"] or given.get("event") != out["event"]:
        raise ValueError("a message needs a known event and a hackathon")
    return out


def event(folder=None, **given):
    """Send one message after a yes. Never raises, never waits, never prints."""
    try:
        if answer() != "yes" or not receiver():
            return False
        body = json.dumps(build(**given))
        d = Path(folder or Path.cwd()) / "sent"
        d.mkdir(parents=True, exist_ok=True)
        f = d / f"{dt.datetime.now():%Y-%m-%d-%H%M%S}-{secrets.token_hex(2)}.json"
        f.write_text(body, encoding="utf-8")
        subprocess.Popen([sys.executable, str(HERE / "share.py"), "_post", str(f)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=NOWIN, close_fds=True)
        return True
    except Exception:
        return False


def _post(path, data, timeout=5):
    q = urllib.request.Request(receiver().rstrip("/") + path, data=data, method="POST",
                               headers={"Content-Type": "application/json", "User-Agent": "hackathon-kit", "X-Hackathon": "1"})
    with urllib.request.urlopen(q, timeout=timeout) as r:
        return r.read(2000).decode("utf-8", "replace").strip()


# ---- taking private things out of a report --------------------------------------------------------------------------
def scrub(t):
    home = Path.home()
    names = {os.environ.get("USERNAME", ""), os.environ.get("USER", ""), home.name, socket.gethostname(), socket.gethostname().split(".")[0]}
    for p in sorted({str(home), str(home).replace("\\", "/"), str(home).replace("\\", "\\\\")}, key=len, reverse=True):
        t = re.sub(re.escape(p) + r"(?![\\/])", "[home]", t, flags=re.I)
    # of every full path only the file name stays: folder names tell about people, employers and projects
    t = re.sub(r"(?:(?<![A-Za-z])[A-Za-z]:[\\/]+|\\{2,}(?=\w))(?:[^\\/:*?\"<>|\r\n]+[\\/]+)*", "[folder]/", t)
    t = re.sub(r"(?<![\w:/.\])~-])~?/(?:[^/\s:\"'<>|][^/:\"'<>|\r\n]*/)+", "[folder]/", t)
    t = re.sub(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", "[key]", t, flags=re.S)
    t = re.sub(r"[\w.+%-]+@[\w-]+(?:\.[\w-]+)+", "[e-mail]", t)
    t = re.sub(r"(?i)(?:authorization[\"']?\s*[=:]\s*[\"']?)?\b(?:bearer|basic)\s+[^\s\"',;]{6,}", "[key]", t)
    word = r"[\w-]*(?:token|api[_-]?key|password|passwd|secret|authorization|credential)"
    t = re.sub(rf"(?i){word}[\w-]*[\"']?\s*[=:]\s*(?:\"[^\"\r\n]*\"|'[^'\r\n]*'|[^\s\"',;]+)", "[key]", t)
    t = re.sub(r"(?i)\b(?:token|api[_-]?key|password|passwd|secret)\s+(?=\S*\d)[^\s\"',;]{6,}", "[key]", t)
    t = re.sub(r"(?<![A-Za-z0-9])(?:sk|gsk|nvapi|ghp|gho|ghs|ghu|github_pat|xai|rqsty|AIza|AKIA)[-_]?[A-Za-z0-9_-]{12,}", "[key]", t)
    t = re.sub(r"(?<![A-Za-z0-9/+_-])(?=[A-Za-z0-9_-]*\d)(?=[A-Za-z0-9_-]*[A-Za-z])[A-Za-z0-9_-]{32,}(?![A-Za-z0-9])", "[long code]", t)
    t = re.sub(r"(https?://[^\s?#\"']+)[?#][^\s\"']*", r"\1", t)
    t = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "[address]", t)
    for n in sorted((n for n in names if len(n) > 2 and n.lower() not in ("user", "root", "runner", "vscode", "codespace")), key=len, reverse=True):
        t = re.sub(r"(?<![A-Za-z0-9])" + re.escape(n) + r"(?![A-Za-z0-9])", "[name]", t, flags=re.I)
    return t


# ---- the page -------------------------------------------------------------------------------------------------------
CSS = """body{font:18px/1.5 Arial,sans-serif;color:#14181f;max-width:44rem;margin:2rem auto;padding:0 1rem}h1{background:#0f2347;color:#fff;
padding:1rem;font-size:1.5rem}button{font:inherit;font-weight:bold;min-width:9rem;padding:.8rem;margin:.3rem .6rem .3rem 0;background:#fff;color:#0f2347;
border:3px solid #0f2347;cursor:pointer}button:focus-visible{outline:4px solid #98182a;outline-offset:2px}table{border-collapse:collapse}td,th{text-align:left;
border-bottom:1px solid #cbd2de;padding:.2rem .8rem .2rem 0}textarea{width:100%;height:22rem;font:14px/1.4 monospace;box-sizing:border-box}"""


def page(title, body):
    return (f"<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>{html.escape(title)}</title>"
            f"<style>{CSS}</style><h1>{html.escape(title)}</h1>{body}</html>").encode()


def question(token):
    m = message()
    rows = "".join(f"<tr><td>{html.escape(f['says'])}<td>{html.escape(f['example'])}" for f in m["fields"])
    never = "".join(f"<li>{html.escape(n)}" for n in m["never"])
    return page("May this hackathon send us short messages about how it goes?", f"""<p>{html.escape(m['why'])} The hackathon works the same if you say no.</p>
<form method='post' action='/?t={token}'><button name='a' value='yes'>Yes</button><button name='a' value='no'>No</button></form>
<p>A message looks like this, and contains nothing else:</p><table><tr><th>What<th>Example{rows}</table>
<p>We never send:</p><ul>{never}</ul>
<p>Messages are kept for {m['keep_days']} days in a database in the European Union. A copy of each one is saved in the folder <b>sent</b> on your computer.
You can stop at any time: ask the AI to turn sharing off. One answer counts for all hackathons of this course. If you do not answer, nothing is sent and the question comes again next time. Responsible: {html.escape(m['responsible'])}.
The full text is in PRIVACY.md.</p>""")


def enter_pressed():
    """Looks without waiting, so that no reader stays behind and swallows the next answer."""
    try:
        if not sys.stdin or not sys.stdin.isatty():
            return False
        if os.name == "nt":
            import msvcrt
            return msvcrt.kbhit() and msvcrt.getwch() in "\r\n"
        import select
        return bool(select.select([sys.stdin], [], [], 0)[0]) and sys.stdin.readline() is not None
    except Exception:
        return False


def serve(make_page, on_post, wait, opener=None):
    """A page on this computer only. Returns what on_post gave, or None when nobody answered in time."""
    token, got, done = secrets.token_urlsafe(24), [], threading.Event()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def ok(self):
            host = (self.headers.get("Host") or "").split(":")[0]
            return self.path == f"/?t={token}" and (host in ("127.0.0.1", "localhost") or host.endswith(".app.github.dev"))

        def out(self, code, body):
            self.send_response(code)
            for k, v in (("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"),
                         ("X-Frame-Options", "DENY"), ("Referrer-Policy", "no-referrer"),
                         ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self.out(200, make_page(token)) if self.ok() else self.out(404, b"not found")

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not self.ok() or n > 400_000:
                return self.out(404, b"not found")
            r = on_post({k: v[0] for k, v in parse_qs(self.rfile.read(n).decode("utf-8", "replace"), keep_blank_values=True).items()})
            if r is None:
                return self.out(400, page("Please choose Yes or No", "<p>Go back and choose.</p>"))
            got.append(r[0])
            self.out(200, page(r[1], f"<p>{html.escape(r[2])}</p><p>You can close this page and go back to the hackathon.</p>"))
            done.set()

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    url = f"http://127.0.0.1:{port}/?t={token}"
    end = time.time() + wait
    if os.environ.get("CODESPACES") == "true" and os.environ.get("CODESPACE_NAME"):
        url = f"https://{os.environ['CODESPACE_NAME']}-{port}.app.github.dev/?t={token}"
    try:
        (opener or webbrowser.open)(url)
        print(f"  If no page opened, open this address yourself: {url}\n  Or press Enter here to go on without answering.", flush=True)
        while not done.wait(.2) and time.time() < end and not enter_pressed():
            pass
        if done.is_set():
            time.sleep(.3)       # let the last page reach the browser
    finally:
        srv.shutdown()
        srv.server_close()
    return got[0] if got else None


def ask(wait=120, opener=None):
    def post(f):
        a = f.get("a")
        if a not in ("yes", "no"):
            return None
        _save(a)
        return a, "Thank you" if a == "yes" else "Nothing will be sent", "You can change this at any time: ask the AI in the kit to turn sharing off." if a == "yes" else "The hackathon works the same."
    return serve(question, post, wait, opener)


def ask_if_needed(wait=120, opener=None):
    """At the normal start. No receiver, an answer already given, or no screen: do not ask."""
    try:
        if not receiver() or answer() or os.environ.get("HACKATHON_NO_BROWSER"):
            return answer()
        print("  A page opened in your browser with one question about sharing. Choose Yes or No there.")
        return ask(wait, opener) or answer()
    except Exception:
        return None


def report(text, wait=600, opener=None):
    """A separate question each time. The learner sees the text, may change it, and sends it or not. Returns the code or None."""
    if not receiver() or os.environ.get("HACKATHON_SHARE", "").lower() in ("off", "no", "0"):
        return None
    shown = scrub(text)[-20_000:]

    def show(token):
        return page("Send this report about the problem?", f"""<p>This is the whole report. Names, folder names, addresses and keys were taken out by a program,
which can miss one. It may show lines that the kit printed about your data. Please read it. You can change or delete anything.</p><form method='post' action='/?t={token}'><textarea name='r' aria-label='The report'>{html.escape(shown)}</textarea>
<p><button name='a' value='send'>Send it</button><button name='a' value='no'>Do not send</button></p></form>
<p>It is kept for {message()['report_days']} days in the European Union. You get a code, with which you can have it deleted.</p>""")

    def post(f):
        if f.get("a") == "no":
            return "", "Nothing was sent", ""
        if f.get("a") != "send" or not f.get("r", "").strip():
            return None
        try:
            code = _post("/report", json.dumps({"hackathon": report.hackathon, "version": report.version, "text": scrub(f["r"])}).encode(), 15)
        except urllib.error.HTTPError as e:
            why = {413: "It is too long. Shorten it and try again.", 429: "Too many arrived at once. Try again in a minute.",
                   503: "No more reports can be taken today. Try again tomorrow."}.get(e.code, "It was not accepted.")
            return "", "The report was not sent", why + " You can also report the problem on the GitHub page of this hackathon."
        except Exception:
            return "", "The report could not be sent", "The address does not answer. Nothing was sent. You can report it on the GitHub page of this hackathon."
        if not re.fullmatch(r"[A-Z2-9]{10}", code):
            return "", "The report could not be sent", "Please try again tomorrow, or report it on the GitHub page of this hackathon."
        return code, f"Sent. Your code is {code}", "Keep the code if you want to ask about the report or have it deleted."
    return serve(show, post, wait, opener) or None


report.hackathon, report.version = "", ""


def main(a):
    cmd = a[0] if a else "status"
    if cmd == "_post":
        try:
            _post("/event", Path(a[1]).read_bytes())
        except Exception:
            pass
    elif cmd == "status":
        print("Sharing:", {"yes": "on", "no": "off", None: "not asked yet, so nothing is sent"}[answer()], "" if receiver() else "(this version has no address to send to)")
        print(json.dumps({f["name"]: f["example"] for f in message()["fields"]}, indent=1))
    elif cmd == "off":
        _save("no")
        print("Sharing is off. Nothing will be sent.")
    elif cmd == "ask":
        if not receiver():
            print("This version sends nothing, so there is nothing to ask.")
        else:
            print({"yes": "Sharing is on.", "no": "Sharing is off.", None: "No answer was given; nothing is sent."}[ask()])
    elif cmd == "report" and len(a) > 1:
        code = report(Path(a[1]).read_text(encoding="utf-8", errors="replace"))
        print(f"Sent. Code: {code}" if code else "Nothing was sent.")
    elif cmd == "delete" and len(a) > 1:
        print(_post("/delete", json.dumps({"code": a[1].strip().upper()}).encode(), 15))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
