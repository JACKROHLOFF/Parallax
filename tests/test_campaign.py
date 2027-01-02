import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from parallax import campaign, mend
from tests.test_mend import Lab, git

A, B, C, GUARD = [f"external/part/tests/{name}.m" for name in ("aaa", "bbb", "ccc", "guard")]
SRC = "src/external/part/add.m"


class Checks(mend.Measure):
    def __init__(self, lab, extra=0):
        super().__init__(lab)
        self.extra = extra
        self.keys = {A: "first", B: "second", C: "first", GUARD: "baseline"}
        self.keys.update({f"external/part/tests/extra{i}.m": "first" for i in range(extra)})

    def some(self, names):
        text = (self.lab.source / SRC).read_text()
        return {n: ("ok", "") if self.keys[n] in text else ("fails", "wrong behavior") for n in names}

    def all_tests(self):
        return {n: status for n, (status, _) in self.some(self.keys).items()}

    def calls(self, group):
        text = (self.lab.source / SRC).read_text()
        return {str(n) for n in range(16500 if self.extra else 1)} | ({"gain"} if "first" in text and "forget" not in text else set())


class Campaign(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        work = Path(folder.name).resolve()
        self.top, self.out = work / "test tree", work / "evidence"
        part = work / "part"
        (part / "tests").mkdir(parents=True)
        self.top.mkdir()
        for repo in (self.top, part):
            git(repo, "init", "-q")
        for path in (A, B, C, GUARD):
            (part / "tests" / Path(path).name).write_text("a real test goes here\n")
        (part / "add.m").write_text("baseline\n")
        git(part, "add", ".")
        git(part, "commit", "-qm", "base")
        git(self.top, "submodule", "-q", "add", str(part), "src/external/part")
        git(self.top, "commit", "-qm", "top")
        self.lab = Lab(self.top, work)

    def batch(self, agent, budget=1, resume=False, extra=0, **kwargs):
        log = campaign.run(Checks(self.lab, extra), agent, self.out, budget, resume=resume, say=lambda _: None, **kwargs)
        self.assertEqual(git(self.top, "status", "--porcelain"), "")
        self.assertEqual((self.top / SRC).read_text(), "baseline\n")
        self.assertEqual(json.loads((self.out / "campaign.json").read_text()), log)
        return log

    def test_two_calls_cover_a_large_queue_and_resume_in_a_submodule(self):
        agent = f"if grep -q first {SRC}; then echo second; else echo first; fi >> {SRC}"
        log = self.batch(agent, extra=1024)
        self.assertEqual(log["queue"], [B])
        self.assertEqual(len(log["history"][0]["gained"]), 1026)
        self.assertEqual(log["initial_matches"], 33000)
        log = self.batch(agent, budget=4, resume=True, extra=1024)
        self.assertEqual((log["calls"], log["queue"]), (2, []))
        self.assertEqual(len(mend.State(**log["state"]).passing), 1028)
        git(self.top, "apply", str(self.out / log["patch"]))
        self.assertEqual((self.top / SRC).read_text(), "baseline\nfirst\nsecond\n")

    def test_new_test_gain_and_new_call_gain_are_protected(self):
        start = self.batch(f"echo first >> {SRC}")
        rejected = self.batch(f"echo baseline second > {SRC}", resume=True)
        self.assertEqual(rejected["patch"], start["patch"])
        self.assertEqual(rejected["history"][-1]["outcome"], "repaired, but others are lost")
        self.assertEqual(rejected["state"]["tests"][B], "fails")

    def test_regression_feedback_recovers_while_preserving_the_seed(self):
        self.batch(f"echo first >> {SRC}")
        agent = f"""if grep -q 'recorded calls regressed'; then echo second; else echo second forget; fi >> {SRC}"""
        log = self.batch(agent, budget=2, resume=True)
        self.assertEqual([r["outcome"] for r in log["history"]], ["repaired", "repaired, but others are lost", "repaired"])
        self.assertNotIn("forget", (self.out / log["patch"]).read_text())

    def test_replay_catches_a_false_positive(self):
        with patch.object(campaign, "replay", return_value=Checks(self.lab).state()):
            log = self.batch(f"echo first >> {SRC}")
        self.assertIsNone(log["patch"])
        self.assertEqual(log["history"][0]["outcome"], "still fails")

    def test_no_answer_preserves_the_queue(self):
        log = self.batch("exit 2", budget=10)
        self.assertEqual((log["calls"], log["queue"]), (1, [A, B, C]))

    def test_changed_patch_and_revision_are_refused(self):
        log = self.batch(f"echo first >> {SRC}")
        (self.out / log["patch"]).write_text("bad")
        with self.assertRaisesRegex(ValueError, "patch changed"):
            self.batch("true", resume=True)
        git(self.top, "commit", "--allow-empty", "-qm", "revision")
        with self.assertRaisesRegex(ValueError, "source or lab"):
            self.batch("true", resume=True)

    def test_staged_agent_file_does_not_survive_rejection(self):
        self.batch("echo junk > new.c && git add new.c")
        self.assertFalse((self.top / "new.c").exists())

    def test_limits_and_existing_results(self):
        with self.assertRaisesRegex(ValueError, "positive"):
            self.batch("true", budget=0)
        self.batch("true")
        with self.assertRaisesRegex(ValueError, "exists"):
            self.batch("true")

    def test_resume_retries_a_failed_edit_with_measured_feedback(self):
        first = self.batch(f"echo wrong >> {SRC}")
        self.assertEqual(first["queue"][0], A)
        result = self.batch(f"grep -q 'wrong behavior' && echo first >> {SRC}", resume=True)
        self.assertEqual(result["queue"], [B])
        self.assertEqual(result["calls"], 2)

    def test_shared_diagnostic_goes_first_then_different_causes(self):
        said = {B: "-[Thing foo]: unrecognized selector sent to 0x111",
                C: "-[Thing foo]: unrecognized selector sent to 0x222"}
        self.assertEqual(campaign.prioritized([A, B, C], said), [B, A, C])

    def test_cli_takes_no_manual_list_of_targets(self):
        from parallax import __main__ as cli
        with patch.object(cli.fast, "Lab", return_value=self.lab), patch.object(mend, "Measure", return_value=Checks(self.lab)):
            status = cli.main(["fast", "campaign", "--budget", "1", "--out", str(self.out),
                               "--agent", f"echo first second >> {SRC}"])
        self.assertEqual(status, 0)
        self.assertEqual(json.loads((self.out / "campaign.json").read_text())["calls"], 1)

    def test_failed_agent_cannot_promote_partial_work(self):
        log = self.batch(f"echo first >> {SRC}; exit 2", budget=4)
        self.assertEqual(log["calls"], 1)
        self.assertIsNone(log["patch"])
        self.assertEqual(log["queue"][0], A)

    def test_concurrent_campaign_cannot_touch_same_checkout(self):
        import fcntl
        import os
        fd = os.open(self.top, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX)
        with self.assertRaisesRegex(ValueError, "another campaign"):
            self.batch("true")
