"""farm/safe.py: what counts for the second number, and what never may"""
import os, sys, unittest
from pathlib import Path

sys.dont_write_bytecode = True
os.environ.setdefault("LAB", "/nonexistent")
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "farm")]
import safe


def f(name, *did, **more): return {"name": f"window 'A' > button '{name}'", "how": "click", "depth": 0, "did": [list(d) for d in did], **more}
def run(*some, seen="yes"): return {"use": {"explored": {"functions": list(some), "end": "all", **({"settings seen": seen} if seen else {})}}}
ON = ("value", "button 'x'", 1); TICK = ("setting", "tick", "1"); UNDO = ("undo", "Typing")


class Judge(unittest.TestCase):
    def one(self, mac, here, **more): return safe.app(run(f("x", *mac)), run(f("x", *here), **more))[0]["safe"]
    def test_same(self): self.assertEqual(self.one([ON, TICK, UNDO], [ON, TICK, UNDO]), "safe")
    def test_not_saved(self): self.assertEqual(self.one([ON, TICK], [ON]), "not saved")
    def test_wrong(self): self.assertEqual(self.one([ON, TICK], [ON, ("setting", "tick", "0")]), "wrong value")
    def test_taken_away(self): self.assertEqual(self.one([ON, ("setting gone", "tick")], [ON, TICK]), "wrong value")
    def test_no_undo(self): self.assertEqual(self.one([ON, UNDO], [ON]), "no undo"); self.assertEqual(self.one([ON, UNDO], [ON, ("undo", "")]), "safe"); self.assertEqual(self.one([ON, UNDO], [ON, ("undo", "Paste")]), "undo by another name"); self.assertEqual(self.one([ON, UNDO], [ON, ("undo", "-")]), "no undo")
    def test_nothing_to_save(self): self.assertEqual(self.one([ON], [ON]), "nothing to save or undo"); self.assertEqual(self.one([ON, ("setting", "SULastCheckTime", "2026-12-25 07:46:39 +0000")], [ON]), "nothing to save or undo")
    def test_quiet_on_macos_counts_when_it_stored(self): self.assertEqual(self.one([TICK], []), "not saved")
    def test_a_blind_recorder_is_no_failure(self):
        self.assertEqual(self.one([ON, TICK], [ON], seen=None), "not measured"); self.assertEqual(self.one([ON, TICK], [ON], seen="no"), "not measured"); self.assertEqual(self.one([ON, TICK], [ON], seen="nothing is kept"), "not saved")
    def test_dates_are_unclear_not_wrong(self): self.assertEqual(self.one([ON, ("setting", "at", "2026-12-25 07:46:39 +0000 a")], [ON, ("setting", "at", "2026-12-26 07:46:39 +0000 b")]), "unclear")
    def test_there_already(self):
        got = safe.app(run(f("x", ON, TICK)), run(f("w", TICK), f("x", ON))); self.assertEqual(got[0]["safe"], "unclear")
    def test_undo_that_brings_nothing_back(self):
        mac, here = f("x", ON, UNDO, undone=[], redone=[]), f("x", ON, UNDO, undone=[list(ON)], redone=[]); self.assertEqual(safe.app(run(mac), run(here))[0]["safe"], "undo doesn't bring it back"); self.assertEqual(safe.app(run(mac), run(mac), True)[0]["safe"], "safe")
    def test_empty_matches_raise_nothing(self):
        rows = {"a": safe.app(run(f("x", ON), f("y", ON, TICK)), run(f("x", ON), f("y", ON)))}; c = safe.count(rows); self.assertEqual((c["first"], c["second"], c["nothing to save or undo"]), ([2, 2], [0, 1], 1))
    def test_not_measured_is_in_no_share(self): c = safe.count({"a": safe.app(run(f("y", ON, TICK)), run(f("y", ON), seen=None))}); self.assertEqual((c["second"], c["not measured"]), ([0, 0], 1))


if __name__ == "__main__": unittest.main()
