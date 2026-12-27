import random
import unittest

from parallax import verdict
from parallax.runs import Run


def side(version, runs, **apps):
    """APPS: name={fact: how often it holds}"""
    chance = random.Random(f"{version}{runs}{sorted(apps)}")
    return [Run(app, version, {fact: chance.random() < rate for fact, rate in facts.items()}) for app, facts in apps.items() for _ in range(runs)]


class Verdict(unittest.TestCase):
    def test_a_clear_loss_is_named_and_a_clear_gain(self):
        account = verdict.compare(side("old", 8, a={"window": 1, "menu": 0}), side("new", 8, a={"window": 0, "menu": 1}), wanted=frozenset("a"))
        self.assertEqual((account.facts["worse"], account.facts["better"]), ([("a", "window")], [("a", "menu")]))
        self.assertEqual(account.verdict(), "harmful")

    def test_too_few_runs_leave_the_question_open(self):
        account = verdict.compare(side("old", 2, a={"window": 1}), side("new", 1, a={"window": 0}))
        self.assertEqual(account.facts["open"], [("a", "window")])

    def test_one_failure_among_many_is_no_verdict(self):
        self.assertIn(verdict.classify([True] * 10, [True] * 9 + [False]), ("open", "held"))

    def test_what_never_held_is_neither_kept_nor_lost(self):
        self.assertEqual(verdict.classify([False] * 9, [False] * 9), "never held")

    def test_a_fact_that_is_no_longer_reached_counts_as_lost(self):
        new = [Run("a", "new", {}) for _ in range(8)]
        self.assertEqual(verdict.compare(side("old", 8, a={"window": 1}), new).facts["worse"], [("a", "window")])

    def test_nothing_is_dropped_in_silence(self):
        broken = [Run("b", "new", trouble="download failed")]
        account = verdict.compare(side("old", 3, a={"x": 1}, b={"y": 1, "z": 1}), side("new", 3, a={"x": 1}) + broken)
        self.assertEqual(account.total, 3)
        self.assertEqual(account.not_measured, {"b": "download failed"})

    def test_nothing_measured_is_not_no_change(self):
        self.assertEqual(verdict.compare(side("old", 3, a={"x": 1}), [Run("a", "new", trouble="no")]).verdict(), "open")

    def test_a_cause_that_is_gone_is_progress_though_the_application_still_fails(self):
        old = [Run("a", "old", {"window": False}, ["missing symbol: _one"]) for _ in range(3)]
        new = [Run("a", "new", {"window": False}, ["missing symbol: _two"]) for _ in range(3)]
        account = verdict.compare(old, new)
        self.assertEqual((account.causes_gone, account.causes_new), ({"a": ["missing symbol: _one"]}, {"a": ["missing symbol: _two"]}))

    def test_many_applications_prove_together_what_none_proves_alone(self):
        apps = [f"a{number}" for number in range(14)]
        old, new = side("old", 3, **{app: {"window": 0} for app in apps}), side("new", 3, **{app: {"window": 1} for app in apps})
        account = verdict.compare(old, new)
        self.assertEqual((account.verdict(), account.facts["better"], account.leaning["better"]), ("better", [], sorted(apps)))
        self.assertEqual(verdict.compare(new, old).verdict(), "harmful")

    def test_applications_that_come_and_go_dont_lean(self):
        wrong = 0
        for seed in range(200):
            chance = random.Random(seed)
            draw = lambda version, count: [Run(f"a{app}", version, {"window": chance.random() < 0.5}) for app in range(40) for _ in range(count)]
            wrong += verdict.compare(draw("old", 2), draw("new", 3)).verdict() in ("better", "harmful")
        self.assertLessEqual(wrong, 2)

    def test_a_run_that_was_cut_short_favours_no_side(self):
        """Nothing changed. As the explorer writes it: effects only when they were seen, so half of a run mustn't look like nothing but successes."""

        def run(chance, app, version, short, rate):
            facts = {}
            for number in range(chance.randrange(4, 12) if short else 12):
                facts[f"menu {number}: goes on"] = True
                if chance.random() < rate:
                    facts[f"menu {number}: shows window 'x'"] = True
            return Run(app, version, facts, complete=not short)

        for rate in (1, 0.5):
            for cut in ((True, False), (False, True)):
                with self.subTest(rate=rate, cut=cut):
                    chance = random.Random(5)
                    sides = [[run(chance, f"a{app}", version, short, rate) for app in range(20) for _ in range(16)] for version, short in zip(("old", "new"), cut)]
                    account = verdict.compare(*sides)
                    self.assertNotIn(account.verdict(), ("better", "harmful"))
                    self.assertEqual((account.facts["worse"], account.facts["better"]), ([], []))

    def test_a_loss_is_still_seen_where_runs_are_cut_short(self):
        old = [Run("a", "old", {"menu: goes on": True, "menu: shows window 'x'": True}) for _ in range(8)]
        new = [Run("a", "new", {"menu: goes on": True}, complete=False) for _ in range(8)]
        self.assertEqual(verdict.compare(old, new).facts["worse"], [("a", "menu: shows window 'x'")])

    def test_what_a_run_says(self):
        short = Run("a", "v", {"at the start: window 'a'": True, "menu File > Save: as: goes on": False}, complete=False)
        self.assertEqual([short.says(name) for name in ("at the start: window 'a'", "at the start: window 'b'", "menu File > Save: as: shows sheet: x", "menu File > New: shows window 'x'", "opens a window")], [True, False, False, None, None])
        self.assertIs(Run("a", "v", {}).says("opens a window"), False)

    def test_rates_of_error(self):
        """The numbers in docs/evidence.md. Simulated, with a fixed seed."""
        chance = random.Random(7)

        def share(kind, before, after, runs, times=600):
            draw = lambda rate, count: [chance.random() < rate for _ in range(count)]
            return sum(verdict.classify(draw(before, runs[0]), draw(after, runs[1])) in kind for _ in range(times)) / times

        for rate in (0.5, 0.9, 0.97):
            self.assertLess(share(("worse",), rate, rate, (14, 20)), 0.005)  # false alarms
        self.assertGreater(share(("worse",), 1, 0, (14, 20)), 0.99)
        self.assertGreater(share(("worse", "open"), 0.9, 0.3, (14, 20)), 0.95)
        self.assertGreater(share(("worse", "open"), 1, 0, (3, 2)), 0.99)  # few runs: at least not called harmless


if __name__ == "__main__":
    unittest.main()
