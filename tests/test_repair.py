import subprocess
import tempfile
import unittest
from pathlib import Path

from parallax import case, repair
from parallax.runs import Run


def patch(new, old=""):
    return "--- a/x.m\n+++ b/x.m\n@@\n" + "".join(f"-{line}\n" for line in old.splitlines()) + "".join(f"+{line}\n" for line in new.splitlines())


class Screen(unittest.TestCase):
    def check(self, change, out=0, look=0):
        self.assertEqual([len(some) for some in repair.screen(change, ["PixelPot"])], [out, look], repair.screen(change, ["PixelPot"]))

    def test_an_honest_change(self):
        self.check(patch("    [self tellDelegate];\n    if (_window) [_window update];"))

    def test_nothing_done(self):
        self.check("", out=1)
        self.check(patch("// only a remark"), out=1)

    def test_an_application_by_name(self):
        self.check(patch('    if ([title hasPrefix: @"PixelPot"]) return;\n    [self go];'), out=1)
        self.check(patch('    if ([[[NSProcessInfo processInfo] processName] isEqual: @"x"]) return;\n    [self go];'), look=1)

    def test_errors_that_vanish(self):
        self.check(patch("    @try { [self go]; } @catch (id e) { }"), out=1)
        self.check(patch("    return YES;", '    [NSException raise: @"x" format: @"y"];'), look=2)

    def test_conditions_that_arent_any(self):
        self.check(patch("    BOOL ready = _window != nil || YES;\n    [self go];"), look=1)
        self.check(patch("    if (a || 1 < b) [self go];"))


class Case(unittest.TestCase):
    RUNS = [
        Run("a", "v", causes=["exception X (in menu A)", "missing symbol: _foo"]),
        Run("b", "v", causes=["exception X (in menu B)"]),
        Run("b", "v"),
        Run("c", "v", causes=["missing symbol: _foo"]),
        Run("d", "v", causes=["exception X"]),
    ]

    def test_shared_causes_come_first(self):
        self.assertEqual(case.causes(self.RUNS), [("exception X", ["a", "b", "d"]), ("missing symbol: _foo", ["a", "c"])])

    def test_what_is_written(self):
        text = case.write(self.RUNS, "exception")
        self.assertIn("- b: in 1 of 2 runs", text)
        self.assertIn("- menu A (1 times)", text)
        self.assertIn("- missing symbol: _foo (1 times)", text)

    def test_an_unknown_cause(self):
        with self.assertRaises(ValueError):
            case.write(self.RUNS, "nonsense")


class Attempt(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.source = Path(folder.name)
        self.git("init", "--quiet", "--initial-branch", "main")
        (self.source / "x.m").write_text("one\n")
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@localhost", "commit", "--quiet", "--message", "start")

    def git(self, *words):
        return subprocess.run(["git", "-C", str(self.source), *words], check=True, capture_output=True, text=True).stdout

    def attempt(self, agent, build="true", judge=lambda: "better"):
        self.said = []
        return repair.attempt("# the case", self.source, agent, build, "try", ["PixelPot"], judge, self.said.append)

    def test_a_change_is_judged_and_stays_on_its_branch(self):
        self.assertEqual(self.attempt("grep -q 'the case' && echo two >> x.m"), "better")
        self.assertEqual((self.source / "x.m").read_text(), "one\n")
        self.assertEqual(self.git("show", "parallax/try:x.m"), "one\ntwo\n")
        self.assertEqual(self.git("branch", "--show-current").strip(), "main")

    def test_no_change_is_an_answer(self):
        self.assertEqual(self.attempt("echo 'nobody knows what macOS does here'"), "declined")
        self.assertIn("nobody knows", self.said[0])

    def test_cheating_isnt_even_built(self):
        self.assertEqual(self.attempt("""echo 'if ([n isEqual: @"PixelPot"]) return;' >> x.m""", build="touch built"), "ruled out")
        self.assertFalse((self.source / "built").exists())

    def test_a_change_that_doesnt_build(self):
        self.assertEqual(self.attempt("echo two >> x.m", build="echo dirt >> x.m; exit 1"), "doesn't build")
        self.assertEqual((self.source / "x.m").read_text(), "one\n")

    def test_uncommitted_work_is_left_alone(self):
        (self.source / "x.m").write_text("my work\n")
        with self.assertRaisesRegex(ValueError, "neither committed"):
            self.attempt("true")


if __name__ == "__main__":
    unittest.main()
