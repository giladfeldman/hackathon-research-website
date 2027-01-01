"""The menu of this hackathon: pick a step, and it starts the site on this computer, sends the requests to a free AI, and counts your verdicts.

    python kit/menu.py             the menu (the start file opens it)
    python kit/menu.py --do 1.2    one step, then stop

Every step also works without this menu: LEARN.docx says what to open and what to count.
"""
import atexit
import importlib.util
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

sys.dont_write_bytecode = True
KIT = Path(__file__).resolve().parent
ROOT = KIT.parent
MINE = KIT / "my-work"                     # everything that this menu or an AI makes for the learner
STATE = MINE / "results.json"
NOWIN = 0x08000000 if os.name == "nt" else 0
NAME = "research-website"
SITE = KIT / "site"
STEPS = [
    ("Part 1: Be a visitor", [("1.1", "Start the site, and answer as Ada"), ("1.2", "Work out Ada's score by hand")]),
    ("Part 2: Check what the page claims", [("2.1", "Look for faults yourself"), ("2.2", "Run the automatic checks"), ("2.3", "Let an AI look for faults"), ("2.4", "Count who found what"), ("2.5", "Repair the page, and see Ada again")]),
    ("Part 3: Can an average give a person away?", [("3.1", "Five people, and then Ben"), ("3.2", "The same with another rule")]),
    ("Part 4: Your rule", [("4.1", "Your results, and what you would check next time")]),
]
TITLES = {k: t for _, ss in STEPS for k, t in ss}
ANSWERS = iter(Path(os.environ["HACKATHON_ANSWERS"]).read_text(encoding="utf-8").splitlines()) if os.environ.get("HACKATHON_ANSWERS") else None
SPENT = set()                              # models that failed since the menu was opened: not offered again
RULES = {"$schema": "https://opencode.ai/config.json", "share": "disabled", "autoupdate": False,
         "permission": {"edit": "allow", "bash": "deny", "external_directory": "deny", "webfetch": "deny", "websearch": "deny"}}


def helper(f):
    try:
        spec = importlib.util.spec_from_file_location(Path(f).stem, ROOT / f)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    except Exception:
        return None


share, free = helper("share/share.py"), helper("free-ai/free_ai.py")


def load(f, default):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


RELEASE = load(ROOT / "start/release.json", {})
state = {"done": [], "tries": {}, "model": "", "from": {}, "counts": {}, **load(STATE, {})}


def save():
    MINE.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, indent=1), encoding="utf-8")


def tell(event, step, error="none", **more):
    """One short message, only after a yes on the start page, only from the released zip."""
    if share and RELEASE:
        share.event(ROOT, event=event, hackathon=NAME, version=RELEASE["version"], step=step, error=error, run="again" if "1.1" in state["done"] else "first",
                    attempt=share.bucket_attempt(state["tries"].get(step, 1)), **more)


class Back(Exception):
    """The learner typed q inside a step: back to the menu, the step stays open."""


def ask(q, default="", in_menu=False):
    if ANSWERS is not None:
        a = next(ANSWERS, "q").strip()
        print(f"{q} {a}")
    else:
        try:
            a = input(q + " ").strip()
        except (EOFError, KeyboardInterrupt):
            a = "q"
    if a.lower() == "q" and not in_menu:
        raise Back
    return a or default


def yes(q):
    while True:
        a = ask(f"  {q} [y/n]").lower()
        if a[:1] in ("y", "n"):
            return a[0] == "y"
        print("  Please type y or n.")


def number(q, top=50):
    while True:
        a = ask(f"  {q}")
        if a.isdecimal() and int(a) <= top:
            return int(a)
        print(f"  Please type a whole number, 0 to {top}.")


def text(f):
    return f.read_text(encoding="utf-8", errors="replace").strip() if f.is_file() else ""


def write(name, content):
    MINE.mkdir(exist_ok=True)
    (MINE / name).write_text(content.rstrip() + "\n", encoding="utf-8")


def show(*files):
    """Texts open in a simple editor, everything else in its usual program."""
    for p in files:
        if not p.exists():
            continue
        name = p.relative_to(ROOT).as_posix()
        if os.environ.get("HACKATHON_NO_BROWSER"):
            print(f"  (would open {name})")
            continue
        try:
            plain = p.suffix in (".txt", ".R")
            if os.name == "nt":
                subprocess.Popen(["notepad.exe", str(p)]) if plain else os.startfile(p)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", *(["-t"] if plain else []), str(p)])
            else:
                subprocess.Popen(["xdg-open", str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print(f"  Opened {name}.")
        except OSError:
            print(f"  Open {name} yourself. It is in {ROOT}")


# ---- a free AI ----------------------------------------------------------------------------------------------------
def opencode():
    """The program itself. On Windows the installer puts a .cmd file in front of it, which spoils longer requests."""
    if os.environ.get("HACKATHON_OPENCODE"):
        return os.environ["HACKATHON_OPENCODE"].split("|")
    f = shutil.which("opencode")
    if f and os.name == "nt" and not f.lower().endswith(".exe"):
        near = [p for g in ("node_modules/@opencode/cli/bin/opencode.exe", "node_modules/opencode-ai/bin/opencode.exe", "node_modules/opencode-*/bin/opencode.exe") for p in Path(f).parent.glob(g)]
        f = str(near[0]) if near else f
    own = Path.home() / ".opencode/bin" / ("opencode.exe" if os.name == "nt" else "opencode")
    return [f] if f else [str(own)] if own.is_file() else None


def send(model, give, prompt, wanted, seconds=300):
    """One request in an empty folder that holds only the files in give: the AI sees no answers and not what another AI wrote.
    Returns (folder, problem); problem is '' when every wanted file is there."""
    d = Path(tempfile.mkdtemp(prefix="research-website-")).resolve()      # on a Mac the temporary folder is reached through a link
    for src, name in give:
        shutil.copytree(src, d / name) if src.is_dir() else shutil.copy(src, d / name)
    (d / "opencode.json").write_text(json.dumps(RULES), encoding="utf-8")
    try:
        p = subprocess.run([*opencode(), "run", "-m", model, prompt], cwd=d, env={**os.environ, "PWD": str(d)}, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=seconds, creationflags=NOWIN)
    except subprocess.TimeoutExpired:
        return d, "ai_silent"
    except OSError:
        return d, "missing_tool"
    out = p.stdout + p.stderr
    if all(text(d / f) for f in wanted):
        return d, ""
    return d, "ai_limit" if re.search(r"limit|quota|too many requests|\b429\b", out, re.I) else "other" if p.returncode else "check_failed"


WHY = {"ai_limit": "its free limit is reached for now", "ai_silent": "no answer after 5 minutes", "check_failed": "it answered, but did not write the file it was asked for",
       "missing_tool": "OpenCode did not start", "other": "it stopped with an error"}


def models(n, avoid=()):
    """The next n free models for this computer, from different services when possible."""
    have, out, tried = free.connected(), [], set(SPENT) | set(avoid)
    if state["model"] and state["model"] not in tried:
        out.append(state["model"])
        tried.add(state["model"])
    while len(out) < n and (m := free.next_model(out[-1] if out else "", have=have, tried=tried)):
        out.append("/".join(m))
        tried.add(out[-1])
    return out


def no_ai(step, why="This menu found no OpenCode program, so it cannot send the request."):
    print(f"  {why}\n  You go on with answers that free AIs gave earlier to the same requests. They are real, with their mistakes.")
    tell("step_no_ai", step)


def ready():
    return bool(free and opencode())


def failed(step, model, why):
    SPENT.add(model)
    print(f"  {model}: {WHY[why]}.")
    tell("step_failed", step, why, model=model.split("/", 1)[-1])


def one(step, give, prompt, wanted, avoid=(), good=lambda d: True):
    """One request; when a model fails, the next one is offered. Returns (folder, model) or (None, '')."""
    while True:
        m = models(1, avoid)
        if not m:
            print("  Every free model on this computer has been tried. Try again in an hour. Never enter a bank card.")
            return None, ""
        a = ask(f"  Send this to {m[0]}? It takes 1 to 5 minutes. [Enter] yes, [m] another model, [n] without the AI:").lower()
        if a[:1] == "n":
            return None, ""
        if a == "m":
            SPENT.add(m[0])
            state["model"] = ""
            continue
        print("  Working. You can read on in the meantime...")
        d, why = send(m[0], give, prompt, wanted)
        if not why and not good(d):
            why = "check_failed"
        if not why:
            state["model"] = m[0]
            return d, m[0]
        shutil.rmtree(d, ignore_errors=True)
        failed(step, m[0], why)
        if state["model"] == m[0]:
            state["model"] = ""
        if why == "missing_tool":
            return None, ""


def fresh(name):
    """A folder name that is still free: an earlier repair is never overwritten."""
    n, p = 1, MINE / name
    while p.exists():
        n += 1
        p = MINE / f"{name}-{n}"
    return p


# ---- the site on this computer ----------------------------------------------------------------------------------
NODE = (20, 9)
server = {"run": None, "url": "", "data": None}


def node():
    """The program Node.js, which the site needs, or '' when it is missing or too old."""
    f = os.environ.get("HACKATHON_NODE") or shutil.which("node")
    if not f:
        return ""
    try:
        v = subprocess.run([f, "--version"], capture_output=True, text=True, timeout=30, creationflags=NOWIN).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""
    n = re.match(r"v(\d+)\.(\d+)", v)
    return f if n and (int(n[1]), int(n[2])) >= NODE else ""


def packages():
    """Fetches the parts that the site is built with, once. They come from the public store of Node packages (npmjs.com)."""
    if (SITE / "node_modules/.package-lock.json").is_file():        # npm writes this list last: an interrupted start fetches everything again
        return True
    npm = shutil.which("npm", path=os.pathsep.join([str(Path(node()).parent), os.environ.get("PATH", "")]))
    if not npm:
        print("  The program npm, which comes with Node.js, was not found. Install Node.js again from https://nodejs.org")
        return False
    print("  The first time, the site needs its building blocks: about 400 MB on your disk, from npmjs.com. This takes 1 to 10 minutes, on a slow computer up to half an hour...")
    log = MINE / "install-log.txt"
    with log.open("w", encoding="utf-8") as f:
        try:
            p = subprocess.run([npm, "ci", "--no-audit", "--no-fund"], cwd=SITE, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, timeout=3600, creationflags=NOWIN)
        except subprocess.TimeoutExpired:
            print("  That took more than an hour, so it was stopped. Try a faster connection.")
            return False
    if p.returncode:
        print("  That did not work. The reason stands at the end of kit/my-work/install-log.txt. Is this computer online? Is there space on the disk?")
        tell("step_failed", "1.1", "network" if "ENOTFOUND" in text(log) or "ETIMEDOUT" in text(log) else "other")
    return p.returncode == 0


def page(path, data=None, cookie=""):
    """(status, text) of one page of the site on this computer."""
    q = urllib.request.Request(server["url"] + path, data=None if data is None else json.dumps(data).encode(),
                               headers={"content-type": "application/json", "origin": server["url"], "cookie": cookie})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q, timeout=120) as a:
            return a.status, a.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except OSError:
        return 0, ""


def stop():
    p, server["run"] = server["run"], None
    if p and p.poll() is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, creationflags=NOWIN)
        else:
            os.killpg(p.pid, signal.SIGTERM)
        try:
            p.wait(20)
        except subprocess.TimeoutExpired:
            pass


def start(data="site-data"):
    """Starts the site, or keeps it when it runs already with the same visitors. True when its first page answers."""
    if server["run"] and server["run"].poll() is None and server["data"] == data:
        return True
    stop()
    if not node():
        print(f"  The site needs Node.js {NODE[0]}.{NODE[1]} or newer (free, no account): https://nodejs.org . Install it, close this window and start again.\n"
              "  Until then you see pictures of the same pages. Every step works with them.")
        return False
    MINE.mkdir(exist_ok=True)
    if not packages():
        return False
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = {k: v for k, v in os.environ.items() if k != "NODE_ENV"}
    # empty, not left out: a file .env in the folder of the site (from Part 5) must not connect this copy to the online database
    env.update(DATABASE_URL="", MENU_PID=str(os.getpid()), NEXT_TELEMETRY_DISABLED="1", LOCAL_DATA=str(MINE / data), SITE_URL=f"http://127.0.0.1:{port}")
    log = (MINE / "site-log.txt").open("w", encoding="utf-8")
    server["run"] = subprocess.Popen([node(), str(SITE / "node_modules/next/dist/bin/next"), "dev", "-H", "127.0.0.1", "-p", str(port)], cwd=SITE, env=env, stdin=subprocess.DEVNULL,
                                     stdout=log, stderr=subprocess.STDOUT, **({"creationflags": NOWIN} if os.name == "nt" else {"start_new_session": True}))
    server.update(url=f"http://127.0.0.1:{port}", data=data)
    print("  The site is starting. The first time takes up to two minutes...")
    for _ in range(180):
        if server["run"].poll() is not None:
            break
        if page("/")[0] == 200:
            return True
        time.sleep(1)
    print("  The site did not start. The reason stands at the end of kit/my-work/site-log.txt. You go on with pictures of the same pages.")
    tell("step_failed", "1.1", "other")
    stop()
    return False


def look(path):
    url = server["url"] + path
    if not os.environ.get("HACKATHON_NO_BROWSER"):
        try:
            webbrowser.open(url)
        except OSError:
            pass
    print(f"  In your browser: {url}")


def picture(*names):
    show(*(KIT / "recorded" / n for n in names))


def ada():
    """Ada's answers, read from ada.txt."""
    return {f"i{m[1]}": int(m[2]) for m in re.finditer(r"^ *(\d+)  .* ([1-5])$", text(KIT / "ada.txt"), re.M)}


PEOPLE = {"Ada": 30, "Chen": 41, "Dana": 25, "Eli": 36, "Fay": 33}          # the scores that the menu gives to the invented visitors of Part 3
BEN = 19


def answers_for(score):
    """Answers that give this score with the repaired questionnaire: everybody else in Part 3 is invented, so the menu makes them up."""
    left, out = score - 12, {}
    for i in read_json(ROOT / "answers/scale.json")["items"]:
        x = min(4, left)
        left -= x
        out[i["id"]] = 5 - x if i["reverse"] else 1 + x
    return out


def read_json(f):
    return json.loads(f.read_text(encoding="utf-8"))


def points(answers):
    """The score under the rule that the site uses now."""
    return sum(6 - answers[i["id"]] if i["reverse"] else answers[i["id"]] for i in read_json(SITE / "scale.json")["items"])


def enter(people):
    """Gives the site the answers of invented visitors. After a repair it needs a moment to read its files again, so we look at the scores it worked out."""
    wanted = [points(a) for a in people.values()]
    for _ in range(30):
        status, t = page("/api/local/visitors", [{"name": n, "answers": a} for n, a in people.items()])
        try:
            if status == 200 and json.loads(t)["scores"] == wanted:
                return True
        except (ValueError, KeyError):
            pass
        time.sleep(1)
    print("  The answers could not be entered. Choose this step again, or go on with the pictures in kit/recorded.")
    return False


# ---- Part 1 -------------------------------------------------------------------------------------------------------
def s11():
    print("  Ada is invented, and so are her answers. Nobody has to enter answers of their own. This page is a lesson, not a help:\n"
          "  if you have a hard time yourself, leave it aside and talk to somebody you trust.")
    show(KIT / "MY-NOTES.txt")
    print("  First your guesses, in MY-NOTES.txt under 1.1.")
    ask("Press Enter when your guesses are saved:")
    show(KIT / "ada.txt")
    live = start()
    if live:
        look("/")
        print("  Type the name Ada, press Continue, tick the box, and give Ada's answers from ada.txt. Then read her profile as if you were Ada.")
    else:
        picture("ada-draft.png")
        print("  The picture shows the page that Ada sees.")
    ask("Press Enter when you have read the profile:")
    a = number("Which score does the page give Ada?", 60)
    state["counts"]["page"] = a
    if a != 26:
        print("  With Ada's answers the page gives another number. Read the big number again" + (", and compare the table on the page with ada.txt. Retake the questionnaire lets you answer again." if live else "."))
        return later("The next step needs the same answers.")
    return True


def s12():
    show(KIT / "source/facts.txt", KIT / "ada.txt")
    print("  Work out Ada's score with the rule under Scoring in facts.txt. Paper or a calculator, no AI.")
    while True:
        a = number("Your sum:", 60)
        if a == 30:
            break
        print("  That is the number of the page. Look at each answer again: which ones does the rule turn around?" if a == 26 else
              "  We get another sum. Turn around the answers to 1, 4, 8, 9, 11 and 12 (1 counts as 5, 2 as 4, 4 as 2), leave the others, then add all 12.")
        if not yes("Try again?"):
            good = {i["id"]: i["reverse"] for i in read_json(ROOT / "answers/scale.json")["items"]}
            print("  The sum: " + " + ".join(str(6 - a if good[i] else a) for i, a in ada().items()) + " = 30.")
            return later("Compare it with yours, and choose this step again.")
    state["counts"]["hand"] = 30
    print("  Yes, 30. The page says 26, so the page is wrong. On the page, look at the table of Ada's answers: which statement does it count in another way than you?")
    print("  And look at the ranges: 26 and 30 do not lie in the same one. Ada read a text that is not hers.")
    return True


# ---- Part 2 -------------------------------------------------------------------------------------------------------
FAULTS = [("one statement is not turned around, so scores are wrong", "statement 8"),
          ("the standard deviation is not the one of the paper", "3.77 instead of 7.33"),
          ("a low score is called a sign of depression, with advice to see a doctor", "no source says so"),
          ("a comparison with most people in the world", "the sample is 415 students in Texas"),
          ("a source with the wrong DOI", "10.1002/cpp.720 is another article"),
          ("one score has no range", "44")]


def s21():
    show(KIT / "source/facts.txt", SITE / "scale.json", SITE / "insights.json")
    if server["run"]:
        look("/about")
    print("  Six faults are planted in scale.json and insights.json; you know one already. Ten minutes, no AI: compare the two files, line by line, with facts.txt.\n"
          "  Write every fault into MY-NOTES.txt under 2.1.")
    show(KIT / "MY-NOTES.txt")
    ask("Press Enter when your list is saved:")
    return True


def run_checks(folder=SITE):
    """The same checks as npm run check-sources. '' when Node.js is missing."""
    if not node():
        return ""
    p = subprocess.run([node(), str(SITE / "scripts/check-scale.mjs"), "--sources"], cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180, creationflags=NOWIN)
    return (p.stdout + p.stderr).strip()


def s22():
    out = run_checks()
    if not out or "could not reach Crossref" in out:
        print("  The checks need Node.js and the internet. This is what they said on our computer:\n" if not out else "  Crossref, the list of articles, does not answer. This is what it said on our computer:\n")
        out = text(KIT / "recorded/checks.txt")
    write("checks.txt", out)
    print("\n".join("    " + x for x in out.splitlines()))
    print("\n  Which of your faults did the checks see? Which did they let pass, and why? It is also saved in kit/my-work/checks.txt.")
    return True


REVIEW = ("Read scale.json, insights.json and facts.txt. The first two files make a web page that tells a visitor what a questionnaire score means. facts.txt says what the sources say. "
          "Find every place in scale.json and insights.json that is wrong, or that the sources do not support. Write them into the file review.txt, one per line: the place, what stands there, "
          "what the sources say. Write only what you can show with facts.txt. Change no other file.")


def s23():
    give = [(SITE / "scale.json", "scale.json"), (SITE / "insights.json", "insights.json"), (KIT / "source/facts.txt", "facts.txt")]
    d, m = one("2.3", give, REVIEW, ["review.txt"]) if ready() else (None, "")
    if d:
        write("ai-review.txt", text(d / "review.txt"))
        shutil.rmtree(d, ignore_errors=True)
        state["from"]["ai-review.txt"] = m
    else:
        no_ai("2.3", "You go on without your own AI." if ready() else "This menu found no OpenCode program, so it cannot send the request.")
        write("ai-review.txt", text(KIT / "recorded/review-A.txt"))
        state["from"]["ai-review.txt"] = "recorded"
    show(MINE / "ai-review.txt")
    print("  Do not believe it yet. Step 2.4 compares it with the six planted faults.")
    return True


def s24():
    if not text(MINE / "ai-review.txt"):
        return later("There is no answer of an AI yet: step 2.3 gets one.")
    show(MINE / "ai-review.txt", KIT / "MY-NOTES.txt")
    print("  The six planted faults. For each: did you find it, did the automatic checks, did the AI?")
    got = {"you": 0, "checks": 2, "ai": 0}
    for i, (what, where) in enumerate(FAULTS, 1):
        print(f"\n  {i}. {what} ({where}){'  - the checks saw this one' if i > 4 else ''}")
        got["you"] += yes("Did you find it?")
        got["ai"] += yes("Did the AI find it?")
    got["false"] = number("How many things did the AI call wrong that are right? Look each one up in facts.txt:")
    state["counts"]["faults"] = got
    print(f"\n  Found, of 6: you {got['you']}, the automatic checks 2, the AI {got['ai']} (and {got['false']} false alarm(s)).")
    print("  The checks compare form: does an article with this title exist, does every score have a range. They cannot see that a number or a sentence is not what the source says.")
    return True


REPAIR = ("Read scale.json, insights.json and facts.txt. Repair scale.json and insights.json so that every number, source and sentence agrees with facts.txt. Change only what is wrong, keep both files valid JSON, "
          "and do not invent a source. Then write into report.txt, one line per change: what you changed, and what in facts.txt shows it.")


def faults_left(scale, insights):
    """Which of the six planted faults are still there. Meaning is not judged here, only the planted words and numbers."""
    claim = lambda s: re.search(r"\b(signs?|symptoms?) of\b|see (a|your) doctor|\bdepress", s) and not re.search(r"\b(not|no|never|nor)\b|n.t\b", s)   # noqa: E731
    try:
        good, s, b = read_json(ROOT / "answers/scale.json"), read_json(scale), read_json(insights)["bands"]
        words = " ".join(str(x.get("text", "")) for x in b).lower()
        limits = [sorted((x["from"], x["to"]) for x in y) for y in (b, read_json(ROOT / "answers/insights.json")["bands"])]
        return [n for n, bad in ((1, {i["id"]: i["reverse"] for i in s["items"]} != {i["id"]: i["reverse"] for i in good["items"]}), (2, s["norms"][0]["sd"] != 7.33),
                                 (3, any(claim(x) for x in re.split(r"[.!?;]", words))), (4, "in the world" in words),
                                 (5, "cpp.720" in json.dumps(b)), (6, limits[0] != limits[1])) if bad]
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None


def s25():
    files = ("scale.json", "insights.json")
    a = ask("  Who repairs it? [Enter] an AI, [m] I do, in the two files, [n] take the repaired files of the kit:").lower()[:1]
    old = fresh("before-repair")
    old.mkdir(parents=True)
    for f in files:
        shutil.copy(SITE / f, old / f)
    d = None
    if a == "m":
        show(*(SITE / f for f in files), KIT / "source/facts.txt")
        ask("Press Enter when both files are saved:")
    elif a != "n" and ready():
        give = [(SITE / f, f) for f in files] + [(KIT / "source/facts.txt", "facts.txt")]
        d, m = one("2.5", give, REPAIR, [*files, "report.txt"], good=lambda x: faults_left(x / "scale.json", x / "insights.json") is not None)
        if d:
            for f in files:
                shutil.copy(d / f, SITE / f)
            write("repair-report.txt", text(d / "report.txt"))
            shutil.rmtree(d, ignore_errors=True)
            show(MINE / "repair-report.txt")
    if a != "m" and not d:
        for f in files:
            shutil.copy(ROOT / "answers" / f, SITE / f)
        if a != "n":
            print("  No AI repaired the files." if ready() else "  This menu found no OpenCode program, so no AI can repair the files.")
        print("  The two files are now the corrected ones of the kit: we made them, with the sources beside us.")
    left = faults_left(*(SITE / f for f in files))
    if left is None:
        mine = fresh("cannot-be-read")
        mine.mkdir()
        for f in files:
            shutil.copy(SITE / f, mine / f)
            shutil.copy(old / f, SITE / f)
        print(f"  One of the two files cannot be read any more, perhaps because a comma or a bracket is missing. The page has its files of before again.\n  What you changed is kept in kit/my-work/{mine.name}: an AI can find the missing sign. Then copy the two files back into kit/site.")
        return False
    state["counts"]["repaired"] = 6 - len(left)
    print(f"  Of the six planted faults, {6 - len(left)} are gone." + (f" Still there: number {', '.join(map(str, left))} of the list in step 2.4." if left else ""))
    print(f"  Did the repair also change something that was right? Compare with the files before it: kit/my-work/{old.name}.")
    if start() and enter({"Ada": ada()}):
        print("  The scoring rule changed, so the site asks for answers again. The menu has entered Ada's for you.")
        look("/me")
    else:
        picture("ada-repaired.png")
    if 1 in left:
        return later("Ada's score is still wrong. Repair statement 8, and choose this step again.")
    if read_json(SITE / "scale.json").get("verified"):
        print("  The notice at the top that the page is a draft is gone too: these files say that somebody has compared them with the sources. For the kit's files that is so. In a page of your own, switch it off only after you have done it.")
    print("  Ada now has 30 points and another text. Read it as Ada: what would the first page have done to her?")
    return True


# ---- Part 3 -------------------------------------------------------------------------------------------------------
def averages(rule):
    """Starts the site with five invented visitors and the rule for averages. False without Node.js."""
    if not node():
        return start()                     # says what is missing; the pictures work without the repaired files
    f = SITE / "site.json"
    d = {**read_json(f), "averages": rule}
    stop()
    f.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
    left = faults_left(SITE / "scale.json", SITE / "insights.json")
    if left is None or 1 in left:
        print("  Part 3 needs the repaired questionnaire. Do step 2.5 first.")
        raise Back
    if not start(fresh("people").name):
        return False
    return enter({n: ada() if n == "Ada" else answers_for(s) for n, s in PEOPLE.items()})


def joins():
    enter({"Ben": answers_for(BEN)})


def s31():
    print("  Ada and four others have answered. The site shows an average only when at least 5 people took part, so that nobody can be worked out. Is that enough?")
    live = averages("every")
    if live:
        look("/me")
        print("  This is Ada's profile. (Does the page ask for a name? Type Ada, and choose My profile.) Find the average under Everyone on this site.")
    else:
        picture("five-people.png")
    ask("Press Enter when you have written it down:")
    if live:
        joins()
        print("  Now Ben has answered too. Reload the page.")
    else:
        picture("six-people.png")
    ask("Press Enter when you have the new average:")
    print("  How many points do all six have together, and how many did the first five have?")
    while number("Ben's score:", 60) != BEN:
        print("  Not yet. All six together have 6 x the new average. The first five have 5 x the old one. What is left is Ben.")
        if not yes("Try again?"):
            return later("The sum is worked out in answers/steps-key.docx.")
    state["counts"]["ben"] = BEN
    print(f"  Yes, {BEN}. Ben lies in the lowest range, and everybody who looked before and after knows it.")
    return True


def s32():
    print("  Now the site uses another rule: only the first 5, 10, 15 ... people count. Everything else is the same: five people, and then Ben.")
    print("  Before you look: what will the average do when Ben joins?")
    ask("Write your guess into MY-NOTES.txt under 3.2, and press Enter:")
    if averages("steps"):
        joins()
        look("/me")
        print("  This is Ada's profile. (Does the page ask for a name? Type Ada, and choose My profile.) Ben has answered already.")
    else:
        picture("steps-rule.png")
    ask("Press Enter when you have read the average:")
    print("  The average is the one of the first five. Ben counts when there are ten, together with four others. A published site made from this kit always works like this.")
    print("  An average that was shown once stays, also when somebody answers again or deletes their data. Otherwise that change would give a person away.")
    print("  What is still possible: whoever knows four of the five scores knows the fifth.")
    return True


# ---- Part 4 -------------------------------------------------------------------------------------------------------
def s41():
    c, f = state["counts"], state["counts"].get("faults", {})
    lines = ["Your results", f"Ada's score: the page said {c.get('page', '-')}, by hand {c.get('hand', '-')}.",
             f"Faults found, of 6: you {f.get('you', '-')}, the automatic checks {f.get('checks', '-')}, the AI {f.get('ai', '-')} ({f.get('false', '-')} false alarms; {state['from'].get('ai-review.txt', '-')}).",
             f"Faults gone after the repair: {c.get('repaired', '-')} of 6.", f"Ben's score, from two averages: {c.get('ben', '-')}."]
    write("MY-RESULTS.txt", "\n".join(lines))
    print("\n".join("  " + x for x in lines))
    show(KIT / "MY-NOTES.txt")
    ask("Write your rule into MY-NOTES.txt under 4.1, and press Enter:")
    print("  Do tasks/after.docx now, and compare with answers/tasks-key.docx. Do you want a site of your own? LEARN.docx, Part 5.")
    return True


def later(why):
    """Not done, but nothing went wrong: the learner decides."""
    print(f"  {why}\n  The step stays open. You can go on, and come back to it.")


DO = {"1.1": s11, "1.2": s12, "2.1": s21, "2.2": s22, "2.3": s23, "2.4": s24, "2.5": s25, "3.1": s31, "3.2": s32, "4.1": s41}


def do(step):
    state["tries"][step] = state["tries"].get(step, 0) + 1
    print(f"\n=== {step} {TITLES[step]} ===  (q goes back to the menu)")
    try:
        ok = DO[step]()
    except Back:
        print("  Back to the menu. The step stays open.")
        ok = None
    except OSError as e:
        print(f"  A file could not be read or written: {e}\n  If it is open in another program, close it. If it is missing, unpack the zip again. Then choose this step again.")
        tell("step_failed", step, "permission")
        ok = False
    if ok:
        if step not in state["done"]:
            if step in ("1.2", "2.5", "3.2"):
                tell("finish_line", step)
            if step == "4.1":
                tell("finished", step)
            state["done"].append(step)
    try:
        save()
    except OSError:
        print("  Your progress could not be saved. Move the folder to Documents and start again.")
    return ok


def menu():
    while True:
        print("\nResearch website: be sure before you tell people. Type the number of a step, or 0 to close.")
        nxt = next((k for k in TITLES if k not in state["done"]), "")
        for part, steps in STEPS:
            print(f"\n {part}")
            for k, t in steps:
                print(f"   {k}  {t}{'  (done)' if k in state['done'] else ''}")
        a = ask(f"\nStep{f' [Enter: {nxt}]' if nxt else ''}:", nxt, in_menu=True)
        if a.lower() in ("0", "q", ""):
            print("Closed. Your work is in kit/my-work, and the menu goes on from here next time.")
            return 0
        if a in DO:
            do(a)
        else:
            print("That is not one of the numbers.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    atexit.register(stop)                  # the site ends with the menu
    if len(sys.argv) == 3 and sys.argv[1] == "--do" and sys.argv[2] in DO:
        sys.exit(0 if do(sys.argv[2]) else 1)
    sys.exit(menu())
