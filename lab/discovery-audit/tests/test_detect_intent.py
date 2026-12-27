"""The loop's own arithmetic, the shortening of failures, and the opponent: without a source tree"""
import sys, unittest
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE / d) for d in ("intent", "opponent", "detect", "")]
import intent, opponent, verdicts


class Shorter(unittest.TestCase):
    def setUp(self): self.was = intent.ask
    def tearDown(self): intent.ask = self.was
    def test_leaves_what_is_needed(self):
        def ask(cmd, scene, first, steps, *rest): s = steps.split(); return [{"kind": "lost" if "a" in s and "c" in s else "", "says": "x"}]
        intent.ask = ask; self.assertEqual(intent.shorter([], "text", "b a b c b", "lost", ())["steps"], "a c")
    def test_not_alone(self): intent.ask = lambda *a: [{"kind": "", "says": ""}]; self.assertIsNone(intent.shorter([], "text", "a", "lost", ()))


class Silence(unittest.TestCase):
    def test_a_program_that_says_nothing_is_no_success(self):
        with self.assertRaises(SystemExit): intent.ask(["true"], "text", 1, 3)


class F:
    GOOD = {"same", "quiet on macOS"}; ESSENTIAL = {"window"}
    name_of = staticmethod(lambda f: f["name"]); functions = staticmethod(lambda r: r)
    facts = staticmethod(lambda f: (set(f.get("main", ())), set(f.get("more", ()))))
    share = staticmethod(lambda want, got: (1 - len(want - got) / len(want) if want else 1.0, sorted(want - got)))


class Opponent(unittest.TestCase):
    def kinds(self, mac, here):
        lines = [{"name": f["name"], "ours": f["name"], "verdict": "same" if f.get("main") else "quiet on macOS", "how": "click"} for f in mac]
        return [r["is"] for r in opponent.judge(F, mac, here, lines)]
    def test_kinds(self):
        w = ("window", "A"); mac = [{"name": "a", "main": [w], "more": [("setting", "k")]}, {"name": "b"}, {"name": "c", "main": [("says", "x")]}]
        self.assertEqual(self.kinds(mac, mac), ["shown", "silent on both", "shown"])
        self.assertEqual(self.kinds(mac, [{"name": "a", "main": [w]}, {"name": "b", "main": [w]}, mac[2]]), ["beside it lost", "silent on macOS", "shown"])
    def test_anything_passes(self):
        some = [{"name": n, "main": [("window", "A")]} for n in "abc"]; self.assertEqual(self.kinds(some, some), ["anything passes"] * 3)


class Verdicts(unittest.TestCase):
    def test_file_is_whole(self):
        rows = [l.rstrip("\n").split("\t") for l in open(HERE / "detect/verdicts.tsv") if not l.startswith("detector\t")]
        self.assertEqual({len(r) for r in rows} - {5, 6}, set()); self.assertLessEqual({r[2] for r in rows}, {"yes", "no", "unsure"})


if __name__ == "__main__": unittest.main()
