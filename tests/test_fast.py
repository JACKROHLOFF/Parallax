import subprocess
import tempfile
import unittest
from pathlib import Path

from parallax import fast

CHANGE = """What was wrong, in words.

diff --git a/src/a.m b/src/a.m
--- a/src/a.m
+++ b/src/a.m
@@ -1,3 +1,3 @@
 one
-two
+TWO
 three
diff --git a/tests/new.m b/tests/new.m
new file mode 100644
--- /dev/null
+++ b/tests/new.m
@@ -0,0 +1 @@
+int main(void) { return 0; }
"""


class Patches(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name)
        self.part = self.top / "src/external/part"
        (self.part / "src").mkdir(parents=True)
        (self.part / "src/a.m").write_text("one\ntwo\nthree\n")
        (self.top / "x.patch").write_text(CHANGE)
        self.change = fast.Change.read(self.top / "x.patch")

    def test_reading(self):
        self.assertEqual((self.change.tests, self.change.sources), (["tests/new.m"], ["src/a.m"]))
        (self.top / "plain.patch").write_text("".join(line for line in CHANGE.splitlines(True) if not line.startswith(("diff", "new file"))))
        self.assertEqual(fast.Change.read(self.top / "plain.patch").tests, ["tests/new.m"])
        (self.top / "none.patch").write_text("only words")
        with self.assertRaises(ValueError):
            fast.Change.read(self.top / "none.patch")

    def test_the_part_of_darling_that_it_belongs_to(self):
        self.assertEqual(self.change.root(self.top), self.part)
        (self.part / "src/a.m").unlink()
        self.assertIsNone(self.change.root(self.top))

    def test_does_it_fit(self):
        self.assertEqual(fast.fits(self.change, self.part), "")
        (self.part / "src/a.m").write_text("one\nTWO\nthree\n")
        self.assertTrue(fast.fits(self.change, self.part))
        (self.part / "src/a.m").write_text("one\nsomething else\nthree\n")
        self.assertTrue(fast.fits(self.change, self.part))

    def test_put_in_and_taken_out(self):
        source, journal = self.part / "src/a.m", self.top / "work/proof"
        with fast.Applied(self.part, self.change, journal) as applied:
            applied.put(tests=True)
            self.assertEqual((source.read_text(), (self.part / "tests/new.m").exists()), ("one\ntwo\nthree\n", True))
            applied.put(tests=False)
            self.assertEqual(source.read_text(), "one\nTWO\nthree\n")
        self.assertEqual((source.read_text(), (self.part / "tests/new.m").exists(), journal.exists()), ("one\ntwo\nthree\n", False, False))

    def test_an_interrupted_proof_is_undone_later(self):
        applied = fast.Applied(self.part, self.change, self.top / "work/proof")
        applied.__enter__().put(tests=False)  # and then the power fails
        self.assertEqual(fast.restore(self.top / "work/proof"), 2)
        self.assertEqual((self.part / "src/a.m").read_text(), "one\ntwo\nthree\n")
        self.assertEqual(fast.restore(self.top / "work/proof"), 0)


class InARow(unittest.TestCase):
    def test_a_proof_starts_without_the_patch_before_it(self):
        with tempfile.TemporaryDirectory() as folder:
            top = Path(folder).resolve()
            (top / "src/external/cocotron/AppKit").mkdir(parents=True)
            (top / "src/a.m").write_text("one\ntwo\nthree\n")
            (top / "x.patch").write_text(CHANGE)
            built = {}

            class Stand(fast.Lab):  # its compiler copies, and its test passes if the copy holds the change
                def compile(self, quiet=False):
                    built["a.m"] = (self.source / "src/a.m").read_text()
                    return []

                def tests(self, names):
                    return {name.name: ("ok" if "TWO" in built["a.m"] else "fails", "") for name in names}

            with tempfile.TemporaryDirectory() as work:
                lab = Stand(Path(work), top)
                known = {str(top / "src/a.m")}
                self.assertEqual([lab.prove(top / "x.patch", [], known).verdict for _ in range(3)], ["proven"] * 3)
                self.assertEqual((top / "src/a.m").read_text(), "one\ntwo\nthree\n")


class Judging(unittest.TestCase):
    def test_verdicts(self):
        for before, after, verdict in (
            ({"a": "fails"}, {"a": "ok"}, "proven"),
            ({"a": "ends", "b": "ok"}, {"a": "ok", "b": "ok old"}, "proven"),
            ({"a": "needs"}, {"a": "ok"}, "proven"),  # it names something that only the change brings
            ({"a": "ok"}, {"a": "ok"}, "passes anyway"),
            ({"a": "fails"}, {"a": "fails"}, "still fails"),
            ({"a": "fails", "b": "fails"}, {"a": "ok", "b": "no end"}, "still fails"),
            ({"a": "ok", "b": "fails"}, {"a": "ends", "b": "ok"}, "breaks its test"),
            ({"a": "skip"}, {"a": "skip"}, "test can't run here"),
        ):
            self.assertEqual(fast.judge(before, after), verdict, (before, after))
            self.assertIn(verdict, fast.MEANING)


class Setting(unittest.TestCase):
    def test_wrong_folders_are_told(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, "not set up"):
                fast.Lab(Path(folder))
            with self.assertRaisesRegex(ValueError, "isn't Darling's source"):
                fast.Lab(Path(folder) / "work", Path(folder))

    def test_what_is_missing_has_a_package(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(fast.missing(Path(folder))["X11/Xlib.h"], "libx11-dev")

    def test_the_scripts_are_there(self):
        for name in ("new.sh", "cc.py", "run.sh", "calls.sh", "tests.py", "env.sh"):
            self.assertTrue((fast.HERE / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
