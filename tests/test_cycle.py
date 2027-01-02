import contextlib
import io
import json
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from parallax import cycle, runs
from parallax.__main__ import main

HERE = Path(__file__).resolve().parent
EFFECT = "button Clear: shows window 'Confirm'"
OTHER = "button Save: shows window 'Saved'"


def batch(works, app="garden", count=8, clues=()):
    return [runs.Run(app, "runs", {cycle.ALIVE: True, "its event loop runs": True, EFFECT: works,
                                   "button Clear: goes on": True, OTHER: True}, list(clues)) for _ in range(count)]


class Decisions(unittest.TestCase):
    def setUp(self):
        self.ref, self.old, self.new = batch(True), batch(False), batch(True)
        self.target = cycle.plan(self.ref, self.old)[0][0]

    def result(self):
        return cycle.assess(self.target, self.ref, self.old, self.new, 8)["outcome"]

    def test_does_not_reward_launch_or_disappearing_symptom(self):
        for run in self.old:
            run.causes = ["missing symbol: foo"]
        self.assertFalse(cycle.plan(self.ref, self.ref)[0])
        self.new = batch(False)
        self.assertEqual(self.result(), "no gain")

    def test_counts_distinct_apps_with_a_shared_clue(self):
        clue = "exception foo (in button Clear)"
        actual = batch(False, "z", clues=[clue, clue]) + batch(False, "b", clues=[clue]) + self.old
        targets, blocked = cycle.plan(self.ref + batch(True, "z") + batch(True, "b"), actual)
        self.assertEqual(([t.shared for t in targets], blocked), ([2, 2, 0], []))

    def test_guard_app_loses_one_run(self):
        self.old += batch(True, "guard")
        self.new += batch(True, "guard")
        self.new[-1].facts[OTHER] = False
        self.assertEqual(self.result(), "regression")

    def test_does_not_count_partial_repair_or_broken_run(self):
        self.new[-1].facts[EFFECT] = False
        self.assertEqual(self.result(), "intermittent")
        self.new[-1].complete = False
        self.assertEqual(self.result(), "inconclusive")
        self.assertEqual(cycle.plan(self.ref, self.new), ([], ["garden"]))

    def test_missing_guard_and_shifted_baseline(self):
        self.old[0].facts[EFFECT] = True
        self.assertEqual(self.result(), "baseline changed")
        self.old += batch(True, "absent")
        self.assertEqual(self.result(), "inconclusive")

    def test_reference_must_be_reproducible(self):
        self.ref[0].facts[EFFECT] = False
        self.assertFalse(cycle.plan(self.ref, self.old)[0])
        self.ref[1].version = "other"
        with self.assertRaises(ValueError):
            cycle.plan(self.ref, self.old)

    def test_first_sight_does_not_count_every_message_as_a_blocker(self):
        a = [runs.Run(app, "old", {"works at first sight": app == "good"},
                      ["missing symbol: a", "missing symbol: b", "ends: an empty window"])
             for app in ("one", "two", "good") for _ in range(3)]
        report = cycle.triage(a)
        self.assertEqual(report["always_failed"], ["one", "two"])
        self.assertEqual(len(report["leads"]), 1)
        self.assertEqual(report["leads"][0]["also_succeeded"], ("good",))
        self.assertEqual(len(report["leads"][0]["clues"]), 2)

    def test_wrong_action_or_exit_does_not_win(self):
        self.new[0].facts["button Clear: goes on"] = False
        self.assertNotEqual(self.result(), "ready for review")
        self.new = batch(True)
        self.new[0].facts[cycle.ALIVE] = False
        self.assertNotEqual(self.result(), "ready for review")

    def test_recorded_garden_controls(self):
        for i in range(4):
            base = HERE.parent / "examples/planted"
            clean, damaged = (runs.load(base / f"{i}-{side}.jsonl") for side in ("before", "after"))
            reference = runs.load(base / "0-before.jsonl")
            targets, blocked = cycle.plan(reference, damaged)
            self.assertFalse(blocked)
            self.assertEqual(bool(targets), bool(i))
            if targets:
                self.assertEqual(cycle.assess(targets[0], reference, damaged, clean, 8)["outcome"], "ready for review")
                self.assertEqual(cycle.assess(targets[0], reference, damaged, damaged, 8)["outcome"], "no gain")


def git(at, *args):
    return subprocess.run(["git", "-C", at, "-c", "user.name=test", "-c", "user.email=test@localhost",
                           "-c", "protocol.file.allow=always", *args], check=True, capture_output=True, text=True).stdout


class RoundTrip(unittest.TestCase):
    def test_git_submodule_build_retry_and_interleaved_application_runs(self):
        # Real child processes, runner, Git submodule, trial and comparison. A script stands in for the coding agent.
        with tempfile.TemporaryDirectory() as path:
            root = Path(path).resolve()
            source, part, app = root / "source tree", root / "part", root / "garden"
            for folder in (source, part):
                folder.mkdir()
                git(folder, "init", "-q")
            app.touch()
            layer = (HERE / "standin.py").read_text().replace('sys.argv[1] + ".json"', 'sys.argv[0] + ".json"')
            (part / "layer.py").write_text(layer)
            broken = json.dumps({"functions": {"button Clear": [], "button Save": ["shows window 'Saved'"]}})
            (part / "layer.py.json").write_text(broken)
            git(part, "add", ".")
            git(part, "commit", "-qm", "original")
            git(source, "submodule", "add", "-q", str(part), "component")
            git(source, "commit", "-qm", "uses component")
            ref, out = root / "ref.jsonl", root / "result"
            for r in batch(True, count=3):
                runs.append(ref, r)
            library = root / "explore.dylib"
            library.touch()
            if sys.platform == "darwin":
                subprocess.run(["clang", "-dynamiclib", "-arch", "arm64", "-arch", "x86_64", "-x", "c", "/dev/null", "-o", library], check=True)
            agent = root / "agent.py"
            agent.write_text("""import sys, json
from pathlib import Path
prompt = sys.stdin.read()
assert "button Clear" in prompt
file = Path("component/layer.py.json")
actions = json.loads(file.read_text())["functions"]
assert actions["button Clear"] == []
actions["button Clear"] = ["shows window 'Confirm'"] if "no gain" in prompt else ["shows other"]
file.write_text(json.dumps({"functions": actions}))
""")
            python = shlex.quote(sys.executable)
            opts = ["cycle", str(app), "--reference", str(ref), "--folder", str(out), "--source", str(source),
                    "--before", f"/usr/bin/env {{environment}} {python} {shlex.quote(str(part / 'layer.py'))} {{executable}}",
                    "--after", f"/usr/bin/env {{environment}} {python} '{{source}}/component/layer.py' {{executable}}",
                    "--agent", f"{python} {shlex.quote(str(agent))}", "--attempts", "2",
                    "--build", "test -f component/layer.py", "--rounds", "4", "--seconds", "2"]
            with patch("parallax.build.explorer", return_value=library), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(opts), 0)
                self.assertEqual(main(opts), 3)  # no reusing old evidence
            for i, outcome in enumerate(("no gain", "ready for review"), 1):
                attempt = out / f"attempt-{i}"
                self.assertEqual(json.loads((attempt / "result.json").read_text())["outcome"], outcome)
                self.assertIn("component/layer.py.json", (attempt / "change.patch").read_text())
                self.assertEqual(len(runs.load(attempt / "after.jsonl")), 4)
            # The saved patch must work on a second, fresh checkout without an agent.
            replay = root / "replayed"
            again = opts[:]
            again[again.index(str(out))] = str(replay)
            i = again.index("--agent")
            again[i:i + 2] = ["--patch", str(out / "attempt-2/change.patch")]
            with patch("parallax.build.explorer", return_value=library), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(again), 0)
            self.assertEqual((source / "component/layer.py.json").read_text(), broken)
            self.assertEqual(git(source, "status", "--porcelain"), "")
