"""The free AI models of the course: one list, checked, refreshed without a new release.

    python free_ai.py list                 the models a learner can choose, best first
    python free_ai.py next MODEL           another one, from a different service when there is one
    python free_ai.py refresh              look for a newer list in the course's public repository

The list is data, never instructions: one fixed address, a size limit, a strict pattern for names, and only services this file knows.
Anything else, or no internet, and the kit's own list is used.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
NEWER = "https://raw.githubusercontent.com/giladfeldman/ai-for-better-metascience/main/free-ai.json"
MAX_BYTES = 40_000
# services a kit may point to, and the only host where a learner is sent to make a free key. Never one that needs a card.
HOSTS = {"openrouter": "openrouter.ai", "groq": "console.groq.com", "google": "aistudio.google.com", "nvidia": "build.nvidia.com",
         "zai": "z.ai", "cloudflare-workers-ai": "dash.cloudflare.com", "sambanova": "cloud.sambanova.ai",
         "cohere": "dashboard.cohere.com", "cerebras": "cloud.cerebras.ai", "mistral": "console.mistral.ai"}
SIGNUP = {"email": "an e-mail address", "google": "a Google account", "email+phone": "an e-mail address and a phone number"}
OPENCODE = re.compile(r"[a-z0-9][a-z0-9._-]{0,60}-free")
NAME = re.compile(r"@?[A-Za-z0-9][\w./:-]{0,79}")
PLAIN = re.compile(r"[^<>{}\x00-\x1f]{1,300}")


def problems(d):
    """Why a list cannot be used. Empty = fine."""
    bad = []
    if not isinstance(d, dict) or not isinstance(d.get("version"), int) or d["version"] < 1:
        return ["not a list with a version number"]
    if d["version"] > 100_000:
        bad.append("the version number is not credible")
    if not isinstance(d.get("tested", {}), dict):
        return ["tested is not a table"]
    for key in ("opencode_free", "opencode_free_withdrawn", "opencode_free_eu_unavailable"):
        v = d.get(key, [])
        if not isinstance(v, list) or not all(isinstance(m, str) and OPENCODE.fullmatch(m) for m in v):
            return [f"{key} is not a list of OpenCode model names that end in -free"]
    if not set(d.get("opencode_free", [])) - set(d.get("opencode_free_withdrawn", [])) - set(d.get("opencode_free_eu_unavailable", [])):
        bad.append("no free model is left")
    if not isinstance(d.get("providers"), list):
        return bad + ["providers is not a list"]
    for p in d["providers"]:
        if not isinstance(p, dict) or p.get("id") not in HOSTS:
            bad.append(f"unknown service: {str(p)[:40]}")
            continue
        i = p["id"]
        if "card" in str(p.get("signup", "")).lower():
            bad.append(f"{i}: needs a card")
        try:
            u = urlsplit(str(p.get("key_page", "")))
            good = u.scheme == "https" and u.hostname == HOSTS[i] and u.port is None and not u.username and not u.password
        except ValueError:
            good = False
        if not good:
            bad.append(f"{i}: the page for the key is not on {HOSTS[i]}")
        if not isinstance(p.get("name"), str) or not PLAIN.fullmatch(p["name"]) or not PLAIN.fullmatch(str(p.get("note", "-")) or "-"):
            bad.append(f"{i}: the name or note is not plain text")
        m = p.get("free_models", [])
        if not isinstance(m, list) or not all(isinstance(x, str) and NAME.fullmatch(x) for x in m) or not m:
            bad.append(f"{i}: free_models is not a list of model names")
        elif i == "openrouter" and not all(x.endswith(":free") for x in m):
            bad.append("openrouter: only models that end in :free")
    if re.search(r"claude|anthropic", json.dumps(d), re.I):
        bad.append("names a paid service")
    return bad


def _read(f):
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        return d if not problems(d) else None
    except (OSError, ValueError, AttributeError, TypeError):
        return None


def cache():
    return Path(os.environ.get("HACKATHON_FREE_AI_CACHE") or Path.home() / ".config" / "metascience" / "free-ai.json")


def own():
    return next((f for f in (HERE / "free-ai.json", HERE.parent / "free-ai.json") if f.is_file()), HERE / "free-ai.json")


def load():
    """The newer of the kit's own list and the refreshed one."""
    a, b = _read(own()), _read(cache())
    if a is None and b is None:
        raise SystemExit("free-ai.json is damaged: unpack the zip again")
    return b if a is None or (b and b["version"] > a["version"]) else a


def refresh(timeout=4, opener=None):
    """True when a newer, valid list was saved. Never raises."""
    try:
        q = urllib.request.Request(NEWER, headers={"User-Agent": "hackathon-kit"})
        with (opener or urllib.request.urlopen)(q, timeout=timeout) as r:
            raw = r.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            return False
        d = json.loads(raw.decode("utf-8"))
        mine, saved = _read(own()), _read(cache())
        if problems(d) or d == saved or (not saved and mine and d["version"] <= mine["version"]):
            return False                     # what is saved always follows the public list, also back to a lower number
        cache().parent.mkdir(parents=True, exist_ok=True)
        cache().write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        return True
    except (Exception, SystemExit):
        return False


def models(d=None):
    """[(service, model)], OpenCode's own free models first."""
    d = d or load()
    ok = d.get("tested")                     # only models that have done one real step in OpenCode (scripts/test_free_ai.py)
    gone = {*d.get("opencode_free_withdrawn", []), *d.get("opencode_free_eu_unavailable", [])}
    return [("opencode", m) for m in d["opencode_free"] if m not in gone and (ok is None or f"opencode/{m}" in ok)] + [
        (p["id"], m) for p in d["providers"] for m in p.get("free_models", []) if ok is None or f"{p['id']}/{m}" in ok]


def connected():
    """The services OpenCode is signed in to on this computer (their names only), and OpenCode itself, which needs no key."""
    base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    try:
        d = json.loads((Path(base) / "opencode" / "auth.json").read_text(encoding="utf-8"))
        return {"opencode", *(k for k in d if k in HOSTS)}
    except (OSError, ValueError, TypeError):
        return {"opencode"}


def next_model(current, d=None, have=None, tried=()):
    """Another service first: when one free service is used up, all its models usually are. have = only these services."""
    ms = [m for m in models(d) if (have is None or m[0] in have) and "/".join(m) not in {*tried, current}]
    service = current.partition("/")[0]
    return next((m for m in ms if m[0] != service), ms[0] if ms else None)


def key_page(d=None, have=()):
    """The first service without a key here that has a model for us: (name, page), for "make a free key"."""
    d = d or load()
    useful = {s for s, _ in models(d)}
    return next(((p["name"], p["key_page"]) for p in d["providers"] if p["id"] not in have and p["id"] in useful), None)


def main(a):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if a[:1] == ["list"]:
        d = load()
        print(f"Free models, list {d['version']}. Never enter a bank card for any of them.")
        for s, m in models(d):
            print(f"  {s}/{m}")
        for p in (p for p in d["providers"] if any(s == p["id"] for s, _ in models(d))):
            print(f"  {p['name']}: free key at {p['key_page']} (it asks for: {SIGNUP.get(p.get('signup'), 'an account')})")
    elif a[:1] == ["next"] and len(a) == 2:
        n = next_model(a[1])
        print("/".join(n) if n else "no other free model is on the list; use the way without the AI")
    elif a[:1] == ["refresh"]:
        print("a newer list was saved" if refresh() else "no newer list; the present one stays")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
