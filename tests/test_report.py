import tempfile
import unittest
from pathlib import Path

from parallax.report import page, rows, telling
from parallax.runs import Run
from parallax.screen import Picture
from parallax.verdict import compare

FACT = "opens a window"


def some(app, version, *held, **more):
    return [Run(app, version, {FACT: one}, **more) for one in held]


class ReportTest(unittest.TestCase):
    def test_groups(self):
        before = some("won", "1", False, False) + some("lost", "1", True) + some("same", "1", True, True) + some("never", "1", False) + [Run("broken", "1", trouble="no disk")]
        after = some("won", "2", False, True) + some("lost", "2", False) + some("same", "2", True) + some("never", "2", False) + some("broken", "2", True)
        groups = {row.app: row.group for row in rows([before, after], [], FACT, compare(before, after))}
        self.assertEqual(groups, {"won": "won", "lost": "lost", "same": "works", "never": "fails", "broken": "unknown"})

    def test_one_version(self):
        text = page([some("a", "1", True, True) + some("b", "1", True, False)])
        self.assertIn("Works in every run", text)
        self.assertIn("Works in some runs", text)
        self.assertNotIn('class="verdict"', text)

    def test_words_of_applications_cant_leave_their_place(self):
        bad = '<script>alert("x")</script>'
        run = Run(bad, bad, {FACT: False, bad: True}, [bad])
        text = page([[run], [run]], title=bad)
        self.assertNotIn("<script>alert", text)
        self.assertEqual(text.count("<script>"), 1)  # the page's own
        self.assertIn("default-src 'none'", text)

    def test_pictures_are_in_the_page(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a-1.png").write_bytes(Picture(1, 1, b"\1\2\3").png())
            text = page([some("a", "1", True), some("a", "2", False)], [Path(folder)])
        self.assertIn("data:image/png;base64,iVBOR", text)
        self.assertIn("no window", text)

    def test_the_most_telling_fact(self):
        self.assertEqual(telling([Run("a", "1", {FACT: True, "goes on or ends by itself without an error": True})]), FACT)
        self.assertEqual(telling([Run("a", "1", {"something else": True})]), "something else")

    def test_no_runs(self):
        with self.assertRaises(ValueError):
            page([[], []])


if __name__ == "__main__":
    unittest.main()
