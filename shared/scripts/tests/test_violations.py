#!/usr/bin/env python3
"""Tests of `scripts/estack violations`. Needs python3 and git, nothing else.

  python3 scripts/tests/test_violations.py                 run every test
  python3 scripts/tests/test_violations.py test_x [...]    run only the tests named

Each test builds its own small home (a git repo whose checks are one-line shell scripts) in a temp
folder, with its own ESTACK_CACHE, and runs the `estack` that sits one folder up from this file.
Tests marked "already true" pin what the command did before it had a time limit.
"""
import concurrent.futures
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "estack")
HARD_TIMEOUT = 60  # seconds before a run of the script counts as hung
GONE_WITHIN = 5    # seconds a stopped run's processes have to disappear
AT_ONCE = 4        # tests run side by side; each has its own home and cache, and many only wait

RESULT = re.compile(r"^(KILLED|SURVIVED|BROKEN|NOT RUN|NO RESULT): (violations/\S+\.patch)")
TRIED = ("KILLED", "SURVIVED", "BROKEN")
COMPLETED = re.compile(r"^violations: (\d+) killed, (\d+) survived, (\d+) broken", re.M)

# Passes at once on the real code; takes a second to catch a patch.
SLOW_TO_FAIL = "grep -qx value=1 src/value.txt || { sleep 1; exit 1; }"

SETTINGS = "name=demo\nretries=3\nlimit=10\nburst=20\nmode=fast\n"


def patch_path(rid, name):
    return "violations/%s/%s.patch" % (rid, name)


def requirement(rid, checks, code=None, security=False, alone=(), inputs=None):
    """A valid requirement held by `checks` (names of files checks/<name>.sh). inputs: {check: patterns}."""
    entry = {
        "id": rid, "area": "Fixture", "name": "Fixture %s" % rid, "kind": "functional",
        "statement": "The fixture value %s is right" % rid, "options": [], "repos": ["app"],
        "prove_on": ["tests"], "status": {"tests": "tests_pass"}, "proof": {"tests": None},
        "enforced_by": [],
    }
    for c in checks:
        e = {"level": "test", "repo": "app", "path": "checks/%s.sh" % c, "name": "test_%s" % c,
             "run": "sh checks/%s.sh" % c}
        if c in alone:
            e["alone"] = True
        if c in (inputs or {}):
            e["inputs"] = inputs[c]
        entry["enforced_by"].append(e)
    if code:
        entry["code"] = {"app": code}
    if security:
        entry["security"] = True
    return entry


class Run:
    """What one run of the script printed, its exit code and how long it took."""

    def __init__(self, args, code, out, err, seconds):
        self.args, self.code, self.out, self.err, self.seconds = args, code, out, err, seconds
        self.lines = out.splitlines()
        self.results = [m.groups() for m in map(RESULT.match, self.lines) if m]

    def __str__(self):
        return "\n--- estack %s: exit %s after %.1f s\n%s%s---" % (
            " ".join(self.args), self.code, self.seconds, self.out, self.err)

    @property
    def everything(self):
        return self.out + self.err

    @property
    def last(self):
        filled = [line for line in self.lines if line.strip()]
        return filled[-1] if filled else ""

    def starting(self, prefix):
        return [line for line in self.lines if line.startswith(prefix)]

    def paths(self, *kinds):
        return sorted(p for k, p in self.results if k in kinds)

    def first_result(self):
        return next(i for i, line in enumerate(self.lines) if RESULT.match(line))

    def times(self):
        """The indented lines of the `Times:` block, or None when there is no block."""
        if "Times:" not in self.lines:
            return None
        block = []
        for line in self.lines[self.lines.index("Times:") + 1:]:
            if not line[:1].isspace():
                break
            block.append(line)
        return block

    def groups(self):
        """The groups of the duplicates report: [{"head", "keep": [...], "repeat": [...]}]."""
        found = []
        for line in self.lines:
            m = re.match(r"^\s+(keep|repeat)\s+(\S+)\s*$", line)
            if line.startswith("DUPLICATES: "):
                found.append({"head": line, "keep": [], "repeat": []})
            elif m and found:
                found[-1][m.group(1)].append(m.group(2))
        return found


class HomeCase(unittest.TestCase):
    """Builds a home in a temp folder and runs the script on it."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="estack-test-"))
        self.sleeps = []
        self.addCleanup(self.clean_up)
        self.home = os.path.join(self.tmp, "home")
        self.cache = os.path.join(self.tmp, "cache")
        self.ran_log = os.path.join(self.tmp, "ran.log")
        for d in (self.home, self.cache, os.path.join(self.tmp, "user"), os.path.join(self.tmp, "t")):
            os.mkdir(d)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "ESTACK_"))}
        self.env.update({
            "ESTACK_CACHE": self.cache, "HOME": os.path.join(self.tmp, "user"), "TMPDIR": os.path.join(self.tmp, "t"),
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
            "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid"})

    def clean_up(self):
        for seconds in self.sleeps:
            for pid in self.sleeping(seconds):
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass
        shutil.rmtree(self.tmp, ignore_errors=True)

    # ---------- the home ----------

    def git(self, *args, cwd=None):
        p = subprocess.run(["git"] + list(args), cwd=cwd or self.home, env=self.env, capture_output=True, text=True,
                           timeout=HARD_TIMEOUT)
        if p.returncode != 0:
            raise RuntimeError("fixture: git %s: %s" % (" ".join(args), p.stderr))
        return p.stdout

    def write(self, files, home=None):
        for path, text in files.items():
            full = os.path.join(home or self.home, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(text)

    def read(self, path):
        with open(os.path.join(self.home, path), encoding="utf-8") as f:
            return f.read()

    def commit(self, files=None, home=None):
        self.write(files or {}, home)
        self.git("add", "-A", cwd=home)
        self.git("commit", "-q", "-m", "fixture", cwd=home)

    def check(self, name, body):
        """The file of the check test_<name>. Every run of it adds its name to ran.log, outside the repo."""
        return {"checks/%s.sh" % name: "# test_%s\necho %s >> '%s'\n%s\n" % (name, name, self.ran_log, body)}

    def ran(self):
        """The names of the checks that ran, in order."""
        if not os.path.exists(self.ran_log):
            return []
        with open(self.ran_log, encoding="utf-8") as f:
            return f.read().split()

    def patch(self, rid, name, files):
        """Writes a violation patch with git diff: `files` are the broken versions."""
        real = {path: self.read(path) for path in files}
        self.write(files)
        diff = self.git("diff", "--", *files)
        self.write(real)
        if not diff:
            raise RuntimeError("fixture: %s changes nothing" % name)
        self.write({patch_path(rid, name): diff})

    def build(self, files, reqs, patches):
        """Commits a home on main. patches: {requirement id: {patch name: {path: broken text}}}."""
        self.git("init", "-q", "--template=", "--initial-branch=main")
        self.write(dict(files, **{
            "AGENTS.md": "# Fixture\n\n## Repos\n\n- `app`: `.`. The fixture app.\n",
            "requirements.json": json.dumps(reqs, indent=2) + "\n",
            "tasks.json": json.dumps({"next": 1, "tasks": []}) + "\n",
            "bugs.json": "[]\n"}))
        self.git("add", "-A")
        for rid, mine in patches.items():
            for name, broken in mine.items():
                self.patch(rid, name, broken)
        self.commit()

    # ---------- running ----------

    def start(self, command, *args, home=None):
        # Output goes to files, not pipes, so a process left behind can't keep this test waiting.
        out, err = tempfile.TemporaryFile("w+", dir=self.tmp), tempfile.TemporaryFile("w+", dir=self.tmp)
        self.addCleanup(out.close)
        self.addCleanup(err.close)
        args = (command,) + args
        p = subprocess.Popen([sys.executable, SCRIPT, "--home", home or self.home] + list(args),
                             env=self.env, cwd=self.tmp, stdin=subprocess.DEVNULL, stdout=out, stderr=err)
        p.args, p.out, p.err, p.began = args, out, err, time.monotonic()
        return p

    def finish(self, p, valid=True):
        try:
            p.wait(timeout=HARD_TIMEOUT)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
            self.fail("estack %s was still running after %d s" % (" ".join(p.args), HARD_TIMEOUT))
        seconds = time.monotonic() - p.began
        texts = []
        for f in (p.out, p.err):
            f.seek(0)
            texts.append(f.read())
        r = Run(p.args, p.returncode, texts[0], texts[1], seconds)
        if valid and "not run. Fix what `scripts/estack files` reports first" in r.everything:
            raise RuntimeError("fixture: the home is not valid%s" % r)
        return r

    def violations(self, *args, home=None):
        return self.finish(self.start("violations", *args, home=home))

    # ---------- processes ----------

    def long_sleep(self, least=40):
        """A duration no other process sleeps for, so the sleep can be found with ps."""
        seconds = "%d.%06d" % (random.SystemRandom().randrange(least, least + 3),
                               random.SystemRandom().randrange(10 ** 6))
        self.sleeps.append(seconds)
        return seconds

    def sleeping(self, seconds):
        """The live processes running `sleep <seconds>`."""
        out = subprocess.run(["ps", "-axo", "pid=,stat=,command="], capture_output=True, text=True, check=True,
                             timeout=HARD_TIMEOUT).stdout
        pids = []
        for line in out.splitlines():
            words = line.split()
            if len(words) == 4 and os.path.basename(words[2]) == "sleep" and words[3] == seconds \
                    and not words[1].startswith("Z"):
                pids.append(int(words[0]))
        return pids

    def wait_for_sleep(self, p, seconds):
        """Returns once a process of the run `p` runs `sleep <seconds>`."""
        until = time.monotonic() + 30
        while not self.sleeping(seconds):
            if p.poll() is not None or time.monotonic() > until:
                self.fail("the slow part never started%s" % self.finish(p))
            time.sleep(0.1)

    def end(self, p):
        """Ends the run with SIGTERM. Returns it and how long it took to go."""
        p.send_signal(signal.SIGTERM)
        sent = time.monotonic()
        r = self.finish(p)
        return r, time.monotonic() - sent

    def assert_gone(self, seconds, what, r):
        until = time.monotonic() + GONE_WITHIN
        while self.sleeping(seconds):
            if time.monotonic() > until:
                self.fail("%s is still running %d s after the run ended%s" % (what, GONE_WITHIN, r))
            time.sleep(0.2)

    # ---------- shared assertions ----------

    def assert_exit(self, r, code):
        self.assertEqual(r.code, code, "wrong exit code%s" % r)

    def assert_results(self, r, **expected):
        """The result lines are exactly these: killed=[...], survived=[...], broken=[...], not_run=[...]."""
        want = sorted((k.upper().replace("_", " "), p) for k, paths in expected.items() for p in paths)
        self.assertEqual(sorted(r.results), want, "wrong result lines%s" % r)

    def assert_usage_error(self, r):
        self.assertNotIn("unrecognized arguments", r.everything, "the option does not exist%s" % r)
        self.assert_exit(r, 2)
        self.assertTrue(r.everything.strip(), "refused without saying why%s" % r)
        self.assertEqual(self.ran(), [], "a check ran%s" % r)

    def assert_stopped(self, r, limit):
        self.assert_exit(r, 124)
        said = r.starting("STOPPED: ")
        self.assertEqual(len(said), 1, "expected one STOPPED: line%s" % r)
        self.assertRegex(said[0], r"\b%d ?s" % limit, "STOPPED: does not name the limit%s" % r)
        self.assertTrue(r.last.startswith("violations: STOPPED"), "the last line is not the stopped summary%s" % r)
        self.assertNotRegex(r.out, COMPLETED, "a stopped run printed the completed summary%s" % r)

    def assert_recorded(self, r, paths):
        """These patches' result lines, and no others, say the result was recorded earlier."""
        said = [RESULT.match(line).group(2) for line in r.lines if RESULT.match(line) and "recorded earlier" in line]
        self.assertEqual(sorted(said), sorted(paths), "wrong lines say `recorded earlier`%s" % r)

    def assert_summary(self, r, killed, survived=0, broken=0):
        self.assertRegex(r.last, r"^violations: %d killed, %d survived, %d broken \(" % (killed, survived, broken),
                         "wrong summary%s" % r)

    # ---------- homes several tests use ----------

    def one_value(self):
        """One requirement, app-01, with two patches its one quick check catches."""
        files = {"src/value.txt": "value=1\n"}
        files.update(self.check("value", "grep -qx value=1 src/value.txt"))
        self.build(files, [requirement("app-01", ["value"])], {"app-01": {
            "value-is-2": {"src/value.txt": "value=2\n"},
            "value-is-3": {"src/value.txt": "value=3\n"}}})
        return [patch_path("app-01", "value-is-2"), patch_path("app-01", "value-is-3")]

    def quick_then_slow(self, slow_body):
        """app-01: a-caught and b-caught (same line) are killed at once, c-missed survives; for d-slow and
        e-slow the second check runs `slow_body`. On the real code both checks pass at once."""
        files = {"src/value.txt": "value=1\n", "src/speed.txt": "speed=fast\n", "src/unwatched.txt": "colour=red\n"}
        files.update(self.check("value", "grep -qx value=1 src/value.txt"))
        files.update(self.check("speed", "if grep -q slow src/speed.txt; then\n%s\nfi" % slow_body))
        self.build(files, [requirement("app-01", ["value", "speed"])], {"app-01": {
            "a-caught": {"src/value.txt": "value=2\n"},
            "b-caught": {"src/value.txt": "value=3\n"},
            "c-missed": {"src/unwatched.txt": "colour=blue\n"},
            "d-slow": {"src/speed.txt": "speed=slow\n"},
            "e-slow": {"src/speed.txt": "speed=slower\n"}}})
        return {n[0]: patch_path("app-01", n) for n in ("a-caught", "b-caught", "c-missed", "d-slow", "e-slow")}

    def three_parts(self, security=()):
        """app-01, app-02 and app-03, each with its own code folder, check file and patches, on a branch
        `work` off main. Each src/<part>/notes.txt is code that no patch touches."""
        files, reqs, patches = {"README.txt": "about\n"}, [], {}
        for rid, part in (("app-01", "one"), ("app-02", "two"), ("app-03", "three")):
            files["src/%s/value.txt" % part] = "value=1\n"
            files["src/%s/notes.txt" % part] = "notes\n"
            files.update(self.check(part, "grep -qx value=1 src/%s/value.txt" % part))
            reqs.append(requirement(rid, [part], code=["src/%s/**" % part], security=rid in security))
            patches[rid] = {"first": {"src/%s/value.txt" % part: "value=2\n"}}
        patches["app-01"]["second"] = {"src/one/value.txt": "value=3\n"}
        self.build(files, reqs, patches)
        self.git("checkout", "-q", "-b", "work")

    def assert_selected(self, r, *ids):
        """The run tried every patch of these requirements and no others, and said so first."""
        self.assert_exit(r, 0)
        want = sorted("violations/%s/%s" % (rid, f) for rid in ids
                      for f in os.listdir(os.path.join(self.home, "violations", rid)))
        self.assertEqual(r.paths(*TRIED), want, "ran the wrong patches%s" % r)
        said = [re.match(r"CHANGED: ([\w-]+)", line) for line in r.starting("CHANGED: ")]
        self.assertEqual(sorted(m.group(1) for m in said if m), sorted(ids), "wrong CHANGED: lines%s" % r)

    def assert_nothing_changed(self, r):
        self.assert_exit(r, 0)
        self.assertIn("nothing changed", r.out.lower(), "did not say that nothing changed%s" % r)
        self.assertEqual(r.results, [], "tried patches%s" % r)
        self.assertEqual(self.ran(), [], "a check ran%s" % r)

    def settings(self, patches, checks=None, reqs=None):
        """Homes for the duplicates report: src/settings.txt has five lines, so a change to line 2, 3 or 4
        gives the same hunk header and only the changed lines tell the patches apart."""
        files = {"src/settings.txt": SETTINGS, "src/other.txt": SETTINGS}
        for name, body in (checks or {"settings": self.same_settings()}).items():
            files.update(self.check(name, body))
        self.build(files, reqs or [requirement("app-01", list(checks or ["settings"]))], patches)

    @staticmethod
    def same_settings():
        return "grep -qx retries=3 src/settings.txt && grep -qx limit=10 src/settings.txt && " \
               "grep -qx burst=20 src/settings.txt && grep -qx limit=10 src/other.txt"

    @staticmethod
    def broken(old, new, path="src/settings.txt"):
        text = SETTINGS.replace(old, new)
        if text == SETTINGS:
            raise RuntimeError("fixture: %r is not in the settings" % old)
        return {path: text}

    def assert_report(self, r, groups, no_result=(), rid="app-01"):
        """The duplicates report lists exactly these groups (each a list of patch names, the kept one
        first) and exactly these patches without a result."""
        self.assert_exit(r, 0)
        got = [g["keep"] + sorted(g["repeat"]) for g in r.groups()]
        want = [[patch_path(rid, n) for n in [g[0]] + sorted(g[1:])] for g in groups]
        self.assertEqual(sorted(got), sorted(want), "wrong groups%s" % r)
        self.assertEqual(len(r.starting("DUPLICATES: ")), len(groups), "wrong groups%s" % r)
        for g in r.groups():
            self.assertEqual(len(g["keep"]), 1, "a group keeps exactly one patch%s" % r)
        self.assertEqual(r.paths("NO RESULT"), sorted(patch_path(rid, n) for n in no_result),
                         "wrong NO RESULT: lines%s" % r)
        self.assertRegex(r.last, r"^duplicates: .*\d", "the last line is not the report's summary%s" % r)

    def assert_counted(self, r, repeats, patches):
        numbers = [int(n) for n in re.findall(r"\d+", r.last)]
        self.assertIn(repeats, numbers, "the last line does not give %d repeats%s" % (repeats, r))
        self.assertIn(patches, numbers, "the last line does not give %d patches looked at%s" % (patches, r))


# ---------- A. what runs, and the explicit full run ----------

class Selection(HomeCase):

    def test_no_selection_prints_usage_and_runs_nothing(self):
        self.one_value()
        r = self.violations()
        self.assertEqual(self.ran(), [], "a check ran%s" % r)
        self.assert_exit(r, 2)
        self.assertIn("usage", r.everything.lower(), "no usage text%s" % r)

    def test_all_runs_every_requirement_that_has_patches(self):
        files = {"src/one.txt": "value=1\n", "src/two.txt": "value=1\n"}
        files.update(self.check("one", "grep -qx value=1 src/one.txt"))
        files.update(self.check("two", "grep -qx value=1 src/two.txt"))
        self.build(files, [requirement("app-01", ["one"]), requirement("app-02", ["two"]),
                           requirement("app-03", ["two"])],
                   {"app-01": {"one-is-2": {"src/one.txt": "value=2\n"}},
                    "app-02": {"two-is-2": {"src/two.txt": "value=2\n"}}})
        r = self.violations("--all")
        self.assert_exit(r, 0)
        self.assert_results(r, killed=[patch_path("app-01", "one-is-2"), patch_path("app-02", "two-is-2")])

    def test_all_together_with_ids_is_a_usage_error(self):
        self.one_value()
        self.assert_usage_error(self.violations("--all", "app-01"))

    # already true
    def test_naming_an_id_prints_one_line_per_patch_and_a_summary(self):
        files = {"src/value.txt": "old=1\n", "src/unwatched.txt": "colour=red\n"}
        files.update(self.check("value", "grep -qx value=1 src/value.txt"))
        self.build(files, [requirement("app-01", ["value"])], {"app-01": {
            "no-longer-applies": {"src/value.txt": "old=2\n"},
            "not-watched": {"src/unwatched.txt": "colour=blue\n"}}})
        self.commit({"src/value.txt": "value=1\n"})
        self.patch("app-01", "value-is-2", {"src/value.txt": "value=2\n"})
        r = self.violations("app-01")
        self.assert_exit(r, 1)
        self.assert_results(r, broken=[patch_path("app-01", "no-longer-applies")],
                            survived=[patch_path("app-01", "not-watched")], killed=[patch_path("app-01", "value-is-2")])
        self.assertRegex(r.last, r"^violations: 1 killed, 1 survived, 1 broken \(\d+ s\)$", "wrong summary%s" % r)

    # already true
    def test_naming_an_id_runs_only_that_requirement_and_exits_zero_when_all_are_caught(self):
        self.three_parts()
        r = self.violations("app-02")
        self.assert_exit(r, 0)
        self.assert_results(r, killed=[patch_path("app-02", "first")])
        self.assertRegex(r.last, r"^violations: 1 killed, 0 survived, 0 broken \(\d+ s\)$", "wrong summary%s" % r)
        self.assertEqual(set(self.ran()), {"two"}, "ran another requirement's check%s" % r)

    # already true
    def test_security_runs_only_the_requirements_marked_security(self):
        self.three_parts(security=("app-03",))
        r = self.violations("--security")
        self.assert_exit(r, 0)
        self.assert_results(r, killed=[patch_path("app-03", "first")])

    def test_a_first_run_says_it_has_no_estimate(self):
        self.one_value()
        r = self.violations("app-01")
        said = r.starting("estimate: ")
        self.assertEqual(len(said), 1, "expected one estimate: line%s" % r)
        self.assertIn("no estimate", said[0], "an estimate with nothing to base it on%s" % r)
        self.assertNotRegex(said[0], r"about \d+ s", "an estimate with nothing to base it on%s" % r)
        self.assertLess(r.lines.index(said[0]), r.first_result(), "the estimate came after a result%s" % r)

    def test_a_second_run_estimates_from_the_time_the_first_one_took(self):
        files = {"src/value.txt": "value=1\n"}
        files.update(self.check("value", SLOW_TO_FAIL))
        self.build(files, [requirement("app-01", ["value"])], {"app-01": {
            "value-is-2": {"src/value.txt": "value=2\n"}, "value-is-3": {"src/value.txt": "value=3\n"}}})
        first = self.violations("app-01", "--jobs", "1")
        self.assert_exit(first, 0)
        r = self.violations("app-01", "--jobs", "1")
        said = r.starting("estimate: ")
        self.assertEqual(len(said), 1, "expected one estimate: line%s" % r)
        m = re.search(r"about (\d+) s", said[0])
        self.assertTrue(m, "no number of seconds, though the first run timed these patches%s" % r)
        self.assertNotIn("no estimate", said[0])
        self.assertLess(r.lines.index(said[0]), r.first_result(), "the estimate came after a result%s" % r)
        # Two patches, one at a time, one second of check each; and never more than the first run took.
        self.assertGreaterEqual(int(m.group(1)), 2, "less than the checks alone take%s" % r)
        self.assertLessEqual(int(m.group(1)), first.seconds + 2, "far more than the first run took%s%s" % (first, r))


# ---------- B. the time limit ----------

class TimeLimit(HomeCase):

    def test_a_limit_above_470_is_refused(self):
        patches = self.one_value()
        r = self.violations("app-01", "--limit", "471")
        self.assert_usage_error(r)
        self.assertRegex(r.everything, r"\b470\b", "the message does not name 470%s" % r)
        r = self.violations("app-01", "--limit", "470")
        self.assert_exit(r, 0)
        self.assert_results(r, killed=patches)

    def test_a_zero_or_negative_limit_is_refused(self):
        self.one_value()
        self.assert_usage_error(self.violations("app-01", "--limit", "0"))
        self.assert_usage_error(self.violations("app-01", "--limit", "-5"))

    def test_the_limit_is_470_seconds_when_none_is_given(self):
        self.one_value()
        r = self.violations("app-01")
        self.assertRegex(r.out, r"(?m)^\s+total: \d+ s of 470 s", "no total against a limit of 470 s%s" % r)

    def test_a_run_over_its_limit_stops_and_exits_non_zero(self):
        p = self.quick_then_slow("sleep %s" % self.long_sleep())
        r = self.violations("app-01", "--jobs", "1", "--limit", "4")
        self.assert_stopped(r, 4)
        self.assert_results(r, killed=[p["a"], p["b"]], survived=[p["c"]], not_run=[p["d"], p["e"]])
        for count in ("2 killed", "1 survived", "2 not run"):
            self.assertRegex(r.last, r"\b%s\b" % count, "the stopped summary has the wrong counts%s" % r)

    def test_a_stopped_run_leaves_no_process_behind(self):
        plain, stubborn = self.long_sleep(), self.long_sleep()
        self.quick_then_slow("sleep %s &\n(trap '' TERM; exec sleep %s) &\necho started >> '%s'\nwait"
                             % (plain, stubborn, self.ran_log))
        r = self.violations("app-01", "--jobs", "1", "--limit", "4")
        self.assert_stopped(r, 4)
        self.assertIn("started", self.ran(), "the check never started its sleeps, so this proves nothing%s" % r)
        self.assert_gone(plain, "a process started by a check", r)
        self.assert_gone(stubborn, "a process that ignores SIGTERM, started by a check,", r)

    def test_a_run_stops_promptly_and_not_before_its_limit(self):
        self.quick_then_slow("sleep %s" % self.long_sleep())
        r = self.violations("app-01", "--jobs", "2", "--limit", "2")
        self.assert_stopped(r, 2)
        self.assertGreaterEqual(r.seconds, 2, "stopped before the limit%s" % r)
        self.assertLess(r.seconds, 12, "took more than 10 s to stop%s" % r)

    def test_a_run_that_finishes_under_its_limit_is_not_stopped(self):
        patches = self.one_value()
        r = self.violations("app-01", "--limit", "20")
        self.assert_exit(r, 0)
        self.assert_results(r, killed=patches)
        self.assertRegex(r.last, r"^violations: 2 killed, 0 survived, 0 broken \(\d+ s\)$", "wrong summary%s" % r)
        self.assertEqual(r.starting("STOPPED: "), [], "stopped%s" % r)
        self.assertLess(r.seconds, 15, "waited for the limit%s" % r)

    def test_the_limit_covers_the_checks_on_the_real_code(self):
        files = {"src/value.txt": "value=1\n"}
        files.update(self.check("value", "sleep %s; grep -qx value=1 src/value.txt" % self.long_sleep()))
        self.build(files, [requirement("app-01", ["value"])], {"app-01": {
            "value-is-2": {"src/value.txt": "value=2\n"}, "value-is-3": {"src/value.txt": "value=3\n"}}})
        r = self.violations("app-01", "--limit", "2")
        self.assert_stopped(r, 2)
        self.assert_results(r, not_run=[patch_path("app-01", "value-is-2"), patch_path("app-01", "value-is-3")])
        self.assertRegex(r.last, r"\b2 not run\b", "the stopped summary has the wrong counts%s" % r)
        self.assertLess(r.seconds, 12, "took more than 10 s to stop%s" % r)

    def test_ending_the_script_with_sigterm_ends_its_checks_too(self):
        seconds = self.long_sleep()
        self.quick_then_slow("sleep %s &\nwait" % seconds)
        p = self.start("violations", "app-01", "--jobs", "1")
        self.wait_for_sleep(p, seconds)
        r, took = self.end(p)
        self.assertLess(took, 10, "took more than 10 s to end%s" % r)
        self.assertNotEqual(r.code, 0, "ended from outside, yet exited 0%s" % r)
        self.assertTrue(r.starting("STOPPED: "), "no STOPPED: line%s" % r)
        self.assertNotRegex(r.out, COMPLETED, "a stopped run printed the completed summary%s" % r)
        self.assert_gone(seconds, "a process started by a check", r)

    # already true
    def test_a_child_that_left_the_checks_process_group_is_stopped_too(self):
        seconds = self.long_sleep()
        # The child is in a session and group of its own; only its living parent ties it to the check.
        self.quick_then_slow("""'%s' -c 'import os; os.setsid(); os.system("echo left >> \\"%s\\""); """
                             """os.execvp("sleep", ["sleep", "%s"])' &\nwait"""
                             % (sys.executable, self.ran_log, seconds))
        r = self.violations("app-01", "--jobs", "1", "--limit", "4")
        self.assert_stopped(r, 4)
        self.assertIn("left", self.ran(), "the child never left the group, so this proves nothing%s" % r)
        self.assert_gone(seconds, "a child in its own process group", r)

    def test_the_stopped_line_does_not_claim_that_everything_was_ended(self):
        # A process that forks twice and starts its own session cannot be found, so the script can't know.
        seconds = self.long_sleep()
        self.quick_then_slow("sleep %s" % seconds)
        by_limit = self.violations("app-01", "--jobs", "1", "--limit", "2")
        p = self.start("violations", "app-01", "--jobs", "1")
        self.wait_for_sleep(p, seconds)
        by_signal, _ = self.end(p)
        for r in (by_limit, by_signal):
            said = r.starting("STOPPED: ")
            self.assertEqual(len(said), 1, "expected one STOPPED: line%s" % r)
            self.assertNotIn("everything it started", said[0].lower(), "claims more than it can know%s" % r)

    def slow_clone(self):
        """Puts a git first on PATH that sleeps before a clone and is the real git for all else.
        Returns the duration of the sleep: long enough that waiting for it can't pass for a prompt stop."""
        seconds, folder = self.long_sleep(20), os.path.join(self.tmp, "bin")
        self.write({"git": "#!/bin/sh\nfor a in \"$@\"; do\n  if [ \"$a\" = clone ]; then sleep %s; fi\ndone\n"
                           "exec '%s' \"$@\"\n" % (seconds, shutil.which("git", path=self.env.get("PATH")))}, folder)
        os.chmod(os.path.join(folder, "git"), 0o755)
        self.env["PATH"] = folder + os.pathsep + self.env.get("PATH", os.defpath)
        return seconds

    def assert_ended_when_it_says(self, r):
        m = re.search(r"\((\d+) s\)", r.last)
        self.assertTrue(m, "the stopped summary gives no time%s" % r)
        self.assertLessEqual(abs(int(m.group(1)) - r.seconds), 2, "that is not when the run ended%s" % r)

    def test_the_limit_covers_the_scripts_own_git_work(self):
        patches = self.one_value()
        clone = self.slow_clone()
        r = self.violations("app-01", "--limit", "3")
        self.assertLess(r.seconds, 13, "took more than 10 s to stop%s" % r)
        self.assert_stopped(r, 3)
        self.assert_results(r, not_run=patches)
        self.assert_ended_when_it_says(r)
        self.assert_gone(clone, "the script's own git", r)

    def test_sigterm_ends_the_scripts_own_git_work_too(self):
        self.one_value()
        clone = self.slow_clone()
        p = self.start("violations", "app-01")
        self.wait_for_sleep(p, clone)
        r, took = self.end(p)
        self.assertLess(took, 5, "took more than 5 s to end%s" % r)
        self.assertNotEqual(r.code, 0, "ended from outside, yet exited 0%s" % r)
        self.assertTrue(r.starting("STOPPED: "), "no STOPPED: line%s" % r)
        self.assert_gone(clone, "the script's own git", r)

    def test_a_stopped_run_gives_the_time_it_really_ended(self):
        # A check that ignores SIGTERM makes the stop itself take a while.
        self.quick_then_slow("trap '' TERM\nsleep %s" % self.long_sleep())
        r = self.violations("app-01", "--jobs", "1", "--limit", "3")
        self.assert_stopped(r, 3)
        self.assert_ended_when_it_says(r)

    def test_waiting_to_record_results_does_not_hold_a_run_past_its_limit(self):
        import fcntl
        patches = self.one_value()
        self.assert_exit(self.violations("app-01"), 0)
        kept = os.path.join(self.cache, "violations")
        locks = [f for f in os.listdir(kept) if re.match(r"results-.*\.json\.lock$", f)]
        self.assertEqual(len(locks), 1, "fixture: expected one lock on the recorded results, found %s" % locks)
        held = open(os.path.join(kept, locks[0]), "a")
        self.addCleanup(held.close)
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        release = threading.Timer(20, held.close)
        self.addCleanup(release.cancel)
        release.start()
        r = self.violations("app-01", "--limit", "3")
        self.assertLess(r.seconds, 8, "waited for another process's lock%s" % r)
        self.assert_exit(r, 0)
        self.assert_results(r, killed=patches)
        self.assertRegex(r.last, r"^violations: 2 killed, 0 survived, 0 broken \(", "wrong summary%s" % r)
        self.assertRegex(r.out, r"(?m)^NOTE:.*not recorded", "does not say its results were not recorded%s" % r)

    def test_an_error_inside_the_run_stops_it_and_says_what_did_not_run(self):
        files = {"src/value.txt": "value=1\n"}
        # On one patch the first check moves its copy of the repo away, so the second has no folder to run in.
        files.update(self.check("mover", 'if grep -q move src/value.txt; then mv "$(pwd)" "$(pwd).gone"; fi'))
        files.update(self.check("value", "grep -qx value=1 src/value.txt"))
        self.build(files, [requirement("app-01", ["mover", "value"])], {"app-01": {
            "a-caught": {"src/value.txt": "value=2\n"},
            "b-moves": {"src/value.txt": "value=move\n"},
            "c-after": {"src/value.txt": "value=3\n"}}})
        r = self.violations("app-01", "--jobs", "1")
        self.assertNotEqual(r.code, 0, "an error inside the run, yet it exited 0%s" % r)
        said = r.starting("STOPPED: ")
        self.assertEqual(len(said), 1, "expected one STOPPED: line%s" % r)
        self.assertRegex(said[0].lower(), r"\berror\b", "does not say it was an error%s" % r)
        self.assertNotIn("Traceback", r.out, "a traceback among the results%s" % r)
        self.assert_results(r, killed=[patch_path("app-01", "a-caught")],
                            not_run=[patch_path("app-01", "b-moves"), patch_path("app-01", "c-after")])
        self.assertTrue(r.last.startswith("violations: STOPPED"), "the last line is not the stopped summary%s" % r)
        for count in ("1 killed", "2 not run"):
            self.assertRegex(r.last, r"\b%s\b" % count, "the stopped summary has the wrong counts%s" % r)
        self.assertNotRegex(r.out, COMPLETED, "a stopped run printed the completed summary%s" % r)
        # Like any stopped run, it records what finished.
        self.assert_report(self.violations("--duplicates", "app-01"), [], no_result=["b-moves", "c-after"])


# ---------- C. changed only ----------

class Changed(HomeCase):

    def test_changed_selects_a_requirement_whose_code_changed(self):
        self.three_parts()
        self.commit({"src/one/notes.txt": "new notes\n"})
        self.assert_selected(self.violations("--changed"), "app-01")

    def test_changed_selects_a_requirement_whose_named_test_changed(self):
        self.three_parts()
        self.commit({"checks/two.sh": self.read("checks/two.sh") + "# reworded\n"})
        self.assert_selected(self.violations("--changed"), "app-02")

    def test_changed_selects_a_requirement_whose_patch_was_modified(self):
        self.three_parts()
        self.patch("app-03", "first", {"src/three/value.txt": "value=4\n"})
        self.commit()
        self.assert_selected(self.violations("--changed"), "app-03")

    def test_changed_selects_a_requirement_that_gained_a_patch(self):
        self.three_parts()
        self.patch("app-02", "third", {"src/two/value.txt": "value=4\n"})
        self.commit()
        self.assert_selected(self.violations("--changed"), "app-02")

    def test_a_deleted_patch_does_not_count_as_a_change(self):
        self.three_parts()
        os.remove(os.path.join(self.home, patch_path("app-01", "first")))
        self.commit()
        self.assert_nothing_changed(self.violations("--changed"))

    def test_changed_counts_an_uncommitted_change(self):
        self.three_parts()
        self.write({"src/three/notes.txt": "new notes\n"})
        self.assert_selected(self.violations("--changed"), "app-03")

    def test_changed_counts_untracked_files(self):
        self.three_parts()
        self.patch("app-02", "third", {"src/two/value.txt": "value=4\n"})
        self.write({"src/one/deep/new.txt": "new\n"})
        self.assert_selected(self.violations("--changed"), "app-01", "app-02")

    def test_changed_ignores_what_main_gained_since_the_branch_left_it(self):
        self.three_parts()
        self.commit({"src/one/notes.txt": "new notes\n"})
        self.git("checkout", "-q", "main")
        self.commit({"src/two/notes.txt": "landed meanwhile\n"})
        self.git("checkout", "-q", "work")
        self.assert_selected(self.violations("--changed"), "app-01")

    def test_changed_uses_the_nearer_of_main_and_origin_main(self):
        self.three_parts()
        old = self.git("rev-parse", "HEAD").strip()
        self.commit({"src/two/notes.txt": "landed\n"})
        new = self.git("rev-parse", "HEAD").strip()
        self.commit({"src/one/notes.txt": "new notes\n"})
        self.git("update-ref", "refs/heads/main", old)
        self.git("update-ref", "refs/remotes/origin/main", new)
        self.assert_selected(self.violations("--changed"), "app-01")
        self.git("update-ref", "refs/heads/main", new)
        self.git("update-ref", "refs/remotes/origin/main", old)
        self.assert_selected(self.violations("--changed"), "app-01")

    def test_changed_works_when_the_main_branch_is_called_master(self):
        self.three_parts()
        self.git("branch", "-m", "main", "master")
        self.commit({"src/one/notes.txt": "new notes\n"})
        self.assert_selected(self.violations("--changed"), "app-01")

    def test_changed_with_a_base_compares_with_the_merge_base_of_that_base(self):
        self.three_parts()
        self.commit({"src/one/notes.txt": "new notes\n"})
        self.git("checkout", "-q", "-b", "stage")
        self.commit({"src/three/notes.txt": "only on stage\n"})
        self.git("checkout", "-q", "work")
        self.commit({"src/two/notes.txt": "new notes\n"})
        self.assert_selected(self.violations("--changed", "stage"), "app-02")
        self.assert_selected(self.violations("--changed=stage"), "app-02")

    def test_a_base_that_does_not_exist_is_an_error_not_nothing_changed(self):
        self.three_parts()
        self.commit({"src/one/notes.txt": "new notes\n"})
        r = self.violations("--changed=no-such-branch")
        self.assertNotIn("unrecognized arguments", r.everything, "the option does not exist%s" % r)
        self.assertNotEqual(r.code, 0, "passed without a base to compare with%s" % r)
        self.assertIn("no-such-branch", r.everything, "does not name the base it could not find%s" % r)
        self.assertNotIn("Traceback", r.everything, "crashed%s" % r)
        self.assertEqual(self.ran(), [], "a check ran%s" % r)

    def tracked(self):
        """app-01 names scripts/estack as its code, app-02 names src/two/**, app-03 names no code at all.
        On a branch off main."""
        files = {"src/value.txt": "value=1\n", "src/two/notes.txt": "notes\n", "scripts/estack": "the script\n",
                 "PROGRESS.md": "progress\n", "FEATURES.md": "features\n"}
        files.update(self.check("value", "grep -qx value=1 src/value.txt"))
        self.reqs = [requirement("app-01", ["value"], code=["scripts/estack"]),
                     requirement("app-02", ["value"], code=["src/two/**"]), requirement("app-03", ["value"])]
        self.build(files, self.reqs, {r["id"]: {"value-is-2": {"src/value.txt": "value=2\n"}} for r in self.reqs})
        self.git("checkout", "-q", "-b", "work")

    def test_changed_selects_a_requirement_whose_code_is_a_tracking_file(self):
        self.tracked()
        self.commit({"scripts/estack": "a new script\n"})
        self.assert_selected(self.violations("--changed"), "app-01")

    # already true
    def test_changed_tracking_files_do_not_select_a_requirement_that_names_no_code(self):
        self.tracked()
        self.reqs[2]["statement"] = "Said better"
        self.patch("app-02", "value-is-2", {"src/value.txt": "value=3\n"})
        self.commit({"requirements.json": json.dumps(self.reqs),
                     "tasks.json": json.dumps({"next": 2, "tasks": []}), "bugs.json": "[ ]\n",
                     "PROGRESS.md": "more progress\n", "FEATURES.md": "more features\n",
                     "AGENTS.md": self.read("AGENTS.md") + "\nMore.\n", "scripts/estack": "a new script\n"})
        r = self.violations("--changed")
        ids = [re.match(r"CHANGED: ([\w-]+)", line).group(1) for line in r.starting("CHANGED: ")]
        self.assertIn("app-02", ids, "its own patch changed%s" % r)
        self.assertNotIn("app-03", ids, "only tracking files changed%s" % r)

    def two_checks(self):
        """app-01 with two checks and app-02 with one, on a branch off main. Returns the requirements."""
        files = {"src/value.txt": "value=1\n", "src/two.txt": "value=1\n"}
        files.update(self.check("value", "grep -qx value=1 src/value.txt"))
        files.update(self.check("extra", "exit 0"))
        files.update(self.check("two", "grep -qx value=1 src/two.txt"))
        reqs = [requirement("app-01", ["value", "extra"], code=["src/value.txt"]),
                requirement("app-02", ["two"], code=["src/two.txt"])]
        self.build(files, reqs, {"app-01": {"value-is-2": {"src/value.txt": "value=2\n"}},
                                 "app-02": {"value-is-2": {"src/two.txt": "value=2\n"}}})
        self.git("checkout", "-q", "-b", "work")
        return reqs

    def test_changed_selects_a_requirement_whose_checks_changed(self):
        reqs = self.two_checks()

        def edit(change):
            mine = json.loads(json.dumps(reqs))
            change(mine[0]["enforced_by"])
            self.write({"requirements.json": json.dumps(mine, indent=2) + "\n"})
            return self.violations("--changed")

        added = dict(reqs[0]["enforced_by"][1], run="sh ./checks/extra.sh")
        for change in (lambda checks: checks[0].update(run="sh ./checks/value.sh"),
                       lambda checks: checks.append(added),
                       lambda checks: checks.pop(),
                       lambda checks: checks[0].update(inputs=["src/**"]),
                       lambda checks: checks[1].update(alone=True)):
            self.assert_selected(edit(change), "app-01")

    # already true
    def test_changed_ignores_a_requirement_whose_other_fields_changed(self):
        reqs = self.two_checks()
        reqs[0].update(statement="Said better", note="new", status={"tests": "not_built"})
        self.commit({"requirements.json": json.dumps(reqs, sort_keys=True)})  # and laid out differently
        self.assert_nothing_changed(self.violations("--changed"))

    def test_changed_first_says_which_requirements_changed_and_why(self):
        self.three_parts()
        self.commit({"src/one/notes.txt": "new notes\n",
                     "checks/three.sh": self.read("checks/three.sh") + "# reworded\n"})
        r = self.violations("--changed")
        self.assert_selected(r, "app-01", "app-03")
        for line in r.starting("CHANGED: "):
            self.assertRegex(line, r"^CHANGED: app-0[13]\W+\w+", "no reason after the id%s" % r)
            self.assertLess(r.lines.index(line), r.first_result(), "said after it ran%s" % r)

    def test_changed_with_nothing_changed_says_so_and_runs_nothing(self):
        self.three_parts()
        self.commit({"README.txt": "nothing a requirement names\n"})
        self.assert_nothing_changed(self.violations("--changed"))

    def test_changed_with_security_selects_only_security_requirements_that_changed(self):
        self.three_parts(security=("app-01", "app-03"))
        self.commit({"src/one/notes.txt": "new notes\n", "src/two/notes.txt": "new notes\n"})
        self.assert_selected(self.violations("--changed", "--security"), "app-01")

    def test_changed_together_with_ids_is_a_usage_error(self):
        self.three_parts()
        self.commit({"src/one/notes.txt": "new notes\n"})
        self.assert_usage_error(self.violations("app-01", "--changed"))

    def test_changed_together_with_all_is_a_usage_error(self):
        self.three_parts()
        self.commit({"src/one/notes.txt": "new notes\n"})
        self.assert_usage_error(self.violations("--all", "--changed"))


# ---------- D. times ----------

class Times(HomeCase):

    def assert_times(self, r):
        """There is one Times: block, after the results and before the summary, ending with the total."""
        block = r.times()
        self.assertIsNotNone(block, "no Times: line%s" % r)
        at = r.lines.index("Times:")
        tried = [i for i, line in enumerate(r.lines) if (RESULT.match(line) or [None, None])[1] in TRIED]
        self.assertGreater(at, max(tried, default=-1), "the times came before a result%s" % r)
        self.assertLess(at + len(block), r.lines.index(r.last), "the summary is not the last line%s" % r)
        self.assertTrue(block and block[-1].strip().startswith("total: "), "the block does not end with a total%s" % r)
        return block

    def test_times_lists_each_lane_with_its_seconds_and_patches(self):
        files = {"src/value.txt": "value=1\n"}
        files.update(self.check("value", SLOW_TO_FAIL))
        self.build(files, [requirement("app-01", ["value"])], {"app-01": {
            "value-is-%d" % n: {"src/value.txt": "value=%d\n" % n} for n in (2, 3, 4, 5)}})
        r = self.violations("app-01", "--jobs", "2")
        block = self.assert_times(r)
        lanes = [m.groups() for m in (re.match(r"^\s+lane (\d+): (\d+) s, (\d+) patch", line) for line in block) if m]
        self.assertEqual(len({n for n, _, _ in lanes}), 2, "expected two lanes%s" % r)
        self.assertEqual(len(lanes), 2, "expected one line per lane%s" % r)
        self.assertEqual(sum(int(k) for _, _, k in lanes), 4, "the lanes' patches do not add up to 4%s" % r)
        for n, seconds, k in lanes:
            self.assertGreaterEqual(int(seconds), int(k), "lane %s: under a second per patch%s" % (n, r))
        total = re.match(r"^\s+total: (\d+) s of \d+ s", block[-1])
        self.assertTrue(total, "no total against the limit%s" % r)
        self.assertGreaterEqual(int(total.group(1)), 2, "the total is shorter than a lane%s" % r)
        self.assertLessEqual(int(total.group(1)), r.seconds + 1, "the total is longer than the run%s" % r)

    def test_times_lists_each_alone_check_with_its_runs(self):
        files = {"src/value.txt": "value=1\n"}
        files.update(self.check("value", "exit 0"))
        files.update(self.check("timing", SLOW_TO_FAIL))
        self.build(files, [requirement("app-01", ["value", "timing"], alone=("timing",))], {"app-01": {
            "value-is-2": {"src/value.txt": "value=2\n"}, "value-is-3": {"src/value.txt": "value=3\n"}}})
        r = self.violations("app-01", "--jobs", "2")
        block = self.assert_times(r)
        found = [m for m in (re.match(r"^\s+alone `(.+)`: (\d+) s, (\d+) runs?", line) for line in block) if m]
        self.assertEqual([m.group(1) for m in found], ["sh checks/timing.sh"], "wrong alone checks%s" % r)
        runs = self.ran().count("timing")
        self.assertEqual(runs, 3, "expected one run on the real code and one for each patch%s" % r)
        self.assertEqual(int(found[0].group(3)), runs, "wrong number of runs%s" % r)
        self.assertGreaterEqual(int(found[0].group(2)), 2, "catching each patch took at least a second%s" % r)

    def test_a_stopped_run_prints_its_times_too(self):
        self.quick_then_slow("sleep %s" % self.long_sleep())
        r = self.violations("app-01", "--jobs", "1", "--limit", "3")
        self.assert_stopped(r, 3)
        block = self.assert_times(r)
        self.assertTrue([line for line in block if re.match(r"^\s+lane \d+: \d+ s, \d+ patch", line)], "no lane%s" % r)
        total = re.match(r"^\s+total: (\d+) s of 3 s", block[-1])
        self.assertTrue(total, "no total against the limit of 3 s%s" % r)
        self.assertGreaterEqual(int(total.group(1)), 2, "stopped at 3 s, yet the total is far below it%s" % r)


# ---------- E. the duplicates report ----------

class Duplicates(HomeCase):

    def test_patches_that_break_the_same_line_for_the_same_check_are_duplicates(self):
        self.settings({"app-01": {
            "burst-is-21": self.broken("burst=20", "burst=21"),
            "limit-is-11": self.broken("limit=10", "limit=11"),
            "limit-is-9": self.broken("limit=10", "limit=9"),
            "limit-is-gone": self.broken("limit=10\n", "")}})
        self.assert_exit(self.violations("app-01"), 0)
        r = self.violations("--duplicates")
        self.assert_report(r, [["limit-is-11", "limit-is-9", "limit-is-gone"]])
        head = r.groups()[0]["head"]
        for named in ("app-01", "src/settings.txt", "sh checks/settings.sh"):
            self.assertIn(named, head, "the group does not name %s%s" % (named, r))
        self.assert_counted(r, repeats=2, patches=4)

    def test_insertions_after_the_same_line_are_duplicates(self):
        self.settings({"app-01": {
            "adds-a-colour": self.broken("limit=10\n", "limit=10\ncolour=red\n"),
            "adds-a-size": self.broken("limit=10\n", "limit=10\nsize=big\nshape=round\n"),
            "adds-further-down": self.broken("burst=20\n", "burst=20\ncolour=red\n")}},
            checks={"length": 'test "$(wc -l < src/settings.txt)" -eq 5'})
        self.assert_exit(self.violations("app-01"), 0)
        r = self.violations("--duplicates", "app-01")
        self.assert_report(r, [["adds-a-colour", "adds-a-size"]])
        self.assert_counted(r, repeats=1, patches=3)

    def test_the_duplicates_report_runs_no_check_and_removes_nothing(self):
        def patch_files():
            folder = os.path.join(self.home, "violations", "app-01")
            return {f: self.read("violations/app-01/" + f) for f in os.listdir(folder)}

        self.settings({"app-01": {"limit-is-11": self.broken("limit=10", "limit=11"),
                                  "limit-is-9": self.broken("limit=10", "limit=9")}})
        self.assert_exit(self.violations("app-01"), 0)
        ran, before = self.ran(), patch_files()
        r = self.violations("--duplicates", "app-01")
        self.assert_report(r, [["limit-is-11", "limit-is-9"]])
        self.assertEqual(self.ran(), ran, "a check ran%s" % r)
        self.assertEqual(patch_files(), before, "a patch was changed or removed%s" % r)

    def test_the_duplicates_report_covers_only_the_ids_named(self):
        both = {"limit-is-11": self.broken("limit=10", "limit=11"), "limit-is-9": self.broken("limit=10", "limit=9")}
        self.settings({"app-01": both, "app-02": both},
                      reqs=[requirement("app-01", ["settings"]), requirement("app-02", ["settings"])])
        self.assert_exit(self.violations("app-01", "app-02"), 0)
        self.assert_report(self.violations("--duplicates", "app-02"), [["limit-is-11", "limit-is-9"]], rid="app-02")

    def test_the_same_line_caught_by_different_checks_is_not_a_duplicate(self):
        self.settings({"app-01": {"limit-is-11": self.broken("limit=10", "limit=11"),
                                  "limit-is-9": self.broken("limit=10", "limit=9")}},
                      checks={"not_above": "! grep -qx limit=11 src/settings.txt",
                              "not_below": "! grep -qx limit=9 src/settings.txt"})
        self.assert_exit(self.violations("app-01"), 0)
        r = self.violations("--duplicates", "app-01")
        self.assert_report(r, [])
        self.assert_counted(r, repeats=0, patches=2)

    def test_the_same_check_with_different_lines_is_not_a_duplicate(self):
        self.settings({"app-01": {
            "limit": self.broken("limit=10", "limit=11"),
            "limit-and-burst": self.broken("limit=10\nburst=20", "limit=11\nburst=21"),
            "limit-of-other": self.broken("limit=10", "limit=11", "src/other.txt"),
            "retries": self.broken("retries=3", "retries=4")}})
        self.assert_exit(self.violations("app-01"), 0)
        r = self.violations("--duplicates", "app-01")
        self.assert_report(r, [])
        self.assert_counted(r, repeats=0, patches=4)

    def test_duplicates_are_never_guessed_from_names(self):
        self.settings({"app-01": {
            "value-too-high-1": self.broken("retries=3", "retries=4"),
            "value-too-high-2": self.broken("burst=20", "burst=21"),
            "accepts-anything": self.broken("limit=10", "limit=11"),
            "zero-is-lost": self.broken("limit=10", "limit=1")}})
        self.assert_exit(self.violations("app-01"), 0)
        self.assert_report(self.violations("--duplicates", "app-01"), [["accepts-anything", "zero-is-lost"]])

    def test_a_survivor_is_never_listed_as_a_duplicate(self):
        self.settings({"app-01": {
            "a-survives": self.broken("limit=10", "limit=9"),
            "b-caught": self.broken("limit=10", "limit=11"),
            "c-caught": self.broken("limit=10", "limit=12")}},
            checks={"not_above": "! grep -q 'limit=1[12]' src/settings.txt"})
        r = self.violations("app-01")
        self.assertEqual(r.paths("SURVIVED"), [patch_path("app-01", "a-survives")], "fixture: no survivor%s" % r)
        self.assert_report(self.violations("--duplicates", "app-01"), [["b-caught", "c-caught"]])

    def test_a_broken_patch_is_never_listed_as_a_duplicate(self):
        self.settings({"app-01": {
            "b-caught": self.broken("limit=10", "limit=11"),
            "c-caught": self.broken("limit=10", "limit=12")}})
        self.commit({"src/settings.txt": SETTINGS.replace("limit=10", "limit=8")})
        self.patch("app-01", "a-broken", self.broken("limit=10", "limit=11"))
        self.commit({"src/settings.txt": SETTINGS})
        r = self.violations("app-01")
        self.assertEqual(r.paths("BROKEN"), [patch_path("app-01", "a-broken")], "fixture: nothing is broken%s" % r)
        self.assert_report(self.violations("--duplicates", "app-01"), [["b-caught", "c-caught"]])

    def test_the_same_line_in_two_requirements_is_not_a_duplicate(self):
        self.settings({"app-01": {"limit-is-11": self.broken("limit=10", "limit=11")},
                       "app-02": {"limit-is-9": self.broken("limit=10", "limit=9")}},
                      reqs=[requirement("app-01", ["settings"]), requirement("app-02", ["settings"])])
        self.assert_exit(self.violations("app-01", "app-02"), 0)
        r = self.violations("--duplicates")
        self.assert_report(r, [])
        self.assert_counted(r, repeats=0, patches=2)

    def test_patches_that_never_ran_have_no_result(self):
        self.settings({"app-01": {"limit-is-11": self.broken("limit=10", "limit=11"),
                                  "limit-is-9": self.broken("limit=10", "limit=9")}})
        r = self.violations("--duplicates")
        self.assert_report(r, [], no_result=["limit-is-11", "limit-is-9"])
        self.assertEqual(self.ran(), [], "a check ran%s" % r)

    def test_a_patch_edited_since_it_ran_has_no_result(self):
        self.settings({"app-01": {
            "limit-is-11": self.broken("limit=10", "limit=11"),
            "limit-is-12": self.broken("limit=10", "limit=12"),
            "limit-is-9": self.broken("limit=10", "limit=9")}})
        self.assert_exit(self.violations("app-01"), 0)
        # Not committed: a result from another commit counts for nothing, edited patch or not.
        self.patch("app-01", "limit-is-11", self.broken("limit=10", "limit=110"))
        self.assert_report(self.violations("--duplicates", "app-01"), [["limit-is-12", "limit-is-9"]],
                           no_result=["limit-is-11"])

    def test_results_from_another_commit_say_nothing_about_duplicates(self):
        both = ["limit-is-11", "limit-is-9"]
        self.settings({"app-01": {"limit-is-11": self.broken("limit=10", "limit=11"),
                                  "limit-is-9": self.broken("limit=10", "limit=9")}})
        self.assert_exit(self.violations("app-01"), 0)
        self.assert_report(self.violations("--duplicates", "app-01"), [both])
        second = os.path.join(self.tmp, "second")
        self.git("worktree", "add", "-q", "-b", "second", second)
        self.commit(self.check("settings", "! grep -qx limit=9 src/settings.txt"))  # limit-is-11 would survive now
        self.assert_report(self.violations("--duplicates", "app-01"), [], no_result=both)
        # Where the commit they were made at is checked out, they still count.
        self.assert_report(self.violations("--duplicates", "app-01", home=second), [both])

    def test_results_are_found_from_another_worktree(self):
        self.settings({"app-01": {"limit-is-11": self.broken("limit=10", "limit=11"),
                                  "limit-is-9": self.broken("limit=10", "limit=9")}})
        second = os.path.join(self.tmp, "second")
        self.git("worktree", "add", "-q", "-b", "second", second)
        self.assert_exit(self.violations("app-01"), 0)
        self.assert_report(self.violations("--duplicates", "app-01", home=second), [["limit-is-11", "limit-is-9"]])

    def test_a_stopped_run_records_the_patches_that_finished(self):
        self.quick_then_slow("sleep %s" % self.long_sleep())
        r = self.violations("app-01", "--jobs", "1", "--limit", "4")
        self.assert_stopped(r, 4)
        # c-missed survived, so it has a result (no NO RESULT: line) but is in no group.
        self.assert_report(self.violations("--duplicates", "app-01"), [["a-caught", "b-caught"]],
                           no_result=["d-slow", "e-slow"])

    def test_two_runs_that_finish_together_both_record_their_results(self):
        """Each run reads the recorded results, adds its own and writes them back. The runs meet in their
        checks, so they do that at the same time, and a long recorded line makes it take long enough to overlap."""
        files = {"src/%s.txt" % n: "value=1\n" for n in ("a", "b", "c")}
        for me, other in (("a", "b"), ("b", "a")):
            files.update(self.check(me, "v=$(cat src/%s.txt)\n[ $v = value=1 ] && exit 0\n: > '%s/%s.'$v\n"
                                        "while [ ! -e '%s/%s.'$v ]; do sleep 0.02; done\nexit 1"
                                    % (me, self.tmp, me, self.tmp, other)))
        files.update(self.check("c", "head -c 9000000 /dev/zero | tr '\\0' x; exit 1"))
        self.build(files, [requirement("app-01", ["a"]), requirement("app-02", ["b"]), requirement("app-03", ["c"])],
                   {"app-03": {"long": {"src/c.txt": "value=2\n"}}})
        self.violations("app-03")
        for n in range(2, 10):
            for rid, name in (("app-01", "a"), ("app-02", "b")):  # new content, so it needs a new result
                self.patch(rid, "one", {"src/%s.txt" % name: "value=%d\n" % n})
            both = [self.start("violations", rid, "--limit", "30") for rid in ("app-01", "app-02")]
            for r in [self.finish(p) for p in both]:
                self.assert_exit(r, 0)
            r = self.violations("--duplicates", "app-01", "app-02")
            self.assertEqual(r.paths("NO RESULT"), [], "round %d lost a run's results%s" % (n - 1, r))


# ---------- F. warm copies shared between worktrees ----------

class WarmCopies(HomeCase):

    def test_a_second_worktree_reuses_the_first_ones_copies(self):
        files = {"src/value.txt": "value=1\n"}
        files.update(self.check("value", "exit 0"))
        self.build(files, [requirement("app-01", ["value"])],
                   {"app-01": {"value-is-2": {"src/value.txt": "value=2\n"}}})
        second = os.path.join(self.tmp, "second")
        self.git("worktree", "add", "-q", "-b", "second", second)
        self.commit(self.check("value", "grep -qx value=1 src/value.txt"), home=second)
        first_run = self.violations("app-01")
        second_run = self.violations("app-01", home=second)
        # Each run still tests its own checkout: only the second one's check catches the patch.
        self.assert_results(first_run, survived=[patch_path("app-01", "value-is-2")])
        self.assert_results(second_run, killed=[patch_path("app-01", "value-is-2")])
        kept = os.path.join(self.cache, "violations")
        copies = sorted(d for d in os.listdir(kept) if d.startswith("app-") and os.path.isdir(os.path.join(kept, d)))
        self.assertEqual(len(copies), 1, "one folder of copies per repository, not per worktree: %s" % copies)


# ---------- G. carrying on after a stop ----------

class Rest(HomeCase):

    def values(self, patches):
        """app-01, whose one check logs the value it sees, so ran() tells which patches were tried.
        patches: {name: value}. While the file self.slow exists, a value starting with `slow` hangs."""
        self.slow = os.path.join(self.tmp, "slow")
        files = {"src/value.txt": "value=1\n"}
        files.update(self.check("value", "cat src/value.txt >> '%s'\ngrep -qx value=1 src/value.txt && exit 0\n"
                                "if [ -e '%s' ] && grep -q slow src/value.txt; then sleep %s; fi\nexit 1"
                                % (self.ran_log, self.slow, self.long_sleep())))
        self.build(files, [requirement("app-01", ["value"])],
                   {"app-01": {n: {"src/value.txt": "value=%s\n" % v} for n, v in patches.items()}})

    def tried(self, since=0):
        """The patched values the check saw, one for each time it ran on a patch."""
        return sorted(w for w in self.ran()[since:] if w.startswith("value=") and w != "value=1")

    def test_rest_does_not_try_a_patch_again_that_has_a_result_at_this_commit(self):
        self.three_parts()
        self.assert_exit(self.violations("app-02"), 0)
        before = len(self.ran())
        r = self.violations("app-01", "app-02", "app-03", "--rest")
        self.assert_exit(r, 0)
        recorded = patch_path("app-02", "first")
        in_order = [patch_path("app-01", "first"), patch_path("app-01", "second"), recorded,
                    patch_path("app-03", "first")]
        self.assertEqual(r.results, [("KILLED", p) for p in in_order], "wrong result lines, or out of order%s" % r)
        self.assert_recorded(r, [recorded])
        self.assertTrue(r.starting("KILLED: %s by `sh checks/two.sh`" % recorded), "does not name the check%s" % r)
        self.assertEqual(set(self.ran()[before:]), {"one", "three"}, "ran the wrong checks%s" % r)
        self.assert_summary(r, killed=4)

    def test_recorded_survivors_and_broken_patches_still_fail_a_rest_run(self):
        files = {"src/value.txt": "old=1\n", "src/unwatched.txt": "colour=red\n"}
        files.update(self.check("value", "grep -qx value=1 src/value.txt"))
        self.build(files, [requirement("app-01", ["value"]), requirement("app-02", ["value"])], {
            "app-01": {"missed": {"src/unwatched.txt": "colour=blue\n"}},
            "app-02": {"no-longer-applies": {"src/value.txt": "old=2\n"}}})
        self.commit({"src/value.txt": "value=1\n"})
        for rid in ("app-01", "app-02"):
            self.patch(rid, "caught", {"src/value.txt": "value=2\n"})
        self.commit()
        self.assert_exit(self.violations("app-01", "app-02"), 1)
        ran = self.ran()

        r = self.violations("app-01", "--rest")
        self.assert_exit(r, 1)
        self.assert_results(r, killed=[patch_path("app-01", "caught")], survived=[patch_path("app-01", "missed")])
        self.assert_recorded(r, [patch_path("app-01", "caught"), patch_path("app-01", "missed")])
        self.assert_summary(r, killed=1, survived=1)

        self.assertEqual(self.ran(), ran, "a check ran%s" % r)

        r = self.violations("app-02", "--rest")
        self.assert_exit(r, 1)
        self.assert_results(r, killed=[patch_path("app-02", "caught")],
                            broken=[patch_path("app-02", "no-longer-applies")])
        self.assert_recorded(r, [patch_path("app-02", "caught")])  # the broken one was tried again
        self.assert_summary(r, killed=1, broken=1)

    def test_rest_tries_again_after_a_check_failed_on_the_real_code(self):
        flaky = os.path.join(self.tmp, "flaky")
        files = {"src/value.txt": "value=1\n"}
        files.update(self.check("value", "[ ! -e '%s' ] && grep -qx value=1 src/value.txt" % flaky))
        self.build(files, [requirement("app-01", ["value"])],
                   {"app-01": {"value-is-2": {"src/value.txt": "value=2\n"}}})
        path = patch_path("app-01", "value-is-2")
        open(flaky, "w").close()
        r = self.violations("app-01")
        self.assert_exit(r, 1)
        self.assert_results(r, broken=[path])
        os.remove(flaky)
        r = self.violations("app-01", "--rest")
        self.assert_exit(r, 0)
        self.assert_results(r, killed=[path])
        self.assert_recorded(r, [])

    def test_rest_does_not_reuse_a_result_made_with_another_timeout(self):
        self.values({"value-is-2": "2"})
        self.assert_exit(self.violations("app-01", "--timeout", "50"), 0)
        before = len(self.ran())
        r = self.violations("app-01", "--timeout", "40", "--rest")
        self.assert_exit(r, 0)
        self.assert_recorded(r, [])
        self.assertEqual(self.tried(before), ["value=2"], "did not try the patch again%s" % r)
        before = len(self.ran())
        r = self.violations("app-01", "--timeout", "40", "--rest")  # now there is one made with this timeout
        self.assert_exit(r, 0)
        self.assert_recorded(r, [patch_path("app-01", "value-is-2")])
        self.assertEqual(self.ran()[before:], [], "a check ran%s" % r)

    def test_rest_goes_with_security_changed_and_all(self):
        self.three_parts(security=("app-01",))
        self.commit({"src/one/notes.txt": "new notes\n"})
        self.assert_exit(self.violations("app-01"), 0)
        ran, recorded = self.ran(), [patch_path("app-01", "first"), patch_path("app-01", "second")]

        r = self.violations("--security", "--rest")
        self.assert_exit(r, 0)
        self.assert_results(r, killed=recorded)
        self.assert_recorded(r, recorded)
        r = self.violations("--changed", "--rest")
        self.assert_selected(r, "app-01")
        self.assert_recorded(r, recorded)
        self.assertEqual(self.ran(), ran, "a check ran%s" % r)

        r = self.violations("--all", "--rest")
        self.assert_exit(r, 0)
        self.assert_results(r, killed=recorded + [patch_path("app-02", "first"), patch_path("app-03", "first")])
        self.assert_recorded(r, recorded)
        self.assertEqual(set(self.ran()[len(ran):]), {"two", "three"}, "ran the wrong checks%s" % r)

    def test_rest_after_a_stop_tries_only_the_patches_that_did_not_run(self):
        self.values({"a-quick": "2", "b-quick": "3", "c-slow": "slow-4", "d-slow": "slow-5"})
        quick = [patch_path("app-01", "a-quick"), patch_path("app-01", "b-quick")]
        slow = [patch_path("app-01", "c-slow"), patch_path("app-01", "d-slow")]
        open(self.slow, "w").close()
        r = self.violations("app-01", "--jobs", "1", "--limit", "4")
        self.assert_stopped(r, 4)
        self.assert_results(r, killed=quick, not_run=slow)
        os.remove(self.slow)
        before = len(self.ran())
        r = self.violations("app-01", "--jobs", "1", "--rest")
        self.assert_exit(r, 0)
        self.assert_results(r, killed=quick + slow)
        self.assert_recorded(r, quick)
        self.assertEqual(self.tried(before), ["value=slow-4", "value=slow-5"], "tried the wrong patches%s" % r)
        self.assert_summary(r, killed=4)
        lanes = [int(n) for n in re.findall(r"(?m)^\s+lane \d+: \d+ s, (\d+) patch", r.out)]
        self.assertEqual(sum(lanes), 2, "the times count patches that were not tried%s" % r)

    def test_a_stopped_rest_run_still_reports_the_recorded_results(self):
        self.values({"b-quick": "2"})
        self.assert_exit(self.violations("app-01"), 0)
        # One on each side of the recorded one. Not committed: a new commit would void its result.
        self.patch("app-01", "a-slow", {"src/value.txt": "value=slow-3\n"})
        self.patch("app-01", "c-slow", {"src/value.txt": "value=slow-4\n"})
        open(self.slow, "w").close()
        before = len(self.ran())
        r = self.violations("app-01", "--jobs", "1", "--limit", "2", "--rest")
        self.assert_stopped(r, 2)
        self.assert_results(r, killed=[patch_path("app-01", "b-quick")],
                            not_run=[patch_path("app-01", "a-slow"), patch_path("app-01", "c-slow")])
        self.assert_recorded(r, [patch_path("app-01", "b-quick")])
        self.assertNotIn("value=2", self.tried(before), "tried a patch that has a result%s" % r)
        for count in ("1 killed", "2 not run"):
            self.assertRegex(r.last, r"\b%s\b" % count, "the stopped summary has the wrong counts%s" % r)

    def test_rest_tries_every_patch_again_after_a_new_commit(self):
        self.values({"value-is-2": "2", "value-is-3": "3"})
        self.assert_exit(self.violations("app-01"), 0)
        self.commit({"README.txt": "nothing a requirement names\n"})
        before = len(self.ran())
        r = self.violations("app-01", "--rest")
        self.assert_exit(r, 0)
        self.assert_results(r, killed=[patch_path("app-01", "value-is-2"), patch_path("app-01", "value-is-3")])
        self.assert_recorded(r, [])
        self.assertEqual(self.tried(before), ["value=2", "value=3"], "tried the wrong patches%s" % r)

    def test_rest_tries_an_edited_patch_again(self):
        self.values({"value-is-2": "2", "value-is-3": "3"})
        self.assert_exit(self.violations("app-01"), 0)
        self.patch("app-01", "value-is-2", {"src/value.txt": "value=22\n"})  # not committed: same commit
        before = len(self.ran())
        r = self.violations("app-01", "--rest")
        self.assert_exit(r, 0)
        self.assert_results(r, killed=[patch_path("app-01", "value-is-2"), patch_path("app-01", "value-is-3")])
        self.assert_recorded(r, [patch_path("app-01", "value-is-3")])
        self.assertEqual(self.tried(before), ["value=22"], "tried the wrong patches%s" % r)

    # already true
    def test_without_rest_every_patch_is_tried_again(self):
        self.values({"value-is-2": "2", "value-is-3": "3"})
        self.assert_exit(self.violations("app-01"), 0)
        before = len(self.ran())
        r = self.violations("app-01")
        self.assert_exit(r, 0)
        self.assert_recorded(r, [])
        self.assertEqual(self.tried(before), ["value=2", "value=3"], "tried the wrong patches%s" % r)

    def test_rest_with_every_result_recorded_runs_no_check(self):
        self.values({"value-is-2": "2", "value-is-3": "3"})
        self.assert_exit(self.violations("app-01"), 0)
        ran, patches = self.ran(), [patch_path("app-01", "value-is-2"), patch_path("app-01", "value-is-3")]
        for _ in range(2):  # the results are still there after a run that only read them
            r = self.violations("app-01", "--rest")
            self.assert_exit(r, 0)
            self.assert_results(r, killed=patches)
            self.assert_recorded(r, patches)
            self.assert_summary(r, killed=2)
            self.assertEqual(self.ran(), ran, "a check ran%s" % r)

    def test_a_rest_run_leaves_the_times_of_recorded_patches_alone(self):
        files = {"src/value.txt": "value=1\n"}
        files.update(self.check("value", SLOW_TO_FAIL))
        self.build(files, [requirement("app-01", ["value"])],
                   {"app-01": {"value-is-2": {"src/value.txt": "value=2\n"}}})
        self.assert_exit(self.violations("app-01"), 0)
        self.assert_exit(self.violations("app-01", "--rest"), 0)
        r = self.violations("app-01", "--limit", "1")  # the estimate comes first, so the rest can be cut short
        m = re.search(r"(?m)^estimate: .*about (\d+) s", r.out)
        self.assertTrue(m, "no estimate, though the first run timed this patch%s" % r)
        self.assertGreaterEqual(int(m.group(1)), 1, "less than the check alone takes%s" % r)

    def test_rest_together_with_duplicates_is_a_usage_error(self):
        self.one_value()
        self.assert_usage_error(self.violations("--duplicates", "--rest"))
        self.assert_usage_error(self.violations("--duplicates", "app-01", "--rest"))

    def test_rest_together_with_copy_is_a_usage_error(self):
        self.one_value()  # --copy tests the working folder, which no recorded result describes
        self.assert_usage_error(self.violations("app-01", "--rest", "--copy"))

    def test_rest_without_a_selection_is_a_usage_error(self):
        self.one_value()
        self.assert_usage_error(self.violations("--rest"))


# ---------- H. a check's inputs ----------

class Inputs(HomeCase):

    NOT_READ = "no named check reads"

    def sides(self, patches):
        """Requirements that each name two checks, in this order: `docs` reads docs/page.txt and `src` reads
        src/value.txt, and both say so in `inputs`. No check reads other/unread.txt.
        patches: {requirement id: {patch name: the file it changes}}."""
        files = {f: "value=1\n" for f in ("docs/page.txt", "src/value.txt", "other/unread.txt")}
        files.update(self.check("docs", "grep -qx value=1 docs/page.txt"))
        files.update(self.check("src", "grep -qx value=1 src/value.txt"))
        inputs = {"docs": ["docs/**"], "src": ["src/**"]}
        self.build(files, [requirement(rid, ["docs", "src"], inputs=inputs) for rid in patches], {
            rid: {name: {path: "value=%d\n" % (n + 2)} for n, (name, path) in enumerate(mine.items())}
            for rid, mine in patches.items()})

    def assert_killer(self, r, path, check):
        self.assertTrue(r.starting("KILLED: %s by `sh checks/%s.sh`" % (path, check)),
                        "%s was not killed by %s%s" % (path, check, r))

    def test_inputs_must_be_a_list_of_patterns(self):
        files = {"src/value.txt": "value=1\n"}
        files.update(self.check("value", "grep -qx value=1 src/value.txt"))
        req = requirement("app-01", ["value"], inputs={"value": ["src/**"]})
        self.build(files, [req], {"app-01": {"value-is-2": {"src/value.txt": "value=2\n"}}})
        r = self.finish(self.start("files"))
        self.assert_exit(r, 0)
        for level in ("test", "measurement"):
            req["enforced_by"][0].update(level=level, limit="1 s")
            for wrong in ([], "src/**", [""], ["src/**", 3], None):
                req["enforced_by"][0]["inputs"] = wrong
                self.write({"requirements.json": json.dumps([req])})
                r = self.finish(self.start("files"))
                self.assertEqual(r.code, 1, "accepted inputs %s on a %s%s" % (json.dumps(wrong), level, r))
                said = [line for line in r.starting("FAIL: ") if "app-01" in line and "inputs" in line]
                self.assertEqual(len(said), 1, "no error about inputs %s%s" % (json.dumps(wrong), r))
        r = self.finish(self.start("violations", "app-01"), valid=False)
        self.assert_exit(r, 1)
        self.assertEqual(self.ran(), [], "a check ran%s" % r)

    def test_inputs_patterns_that_could_match_differently_from_git_are_refused(self):
        files = {"src/value.txt": "value=1\n"}
        files.update(self.check("value", "grep -qx value=1 src/value.txt"))
        plain = ["Cargo.lock", "src", "src/", "src/**", "src/*.txt", "src/?.txt", "**/value.txt", ".config/a b:c.txt"]
        req = requirement("app-01", ["value"], inputs={"value": plain})
        self.build(files, [req], {"app-01": {"value-is-2": {"src/value.txt": "value=2\n"}}})
        self.assert_exit(self.finish(self.start("files")), 0)
        for wrong in ("src/[ab].txt", "src/a].txt", "src/\\*.txt", "src/{a,b}.txt", "src/a}.txt", "/src/**", "./src/**",
                      "../app/src/**", ":(glob)src/**", ":!src"):
            req["enforced_by"][0]["inputs"] = ["src/**", wrong]
            self.write({"requirements.json": json.dumps([req])})
            r = self.finish(self.start("files"))
            self.assertEqual(r.code, 1, "accepted the inputs pattern %s%s" % (wrong, r))
            said = [line for line in r.starting("FAIL: ") if "app-01" in line and "inputs" in line]
            self.assertEqual(len(said), 1, "expected one error about the inputs pattern %s%s" % (wrong, r))
        r = self.finish(self.start("violations", "app-01"), valid=False)
        self.assert_exit(r, 1)
        self.assertEqual(self.ran(), [], "a check ran%s" % r)

    def test_a_check_is_not_run_for_a_patch_that_does_not_touch_its_inputs(self):
        self.sides({"app-01": {"docs-break": "docs/page.txt", "src-breaks": "src/value.txt"}})
        r = self.violations("app-01")
        self.assert_exit(r, 0)
        self.assert_results(r, killed=[patch_path("app-01", "docs-break"), patch_path("app-01", "src-breaks")])
        self.assert_killer(r, patch_path("app-01", "docs-break"), "docs")
        self.assert_killer(r, patch_path("app-01", "src-breaks"), "src")
        self.assertEqual(sorted(self.ran()), ["docs", "docs", "src", "src"],
                         "expected each check once on the real code and once on its own patch%s" % r)

    def test_inputs_match_files_the_way_git_glob_patterns_do(self):
        # Every check passes on every patch, so each one runs for all the patches it is not kept from.
        paths = ["Cargo.lock", "app/Cargo.lock", "app/src/main.txt", "app/src/ui/view.txt", "core/deep/lib.txt",
                 "core/lib.txt"]
        inputs = {"tree": ["core/**"], "segment": ["app/src/*.txt"], "exact": ["Cargo.lock"], "folder": ["app/src"],
                  "several": ["core/*.txt", "**/Cargo.lock"]}
        reads = {"tree": ["core/deep/lib.txt", "core/lib.txt"], "segment": ["app/src/main.txt"],
                 "exact": ["Cargo.lock"], "folder": ["app/src/main.txt", "app/src/ui/view.txt"],
                 "several": ["Cargo.lock", "app/Cargo.lock", "core/lib.txt"], "undeclared": paths}
        files = {path: "value=1\n" for path in paths}
        for name in reads:  # logs the check with the file the patch changed
            files.update(self.check(name, "for f in %s; do grep -q value=2 $f && echo %s:$f >> '%s'; done; exit 0"
                                    % (" ".join(paths), name, self.ran_log)))
        self.build(files, [requirement("app-01", list(reads), inputs=inputs)],
                   {"app-01": {"p%d" % n: {path: "value=2\n"} for n, path in enumerate(paths)}})
        r = self.violations("app-01")
        self.assert_exit(r, 1)
        self.assert_results(r, survived=[patch_path("app-01", "p%d" % n) for n in range(len(paths))])
        self.assertNotIn(self.NOT_READ, r.out, "`undeclared` is run for every patch%s" % r)
        self.assertEqual(sorted(w for w in self.ran() if ":" in w),
                         sorted("%s:%s" % (name, path) for name, mine in reads.items() for path in mine),
                         "the wrong checks ran for a patch%s" % r)

    def test_a_patch_touches_the_files_it_adds_deletes_moves_or_makes_executable(self):
        odd = "src/le caf\u00e9.txt"
        files = {"src/deleted.txt": "here\n", "src/moved.txt": "one\ntwo\nthree\n", "src/run.txt": "run\n",
                 odd: "value=1\n", "docs/page.txt": "page\n"}
        files.update(self.check("idle", "exit 0"))
        files.update(self.check("reads", "test -f src/deleted.txt && test -f src/moved.txt && test ! -e src/added.txt "
                                         "&& test ! -x src/run.txt && grep -qx value=1 '%s'" % odd))
        self.build(files, [requirement("app-01", ["idle", "reads"], inputs={"idle": ["docs/**"], "reads": ["src/**"]})],
                   {})

        def in_home(path):
            return os.path.join(self.home, path)

        def move_away():
            os.mkdir(in_home("away"))
            os.rename(in_home("src/moved.txt"), in_home("away/moved.txt"))

        changes = {
            "adds": lambda: self.write({"src/added.txt": "new\n"}),
            "deletes": lambda: os.remove(in_home("src/deleted.txt")),
            "makes-executable": lambda: os.chmod(in_home("src/run.txt"), 0o755),
            "moves-away": move_away,
            "odd-name": lambda: self.write({odd: "value=2\n"})}
        diffs = {}
        for name, change in changes.items():
            change()
            self.git("add", "-A")
            diffs[patch_path("app-01", name)] = self.git("diff", "--cached", "-M")
            self.git("reset", "-q", "--hard")
        self.commit(diffs)
        r = self.violations("app-01")
        self.assert_exit(r, 0)
        self.assert_results(r, killed=list(diffs))
        self.assertEqual(self.ran(), ["reads"] * 6, "expected `reads` for all of them and `idle` for none%s" % r)

    def test_the_killer_is_the_first_check_that_fails_among_those_run(self):
        files = {"src/value.txt": "value=1\n"}
        for name in ("first", "second", "third"):
            files.update(self.check(name, "grep -qx value=1 src/value.txt"))
        # `first` would catch the patch too, but says it reads something else.
        req = requirement("app-01", ["first", "second", "third"], inputs={"first": ["docs/**"], "second": ["src/*"]})
        req["enforced_by"][0].update(level="measurement", limit="1 s")
        self.build(files, [req], {"app-01": {"value-is-2": {"src/value.txt": "value=2\n"}}})
        r = self.violations("app-01")
        self.assert_exit(r, 0)
        self.assert_killer(r, patch_path("app-01", "value-is-2"), "second")
        self.assertEqual(sorted(self.ran()), ["second", "second", "third"],
                         "expected `second` and `third` on the real code and only `second` on the patch%s" % r)

    def test_a_patch_no_named_check_reads_is_a_survivor(self):
        self.sides({"app-01": {"nobody-reads": "other/unread.txt", "src-breaks": "src/value.txt"}})
        r = self.violations("app-01")
        self.assert_exit(r, 1)
        unread = patch_path("app-01", "nobody-reads")
        self.assert_results(r, survived=[unread], killed=[patch_path("app-01", "src-breaks")])
        self.assertIn(self.NOT_READ, r.starting("SURVIVED: %s" % unread)[0], "does not say why%s" % r)
        self.assert_summary(r, killed=1, survived=1)
        self.assertEqual(self.ran(), ["src", "src"], "a check ran for the patch none of them reads%s" % r)

    def test_an_alone_check_is_not_run_for_a_patch_that_does_not_touch_its_inputs(self):
        names = ("early", "timing", "late")
        files = {"src/%s.txt" % n: "value=1\n" for n in names}
        for n in names:
            files.update(self.check(n, "grep -qx value=1 src/%s.txt" % n))
        self.build(files, [requirement("app-01", names, alone=("timing",),
                                       inputs={n: ["src/%s.txt" % n] for n in names})], {"app-01": {
            "a-late": {"src/late.txt": "value=2\n"},
            "b-timing": {"src/timing.txt": "value=2\n"},
            "c-early-and-timing": {"src/early.txt": "value=2\n", "src/timing.txt": "value=3\n"}}})
        r = self.violations("app-01", "--jobs", "2")
        self.assert_exit(r, 0)
        for name, check in (("a-late", "late"), ("b-timing", "timing"), ("c-early-and-timing", "early")):
            self.assert_killer(r, patch_path("app-01", name), check)
        self.assertEqual(self.ran().count("timing"), 2, "expected the real code and b-timing only%s" % r)
        runs = re.findall(r"(?m)^\s+alone `sh checks/timing\.sh`: \d+ s, (\d+) runs?", r.out)
        self.assertEqual(runs, ["2"], "the times count runs that did not happen%s" % r)

    def test_a_check_no_selected_patch_touches_does_not_run_at_all(self):
        self.sides({"app-01": {"src-breaks": "src/value.txt"}, "app-02": {"docs-break": "docs/page.txt"},
                    "app-03": {"nobody-reads": "other/unread.txt"}})
        r = self.violations("app-01")
        self.assert_exit(r, 0)
        self.assertEqual(self.ran(), ["src", "src"], "ran a check no patch touches%s" % r)
        r = self.violations("app-02")
        self.assert_exit(r, 0)
        self.assertEqual(self.ran()[2:], ["docs", "docs"], "ran a check no patch touches%s" % r)
        r = self.violations("app-03")
        self.assert_exit(r, 1)
        self.assert_summary(r, killed=0, survived=1)
        self.assertEqual(self.ran()[4:], [], "ran a check no patch touches%s" % r)

    def test_every_check_runs_the_checks_whatever_their_inputs_say(self):
        files = {"src/value.txt": "value=1\n", "src/notes.txt": "notes\n"}
        files.update(self.check("value", "grep -qx value=1 src/value.txt"))
        # The check reads src/value.txt but says it reads something else, so its inputs hide a kill.
        self.build(files, [requirement("app-01", ["value"], inputs={"value": ["docs/**"]})], {"app-01": {
            "hidden": {"src/value.txt": "value=2\n"}, "missed": {"src/notes.txt": "other notes\n"}}})
        hidden, missed = patch_path("app-01", "hidden"), patch_path("app-01", "missed")
        self.assert_usage_error(self.violations("--every-check"))  # it selects nothing by itself
        r = self.violations("app-01")
        self.assert_exit(r, 1)
        self.assert_results(r, survived=[hidden, missed])
        self.assertEqual(self.ran(), [], "a check ran for a patch it does not read%s" % r)
        r = self.violations("app-01", "--every-check")
        self.assert_exit(r, 1)
        self.assert_results(r, killed=[hidden], survived=[missed])
        self.assertNotIn(self.NOT_READ, r.out, "judged by the inputs, not by the check%s" % r)
        self.assertEqual(self.ran(), ["value"] * 3, "expected the real code and both patches%s" % r)
        self.assertNotRegex(r.out, r"(?m)^\s+skipped: ", "nothing was skipped%s" % r)

    def test_changing_a_checks_inputs_voids_its_recorded_results(self):
        self.sides({"app-01": {"src-one": "src/value.txt", "src-two": "src/value.txt"}})
        self.assert_exit(self.violations("app-01"), 0)
        both = ["src-one", "src-two"]
        self.assert_report(self.violations("--duplicates", "app-01"), [both])
        reqs = json.loads(self.read("requirements.json"))
        reqs[0]["enforced_by"][1]["inputs"] = ["src/value.txt"]
        self.write({"requirements.json": json.dumps(reqs)})  # not committed, so only the inputs can void them
        self.assert_report(self.violations("--duplicates", "app-01"), [], no_result=both)
        before = len(self.ran())
        r = self.violations("app-01", "--rest")
        self.assert_exit(r, 0)
        self.assert_recorded(r, [])
        self.assertEqual(self.ran()[before:], ["src"] * 3, "did not try the patches again%s" % r)

    def test_rest_does_not_mix_results_made_with_and_without_every_check(self):
        self.sides({"app-01": {"src-breaks": "src/value.txt"}, "app-02": {"src-breaks": "src/value.txt"}})
        self.assert_exit(self.violations("app-01"), 0)
        before = len(self.ran())
        r = self.violations("app-01", "--every-check", "--rest")
        self.assert_exit(r, 0)
        self.assert_recorded(r, [])
        self.assertEqual(sorted(self.ran()[before:]), ["docs", "docs", "src", "src"], "did not run every check%s" % r)
        before = len(self.ran())
        r = self.violations("app-01", "--every-check", "--rest")  # now there is a result of the same kind
        self.assert_exit(r, 0)
        self.assert_recorded(r, [patch_path("app-01", "src-breaks")])
        self.assertEqual(self.ran()[before:], [], "a check ran%s" % r)

        self.assert_exit(self.violations("app-02", "--every-check"), 0)
        before = len(self.ran())
        r = self.violations("app-02", "--rest")
        self.assert_exit(r, 0)
        self.assert_recorded(r, [])
        self.assertEqual(self.ran()[before:], ["src", "src"], "did not try the patch again%s" % r)

    def test_times_counts_the_check_runs_skipped_for_their_inputs(self):
        self.sides({"app-01": {"src-breaks": "src/value.txt", "src-breaks-too": "src/value.txt",
                               "nobody-reads": "other/unread.txt"}})
        r = self.violations("app-01")
        self.assert_exit(r, 1)
        found = [re.match(r"^\s+skipped: (\d+) check runs whose inputs the patch does not touch", line)
                 for line in (r.times() or [])]
        # `docs` for the two src patches, and both checks for the patch none of them reads.
        self.assertEqual([m.group(1) for m in found if m], ["4"], "wrong skipped: line%s" % r)
        self.assertTrue(r.times()[-1].strip().startswith("total: "), "the block does not end with a total%s" % r)


def run_one(test, name):
    """Runs one test. Returns what went wrong, or an empty string."""
    result, began = unittest.TestResult(), time.monotonic()
    test.run(result)
    trouble = "".join("%s\n%s" % (name, text) for _, text in result.failures + result.errors)
    print("%s: %s (%.1f s)\n" % ("FAIL" if trouble else "ok", name, time.monotonic() - began), end="", flush=True)
    return trouble


def main(names):
    tests = {}
    for case in (Selection, TimeLimit, Changed, Times, Duplicates, WarmCopies, Rest, Inputs):
        for name in unittest.defaultTestLoader.getTestCaseNames(case):
            if name in tests:
                raise SystemExit("two tests are named %s" % name)
            tests[name] = case
    unknown = [n for n in names if n not in tests]
    if unknown:
        print("no test named %s" % ", ".join(unknown), file=sys.stderr)
        return 2
    began = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(AT_ONCE) as pool:
        trouble = [t for t in pool.map(lambda n: run_one(tests[n](n), n), names or tests) if t]
    print("".join("\n" + t for t in trouble))
    print("%d tests in %.1f s: %s" % (len(names or tests), time.monotonic() - began,
                                     "%d failed" % len(trouble) if trouble else "ok"))
    return 1 if trouble else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
