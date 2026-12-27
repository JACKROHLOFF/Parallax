"""Does null_baseline.py count what it says? Small made-up answers, but compared by the metrics' own code. python3 -B -m unittest discover -s tests"""
import json, sys, tempfile, unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
import null_baseline as n

LIFE = {"id": 0, "c": "NSThing", "q": "set", "m": "-setName:", "steps": [
    {"do": "new", "on": "NSThing", "sel": "init", "args": [], "as": "a"}, {"do": "look", "on": "a", "names": "NSThing"},
    {"do": "call", "on": "a", "sel": "setName:", "args": [{"url": "x:y"}], "look": "NSThing"}, {"do": "call", "on": "a", "sel": "size", "args": []}, {"do": "call", "on": "NSThing", "sel": "count", "args": []}, {"do": "call", "on": "a", "sel": "now", "args": []}],
    "said": [{"c": "NSThing", "has": {"name": None, "size": [0, 0]}}, {"name": None, "size": [0, 0]}, {"said": "void", "now": {"name": {"is": "2.0"}}}, [3.5, 1], 0, {"varies": 1}], "end": "SIGSEGV"}


class Texts(unittest.TestCase):
    def test_kinds(self):
        for text, kind in {"nil": "nil", "0": "nil", "void ": "nil", "": "nil", "{{0 0} {0 0}}": "nil", "nil error: nil": "nil", "{0 0.5}": "value", "{0 10}": "value", "1": "value", "nil error: error X 3": "value", '""': "loose", "array0()": "loose", "<NSCursor>": "loose",
                           "void title=5": "loose", "void a=1; b=2": "several changed", "void  now array0()": "receiver shown", "raises NSRangeException": "exception", "ends (SIGSEGV)": "ends", "absent": "absent", "<NSColor 0.00 0.00 0.00 0.00>": "value"}.items():
            self.assertEqual(n.kind(text), kind, text)

    def test_agreed_is_split(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t, "mac.tsv")).write_text('0\tnil\n1\t5\n2\t""\n3\t7\n'); (Path(t, "foundation-x.txt")).write_text("4 calls\n0-1 3\n")
            r = n.calls("foundation", macos=Path(t, "mac.tsv"), agree=[Path(t, "foundation-x.txt")])
        self.assertEqual((r["nil"], r["loose"], r["informative"]), (1, 2, 2)); self.assertEqual((r["darling"]["foundation-x"]["right"], r["darling"]["foundation-x"]["right informative"]), (3, 2))

    def test_with_cases_as_against_counts(self):
        sys.path.insert(0, str(n.CALLS)); from pools import ARGUMENTS
        from generate import APPKIT_ONLY
        kinds = [k for k in ARGUMENTS if not APPKIT_ONLY.search(k + " " + " ".join(ARGUMENTS[k][:1]))]
        odd = next(f"{i}:{[v for v in ARGUMENTS[k] if not APPKIT_ONLY.search(v)].index('nil')}" for i, k in enumerate(kinds) if "nil" in ARGUMENTS[k])
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / "mac.tsv").write_text("0\tnil\n1\t5\n2\t6\n3\traises A\n4\t8\n"); (t / "d-x.tsv").write_text("0\tnil\n1\t5\n2\t9\n3\traises A\n4\t9\n")
            (t / "d.cases").write_text(f"0\tNSData\t-\tx\t0\n1\tNSData\t-\ty\t0\n2\tNSData\t-\tz\t0\n3\tNSData\t-\tw:\t0\t{odd}\n4\tNSXMLNode\t-\tname\t0\n")
            r = n.calls("foundation", t / "d-x.tsv", t / "d.cases", macos=t / "mac.tsv")
        d = r["darling"]["d-x"]; self.assertEqual((d["asked"], d["right"], d["fine"], d["raw %"], d["informative"], d["right informative"]), (4, 2, 1, 75.0, 3, 1)); self.assertEqual(r["classes"]["NSData"], {"asked": 3, "right": 2, "informative": 2, "informative right": 1})

    def test_bounds(self):
        self.assertEqual(n.between({"informative": 60, "trivial": 40}, {"informative": 30, "trivial": 30}, 80), (60.0, 75.0))  # 20 left out: 40 to 50 informative ones were asked


class Shells(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.ask = n.module("ask", RECORDING="learned")

    def right(self, model): return {(0, k) for k in (0, 1, 2, 3, 4, -1)} - n.wrong(self.ask, [LIFE], {0: {"said": n.empty_shell(LIFE, model, {"NSThing": ["name", "size"]})}}, frozenset())

    def test_nil(self): self.assertEqual(self.right("nil"), {(0, 4)})
    def test_shell(self): self.assertEqual(self.right("shell"), {(0, 0), (0, 1), (0, 4)})
    def test_echo(self): self.assertEqual(self.right("echo"), {(0, 0), (0, 1), (0, 2), (0, 4)})

    def test_framework(self):
        same = {0: {"said": LIFE["said"], "end": "SIGSEGV"}}; r = n.framework(self.ask, [LIFE], frozenset(), {"NSThing": ["name", "size"]}, same)
        self.assertEqual([r[k] for k in ("questions", "nil", "shell", "echo", "informative", "right", "informative right", "twice")], [6, 1, 3, 4, 2, 6, 2, 1])

    def test_types(self):
        self.assertEqual(n.zero([[1.5, {"f": "inf"}], True]), [[0, 0], 0]); self.assertIsNone(n.zero(["a"])); self.assertIsNone(n.zero({"n": 3})); self.assertIsNone(n.zero([]))
        self.assertEqual(n.zero({"result": True, "errors": [{"error": "X"}]}), {"result": 0, "errors": [None]}); self.assertEqual(n.bare("NSString", "x"), "")


class Real(unittest.TestCase):
    def test_questions_behind_a_fault(self):
        steps = [{"do": "new", "on": "NSThing", "sel": "init", "args": [], "as": "o0"}, {"do": "call", "on": "o0", "sel": "name", "args": []}, {"do": "call", "on": "o0", "sel": "stop", "args": []}, {"do": "call", "on": "o0", "sel": "count", "args": []}]
        import lzma
        with tempfile.TemporaryDirectory() as t:
            Path(t, "Foundation.jsonl.xz").write_bytes(lzma.compress("\n".join(map(json.dumps, [{"load": []}, {"id": 0, "c": "NSThing", "q": "real", "m": "-count", "apps": ["a"], "steps": steps, "said": [{"c": "NSThing"}, "x", "void", 4]}])).encode()))
            with lzma.open(Path(t, "asked.tsv.xz"), "wt") as f: f.write("NSThing count\ta\n")
            r = n.real(folder=t)
        x = r["shells"]["shell"]; self.assertEqual((x["right"], x["of"], x["right of all"], x["all questions"]), (1, 2, 2, 4)); self.assertEqual(r["informative"], 2)


if __name__ == "__main__": unittest.main()
