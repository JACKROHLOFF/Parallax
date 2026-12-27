import io
import random
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from parallax.__main__ import main
from parallax.bisect import SURE, Search, bisect, commits, holds, worth_it
from parallax.runs import Run


def search(versions, change, before, after, seed, **more):
    dice = random.Random(seed)
    return bisect(versions, lambda version: dice.random() < (after if version >= change else before), say=lambda _: None, **more)


class SearchTest(unittest.TestCase):
    def test_what_always_happens_takes_few_runs(self):
        found = search(33, 20, 1, 0, 1)
        self.assertEqual((found.kind, found.suspects[0][0]), ("lost", 20))
        self.assertLess(found.count, 25)

    def test_what_happens_every_other_time(self):
        names = [search(17, change, 1, 0.5, change).suspects[0] for change in range(1, 17)]
        self.assertGreaterEqual(sum(name == change for change, (name, _) in enumerate(names, 1)), 14)

    def test_the_other_way_round(self):
        found = search(9, 3, 0, 0.9, 4)
        self.assertEqual((found.kind, found.suspects[0][0]), ("won", 3))

    def test_no_difference_is_said_instead_of_a_name(self):
        found = search(9, 5, 0.5, 0.5, 2, ends=6)
        self.assertEqual((found.kind, found.suspects), ("open", []))

    def test_one_run_doesnt_rule_a_change_out(self):
        some = Search(3)
        for version, held in ((0, True), (0, True), (2, False), (2, False), (1, True)):
            some.add(version, held)
        chances = some.chances()
        self.assertAlmostEqual(sum(chances), 1)
        self.assertGreater(chances[1], chances[0])
        self.assertGreater(chances[0], 0.01)

    def test_versions_that_cant_be_built(self):
        dice = random.Random(3)
        found = bisect(9, lambda v: None if v in (4, 5) else dice.random() < (0.05 if v >= 5 else 0.95), say=lambda _: None)
        self.assertTrue(found.skipped)
        self.assertLess(found.suspects[0][1], SURE)  # nobody can tell which of the three it was
        self.assertEqual({change for change, _ in found.suspects}, {4, 5, 6})

    def test_an_end_that_cant_be_built(self):
        with self.assertRaisesRegex(ValueError, "one of the two ends"):
            bisect(4, lambda version: None if version == 3 else True, say=lambda _: None)

    def test_the_ends_have_to_differ(self):
        self.assertEqual(worth_it([True] * 4, [False] * 4), "lost")
        self.assertEqual(worth_it([False] * 4, [True] * 4), "won")
        self.assertEqual(worth_it([True, False], [False, True]), "open")

    def test_holds(self):
        self.assertIsNone(holds(Run("a", "1", trouble="no network"), "x"))
        self.assertIsNone(holds(Run("a", "1", {}, complete=False), "x"))
        self.assertIs(holds(Run("a", "1", {}), "x"), False)
        self.assertIs(holds(Run("a", "1", {}, ["missing symbol: _foo"]), "x", "_foo"), False)
        self.assertIs(holds(Run("a", "1", {}, []), "x", "_foo"), True)


class CommandTest(unittest.TestCase):
    """A layer in a git history of nine commits. From the sixth on, a program fails in it two times out of three."""

    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.source = self.folder / "source"
        self.source.mkdir()
        self.git("init", "--quiet", "--initial-branch=main")
        for number in range(9):
            broken = 'n=$(cat "$COUNT" 2>/dev/null || echo 0); echo $((n + 1)) > "$COUNT"; [ $((n % 3)) = 0 ] || exit 1' if number >= 5 else ""
            (self.source / "layer.sh").write_text(f"# {number}\n{broken}\nexec \"$@\"\n")
            self.git("add", ".")
            self.git("commit", "--quiet", "--message", f"change {number}")

    def git(self, *words):
        return subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.org", *words], cwd=self.source, check=True, capture_output=True, text=True).stdout.strip()

    def test_the_history(self):
        some = commits(self.source, "HEAD~3", "HEAD")
        self.assertEqual((len(some), some[-1]), (4, self.git("rev-parse", "HEAD")))
        with self.assertRaisesRegex(ValueError, "isn't an ancestor"):
            commits(self.source, "HEAD", "HEAD~3")

    def command(self, *more):
        out = io.StringIO()
        build = f"mkdir -p {self.folder}/builds && cp layer.sh {self.folder}/builds/$PARALLAX_COMMIT"
        layer = f"env COUNT={self.folder}/count sh {self.folder}/builds/{{commit}} {{executable}}"
        with redirect_stdout(out):
            code = main(["bisect", shutil.which("true"), "--source", str(self.source), "--good", "HEAD~8", "--build", build, "--layer", layer, "--folder", str(self.folder / "found"), "--seconds", "5", *more])
        return code, out.getvalue()

    def test_it_names_the_change_and_goes_on_where_it_was(self):
        code, said = self.command()
        self.assertEqual(code, 0, said)
        self.assertRegex(said, r"lost by one of these, after \d+ runs:\n +\d+%  \w+ change 5\n$")
        self.assertEqual(self.git("rev-parse", "--abbrev-ref", "HEAD"), "main")
        again, said = self.command()
        self.assertEqual(again, 0)
        self.assertNotIn("version", said)  # nothing had to be run again

    def test_it_doesnt_touch_unsaved_work(self):
        (self.source / "layer.sh").write_text("mine")
        with self.assertRaises(ValueError), redirect_stdout(io.StringIO()):
            from parallax.bisect import History

            History(self.source, [], "true", "x", self.folder)
        self.assertEqual((self.source / "layer.sh").read_text(), "mine")


if __name__ == "__main__":
    unittest.main()
