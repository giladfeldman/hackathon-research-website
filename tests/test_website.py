"""The kit's own tests: the answers in the key are right, the whole menu works with and without an AI and Node.js, and every number in the texts comes from the files.
To test the zip that people download: unpack it and set HACKATHON_ROOT to the unpacked folder."""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
TRY = Path(os.environ.get("HACKATHON_ROOT") or ROOT)
NOWIN = 0x08000000 if os.name == "nt" else 0
ON_GITHUB = bool(os.environ.get("GITHUB_ACTIONS"))
AVERAGE = sum((30, 41, 25, 36, 33)) / 5


def read(f, root=ROOT):
    return (root / f).read_text(encoding="utf-8")


def data(f):
    return json.loads(read(f))


def module(f):
    spec = importlib.util.spec_from_file_location(Path(f).stem + "_t", ROOT / f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


menu = module("kit/menu.py")


def points(scale, answers):
    return sum(6 - answers[i["id"]] if i["reverse"] else answers[i["id"]] for i in scale["items"])


# A stand-in for an AI: it reports one fault, and repairs all but the wrong DOI.
STAND_IN = '''
import json, os, sys
from pathlib import Path
m, prompt = sys.argv[sys.argv.index("-m") + 1], sys.argv[-1]
with open(os.environ["SEEN"], "a", encoding="utf-8") as f: f.write(m + " | " + ",".join(sorted(p.name for p in Path(".").iterdir())) + "\\n")
if os.environ.get("AI_LIMIT"): sys.exit("429 too many requests, the free limit is reached")
if "review.txt" in prompt: Path("review.txt").write_text("The standard deviation is 7.33.")
else:
    if os.environ.get("BROKEN"): Path("scale.json").write_text("{")
    else:
        for n in ("scale.json", "insights.json"):
            t = (Path(os.environ["GOOD"]) / n).read_text(encoding="utf-8")
            Path(n).write_text(t.replace("10.1002/cpp.702", "10.1002/cpp.720", 2) if n == "insights.json" else t, encoding="utf-8")
    Path("report.txt").write_text("All repaired.")
'''


class Kit:
    def __init__(self):
        self.top = Path(tempfile.mkdtemp(prefix="website-test-")).resolve()
        self.d = self.top / "kit with space ü"
        shutil.copytree(TRY, self.d, ignore=shutil.ignore_patterns(".git", "dist", "tmp", "__pycache__", "*.docx", "*.pptx", "my-work", "node_modules", ".next"))
        for f in ("scale.json", "insights.json"):       # the folder may be one in which somebody already did step 2.5
            self.assert_start(f)
        (self.top / "ai.py").write_text(STAND_IN, encoding="utf-8")
        self.seen = self.top / "seen.txt"

    def assert_start(self, f):
        assert menu.faults_left(self.d / "kit/site/scale.json", self.d / "kit/site/insights.json") == [1, 2, 3, 4, 5, 6], f"{f}: the six planted faults are not all there"

    def go(self, answers, *args, ai=False, **env):
        f = self.top / "answers.txt"
        f.write_text("\n".join(answers), encoding="utf-8")
        e = {**os.environ, "HACKATHON_ANSWERS": str(f), "HACKATHON_NO_BROWSER": "1", "HACKATHON_SHARE": "off", "PYTHONIOENCODING": "utf-8", "SEEN": str(self.seen), "XDG_DATA_HOME": str(self.top / "data"), "GOOD": str(ROOT / "answers"),
             "HACKATHON_NODE": "no-such-program", "HACKATHON_OPENCODE": f"{sys.executable}|{self.top / 'ai.py'}" if ai else "", **env}
        if not ai:
            e.update(PATH="", HOME=str(self.top), USERPROFILE=str(self.top))
        p = subprocess.run([sys.executable, str(self.d / "kit/menu.py"), *args], cwd=self.top, env=e, capture_output=True, text=True, encoding="utf-8", timeout=600, creationflags=NOWIN)
        assert p.returncode in (0, 1) and "Traceback" not in p.stderr, p.stdout + p.stderr
        return p.stdout

    def mine(self, f):
        return (self.d / "kit/my-work" / f).read_text(encoding="utf-8")

    def left(self):
        return menu.faults_left(self.d / "kit/site/scale.json", self.d / "kit/site/insights.json")


ALONE = ["1.1", "", "", "26", "1.2", "26", "y", "30", "2.1", "", "2.2", "2.3", "2.4", *"yynynnnyyyny", "1", "2.5", "n", "3.1", "", "", "20", "y", "19", "3.2", "", "", "4.1", "", "0"]


class Route(unittest.TestCase):
    def test_the_whole_route_without_an_ai_and_without_node(self):
        k = Kit()
        before = {p.relative_to(k.d).as_posix(): p.read_bytes() for p in k.d.rglob("*") if p.is_file()}
        out = k.go(ALONE)
        self.assertIn("Closed.", out)
        self.assertEqual(out.count("(done)"), sum(range(1, 11)), "a step stayed open")
        for name in ("ada-draft", "ada-repaired", "five-people", "six-people", "steps-rule"):
            self.assertIn(f"(would open kit/recorded/{name}.png)", out)
        self.assertIn(read("kit/recorded/checks.txt").strip().splitlines()[0], out)
        self.assertEqual(k.mine("ai-review.txt"), read("kit/recorded/review-A.txt"))
        r = k.mine("MY-RESULTS.txt")
        for text in ("the page said 26, by hand 30.", "of 6: you 2, the automatic checks 2, the AI 5 (1 false alarms; recorded).", "after the repair: 6 of 6.", "from two averages: 19."):
            self.assertIn(text, r)
        after = {p.relative_to(k.d).as_posix(): p.read_bytes() for p in k.d.rglob("*") if p.is_file() and "my-work" not in p.parts and "__pycache__" not in p.parts}
        self.assertEqual({f for f in before if before[f] != after.get(f)} | (set(after) - set(before)), {"kit/site/scale.json", "kit/site/insights.json"})
        self.assertEqual(k.left(), [])
        self.assertTrue((k.d / "kit/my-work/before-repair/scale.json").is_file())

    def test_the_ai_steps_with_a_stand_in(self):
        k = Kit()
        out = k.go(["2.3", "", "2.5", "", "0"], ai=True)
        self.assertIn("The standard deviation is 7.33.", k.mine("ai-review.txt"))
        self.assertEqual(k.left(), [5])
        self.assertIn("5 are gone. Still there: number 5", out)
        self.assertEqual({x.split(" | ")[1] for x in k.seen.read_text(encoding="utf-8").splitlines()}, {"facts.txt,insights.json,opencode.json,scale.json"}, "the AI sees more than it should")

    def test_an_ai_that_fails(self):
        k = Kit()
        out = k.go(["2.3", "", "n", "0"], ai=True, AI_LIMIT="1")
        self.assertIn("its free limit is reached for now", out)
        self.assertEqual(k.mine("ai-review.txt"), read("kit/recorded/review-A.txt"))
        out = k.go(["2.5", "", "", "n", "0"], ai=True, BROKEN="1")
        self.assertIn("did not write the file it was asked for", out)
        self.assertEqual(k.left(), [])

    def test_a_broken_file_of_the_learner_is_kept(self):
        k = Kit()
        f = k.d / "kit/site/scale.json"
        good = f.read_text(encoding="utf-8")
        f.write_text(good.replace('"reverse": true', '"reverse": true,,', 1), encoding="utf-8")
        out = k.go(["2.5", "m", "", "0"])
        self.assertIn("cannot be read any more", out)
        self.assertIn(",,", k.mine("cannot-be-read/scale.json"))

    def test_steps_in_any_order_and_strange_input(self):
        k = Kit()
        out = k.go(["2.4", "9", "1.1", "", "", "many", "30", "1.2", "31", "perhaps", "n", "1.1", "q", "4.1", "", "0"])
        for text in ("step 2.3 gets one", "That is not one of the numbers", "Please type a whole number", "the page gives another number", "We get another sum", "Please type y or n.", "Back to the menu"):
            self.assertIn(text, out)


class Answers(unittest.TestCase):
    def setUp(self):
        self.draft, self.good, self.ada = data("kit/site/scale.json"), data("answers/scale.json"), menu.ada()

    def test_ada(self):
        self.assertEqual(len(self.ada), 12)
        self.assertEqual((points(self.draft, self.ada), points(self.good, self.ada)), (26, 30))
        for i in self.good["items"]:
            a, n = self.ada[i["id"]], i["id"][1:]
            self.assertIn(i["text"] + " ", read("kit/ada.txt"))
            self.assertRegex(read("answers/steps-key.md"), rf"\| {n} \| {a} \| \**{'yes' if i['reverse'] else 'no'}\** \| \**{6 - a if i['reverse'] else a}\** \|")

    def test_ben_and_the_others(self):
        for name, s in {**menu.PEOPLE, "Ben": menu.BEN}.items():
            self.assertEqual(points(self.good, menu.answers_for(s)), s, name)
        self.assertEqual(points(self.good, self.ada), menu.PEOPLE["Ada"])
        six = round((5 * AVERAGE + menu.BEN) / 6, 2)
        self.assertEqual((AVERAGE, six, round(6 * six - 5 * AVERAGE)), (33, 30.67, menu.BEN))
        self.assertIn("6 x 30.67 - 5 x 33 = 184.02 - 165 = 19.02", read("answers/steps-key.md"))

    def test_the_planted_faults_and_the_repair(self):
        f = [ROOT / x for x in ("kit/site/scale.json", "kit/site/insights.json", "answers/scale.json", "answers/insights.json")]
        self.assertEqual((menu.faults_left(f[0], f[1]), menu.faults_left(f[2], f[3])), ([1, 2, 3, 4, 5, 6], []))
        self.assertEqual(data("answers/scale.json"), data("kit/site/scales/scssf/scale.json"))
        self.assertEqual(data("answers/insights.json"), data("kit/site/scales/scssf/insights.json"))
        different = {k for k in self.good if self.good[k] != self.draft.get(k)} - {"verified"}
        self.assertEqual(different, {"items", "norms"}, "a fault that the key does not name")
        changed = [i["id"] for i, j in zip(self.good["items"], self.draft["items"]) if i != j]
        self.assertEqual(changed, ["i8"])

    def test_a_bad_repair_is_not_called_good(self):
        good = data("answers/insights.json")
        d = Path(tempfile.mkdtemp(prefix="website-test-"))

        def left(change):
            b = json.loads(json.dumps(good))
            change(b["bands"])
            (d / "i.json").write_text(json.dumps(b), encoding="utf-8")
            return menu.faults_left(ROOT / "answers/scale.json", d / "i.json")

        def says(s):
            return lambda b: b[0].update(text=s)
        for s in ("This is not a sign of illness. People who score this low should see a doctor.", "A score here is a sign of depression.", "People here are often depressed.", "Low scores are symptoms of an illness."):
            self.assertEqual(left(says(s)), [3], s)
        for s in ("This is not a sign of illness, and no reason to see a doctor.", "People here report less kindness to themselves."):
            self.assertEqual(left(says(s)), [], s)

        def other_ranges(b):
            b[1]["to"], b[2]["from"] = 44, 45
        self.assertEqual(left(other_ranges), [6])
        shutil.rmtree(d)

    def test_the_sources_as_the_kit_tells_them(self):
        facts = " ".join(read("kit/source/facts.txt").split())
        n = self.good["norms"][0]
        for text in (f"{n['n']} students", f"{n['mean']:.2f}, with a standard deviation of {n['sd']}", "1, 4, 8, 9, 11 and 12", self.good["source"]["doi"]):
            self.assertIn(text, facts)
        self.assertEqual([i["id"] for i in self.good["items"] if i["reverse"]], [f"i{x}" for x in (1, 4, 8, 9, 11, 12)])
        low, high = n["mean"] - n["sd"], n["mean"] + n["sd"]
        for b in data("answers/insights.json")["bands"]:
            for s in range(b["from"], b["to"] + 1):
                self.assertEqual(b["from"], 12 if s < low else 44 if s > high else 29)

    def test_the_two_short_tasks(self):
        """Every sum is worked out from the numbers in the task itself."""
        key = read("answers/tasks-key.md")
        for f in ("tasks/before.md", "tasks/after.md"):
            t = read(f)
            n, r = int(re.search(r"has (\d+) statements", t)[1]), len(re.search(r"Statements (\d+) and (\d+) say the opposite", t).groups())
            a, said = (int(x) for x in re.search(r"You answered (\d) to every statement. Your score is (\d+)", t).groups())
            self.assertEqual(said, n * a)
            self.assertIn(f"{(n - r) * a} + {r * (6 - a)} = **{(n - r) * a + r * (6 - a)}**", key)
            mean, sd = (float(x) for x in re.search(r"average of ([\d.]+), with a standard deviation of ([\d.]+\d)", t).groups())
            score, side = re.search(r"score of (\d+) is more than one standard deviation (above|below)", t).groups()
            edge = mean + sd if side == "above" else mean - sd
            self.assertIn(f"{mean} {'+' if side == 'above' else '-'} {sd} = {edge}, and {score} is {side} it", key)
            self.assertTrue(float(score) > edge if side == "above" else float(score) < edge)
            people, old, new = (float(x) for x in re.search(r"With (\d) people it was ([\d.]+)\. Then \w+ joined, and it was ([\d.]+)\.", t).groups())
            p = int(people)
            self.assertIn(f"{p + 1} x {new} - {p} x {old} = {(p + 1) * new:.0f} - {p * old:.0f} = **{(p + 1) * new - p * old:.0f}**", key)

    def test_no_answer_goes_to_the_ai(self):
        for t in (menu.REVIEW, menu.REPAIR, read("kit/site/scale.json"), read("kit/site/insights.json"), read("kit/source/facts.txt")):
            self.assertFalse(re.search(r"planted|\bsix\b|\bfaults?\b", t, re.I))


class Texts(unittest.TestCase):
    def test_the_lists_in_the_texts_match_the_menu(self):
        guide = read("LEARN.md")
        for n, title in menu.TITLES.items():
            self.assertIn(f"### Step {n}: {title}", guide)
        for part, _ in menu.STEPS:
            self.assertIn(f"## {part} (", guide)
        self.assertEqual(len(re.findall(r"^\| \d \| `(?:scale|insights)\.json`", read("answers/steps-key.md"), re.M)), len(menu.FAULTS))
        self.assertIn(f"> {menu.REVIEW}\n", guide)
        self.assertIn(f"> {menu.REPAIR}\n", guide)
        for f in re.findall(r"`(kit/[\w./-]+\.\w+)`", guide + read("answers/steps-key.md") + read("TEACH.md")):
            self.assertTrue("my-work" in f or (ROOT / f).exists(), f)

    def test_the_guide_does_not_tell_the_answers(self):
        for spoiler in ("7.33", "3.77", "depression", "statement 8", "cpp.720", "Texas", " 44", " 19", "30.67"):
            self.assertNotIn(spoiler, read("LEARN.md"))

    def test_nothing_is_left_open(self):
        for f in ("LEARN.md", "TEACH.md", "README.md", "slides/deck.yaml", "answers/steps-key.md", "answers/tasks-key.md"):
            self.assertNotIn("{{", read(f), f)

    def test_the_recorded_answer_says_what_the_key_says(self):
        """kit/recorded/verdicts.json was made by reading: for each planted fault the words that name it, or nothing."""
        key, v = read("answers/steps-key.md"), data("kit/recorded/verdicts.json")
        for f, x in v.items():
            self.assertEqual(len(x["found"]), len(menu.FAULTS))
            for words in filter(None, x["found"]):
                self.assertIn(words, read("kit/recorded/" + f), f)
            self.assertIn(f"`kit/recorded/{f}`: {sum(map(bool, x['found']))} of 6, {x['false_alarms']} false alarms", key)

    def test_the_lesson_plan_adds_up_and_matches_the_slides(self):
        teach = read("TEACH.md")
        rows = [(int(a), int(b), c) for a, b, c in re.findall(r"^\| (\d+)-(\d+) \| slides? (\d+(?:-\d+)?)", teach, re.M)]
        times = [int(t) for t in re.findall(r"^    time: (\d+) min", read("slides/deck.yaml"), re.M)]
        at, slide = 0, 1
        for a, b, s in rows:
            first, last = (int(x) for x in (s.split("-") * 2)[:2])
            self.assertEqual((a, first, b - a), (at, slide, sum(times[first - 1:last])))
            at, slide = b, last + 1
        self.assertEqual((slide - 1, at), (len(times), 90))
        parts = [int(x) for x in re.findall(r"^## Part .*\((\d+) minutes\)", read("LEARN.md"), re.M)]
        self.assertEqual(len(parts), 4)
        self.assertLessEqual(abs(sum(parts) + 6 + 6 - 90), 12, "the times of the parts and the two tasks do not make about 90 minutes")


class Site(unittest.TestCase):
    """The site on this computer, in a real browser that nobody sees: WebKit (as in Safari) on a Mac, Chromium (as in Chrome and Edge) elsewhere."""

    def test_ada_ben_and_the_two_rules(self):
        engine = os.environ.get("HACKATHON_BROWSER") or ("webkit" if sys.platform == "darwin" else "chromium")
        if ON_GITHUB:
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
            subprocess.run([sys.executable, "-m", "playwright", "install", engine], check=True)
        if not menu.node() or not (ON_GITHUB or (TRY / "kit/site/node_modules").is_dir()):
            self.skipTest("NOT RUN: Node.js or the building blocks of the site are not on this computer (start step 1.1 once)")
        try:
            from playwright.sync_api import Error, sync_playwright
        except ImportError:
            self.skipTest("NOT RUN: the package playwright is not on this computer")
        spec = importlib.util.spec_from_file_location("menu_live", TRY / "kit/menu.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        m.MINE = Path(tempfile.mkdtemp(prefix="website-live-")).resolve()
        m.tell = lambda *a, **k: None
        keep = {f: (m.SITE / f).read_bytes() for f in ("scale.json", "insights.json", "site.json")}
        try:
            with sync_playwright() as p:
                b = getattr(p, engine).launch(headless=True)
                pg = b.new_page()
                pg.set_default_timeout(180000)

                def read_page():      # the frame of a page comes first, its text a moment later
                    pg.wait_for_function("(document.querySelector('main') || {innerText: ''}).innerText.trim().length > 200")
                    return pg.inner_text("main")

                def open_page(path):
                    for left in (3, 2, 1, 0):      # after a change of the files the page reloads by itself, sometimes at this very moment
                        try:
                            return pg.goto(m.server["url"] + path)
                        except Error as e:
                            if "interrupted by another navigation" not in str(e) or not left:
                                raise
                            pg.wait_for_load_state()

                def profile():
                    open_page("/me")
                    return read_page()

                self.assertEqual(m.faults_left(m.SITE / "scale.json", m.SITE / "insights.json"), [1, 2, 3, 4, 5, 6])
                self.assertTrue(m.start(), m.text(m.MINE / "site-log.txt")[-2000:] + m.text(m.MINE / "install-log.txt")[-2000:])
                pg.goto(m.server["url"])
                pg.fill("#visitor", "Ada")
                pg.click("text=Continue")
                pg.wait_for_url("**/take")
                for k, v in m.ada().items():
                    pg.locator("fieldset.item").nth(int(k[1:]) - 1).locator("label").nth(v - 1).click()
                pg.locator("label.consent").click()
                pg.click("text=See my profile")
                pg.wait_for_url("**/me")
                draft = read_page()
                for text in ("26\n", "a sign of depression", "SD 3.77"):
                    self.assertIn(text, draft)
                self.assertIn(m.server["url"] + "/join/", pg.content())
                answers = iter(["n"])            # step 2.5 itself, while the site runs: take the kit's files, and Ada gets 30
                m.ask = lambda *a, **k: next(answers)
                self.assertTrue(m.s25())
                now = profile()
                self.assertIn("30\n", now)
                self.assertNotIn("depression", now)

                def table(t):
                    return [int(x) for x in re.findall(r"you: (\d)", t)]
                self.assertEqual(table(now), list(m.ada().values()))
                for wanted, ben in (("Average 33 (n = 5)", False), ("Average 30.67 (n = 6)", True)):
                    if ben:
                        m.joins()
                    else:
                        self.assertTrue(m.averages("every"))
                    now = profile()
                    self.assertIn(wanted, now)
                    self.assertIn("30\n", now)
                    self.assertEqual(table(now), list(m.ada().values()))
                (m.SITE / ".env.local").write_text("DATABASE_URL=postgres://nobody@localhost/none\n", encoding="utf-8")      # as after Part 5: this copy must stay on this computer
                self.assertTrue(m.averages("steps"))
                m.joins()
                self.assertIn("Average 33 (n = 5; 1 more will count when there are 5 new ones)", profile())
                self.assertIn("An average stays as it", open_page("/privacy") and read_page())
                b.close()
        finally:
            m.stop()
            (m.SITE / ".env.local").unlink(missing_ok=True)
            for f, d in keep.items():
                (m.SITE / f).write_bytes(d)
        # a menu whose window was simply closed: the site must end by itself
        code = ("import importlib.util, os, sys; s = importlib.util.spec_from_file_location('m', sys.argv[1]); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); "
                "from pathlib import Path; m.MINE = Path(sys.argv[2]); ok = m.start(); print(m.server['url'] if ok else 'NO', flush=True); os._exit(0)")
        said = subprocess.run([sys.executable, "-c", code, str(TRY / "kit/menu.py"), str(m.MINE)], capture_output=True, text=True, encoding="utf-8", timeout=900, creationflags=NOWIN).stdout.split()
        self.assertTrue(said and said[-1].startswith("http"), said)
        m.server["url"] = said[-1]
        for _ in range(30):
            if m.page("/")[0] == 0:
                break
            time.sleep(1)
        else:
            self.fail("the site still runs although its menu is gone")
        out = subprocess.run([m.node(), "--test", "tests/*.test.mjs"], cwd=m.SITE, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900, creationflags=NOWIN)
        self.assertEqual(out.returncode, 0, out.stdout[-3000:])


if __name__ == "__main__":
    unittest.main()
