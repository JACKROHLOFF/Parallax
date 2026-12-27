"""The ratchet over whole runs made from macOS's own recordings with planted faults, and each health check with a case that is fine and one that isn't: a check that can only say one thing is worth nothing."""
import copy, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE)]
os.environ.setdefault("LAB", "/nonexistent")
import blind_spots, health, ratchet
from common import blind
import functions as fn


def plant(lab, tag, apps, change=lambda app, seen: seen):
    folder = Path(lab, "farm/results", tag); folder.mkdir(parents=True)
    for app, seen in apps.items():
        if (seen := change(app, copy.deepcopy(seen))) is not None: (folder / f"{app}.json").write_text(json.dumps(seen))


class Ratchet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        every = ratchet.genuine()
        cls.apps = {a: every[a] for a in sorted(every, key=lambda a: len(fn.functions(every[a])))[40:52]}
        cls.app = max(cls.apps, key=lambda a: sum(d[0] == "window comes" for f in fn.functions(cls.apps[a]) for d in f.get("did") or []))
        cls.lab = tempfile.TemporaryDirectory()
        def no_windows(app, seen):
            if app == cls.app:
                for f in fn.functions(seen): f["did"] = [d for d in f.get("did") or [] if d[0] != "window comes"]
            return seen
        plant(cls.lab.name, "good", cls.apps); plant(cls.lab.name, "bad", cls.apps, no_windows)
        plant(cls.lab.name, "fewer", cls.apps, lambda app, seen: None if app == cls.app else seen)
        def unexplored(app, seen): seen["use"].pop("explored"); return seen
        plant(cls.lab.name, "blind", cls.apps, unexplored)

    @classmethod
    def tearDownClass(cls): cls.lab.cleanup()

    def run_it(self, *args):
        out = Path(self.lab.name, "out.json"); out.unlink(missing_ok=True)
        r = subprocess.run([sys.executable, "-B", str(HERE / "ratchet.py"), *args, "--json", str(out)], env={**os.environ, "LAB": self.lab.name}, capture_output=True, text=True)
        return r.returncode, json.loads(out.read_text()) if out.exists() else None

    def test_same(self): code, got = self.run_it("good", "good"); self.assertEqual((code, got["lost"], got["shaky"]), (0, [], []))
    def test_lost(self): code, got = self.run_it("bad", "good"); self.assertEqual(code, 1); self.assertEqual({l[0] for l in got["lost"]}, {self.app})
    def test_gained(self): code, got = self.run_it("good", "bad"); self.assertEqual(code, 0); self.assertTrue(got["gained"])
    def test_luck_is_not_loss(self): code, got = self.run_it("bad,good", "good"); self.assertEqual((code, got["lost"]), (0, [])); self.assertTrue(got["shaky"])
    def test_vanished_app_is_told(self): code, got = self.run_it("fewer", "good"); self.assertEqual((code, {l[0] for l in got["unlooked"]}), (0, {self.app}))
    def test_vanished_app_strict(self): self.assertEqual(self.run_it("fewer", "good", "--strict")[0], 1)
    def test_no_explorer_is_no_answer(self): self.assertEqual(self.run_it("blind", "good")[0], 2)
    def test_rate(self): code, got = self.run_it("--rate", "good"); self.assertGreater(got["percent"], 98); self.assertLessEqual(got["95 % (apps drawn again)"][0], got["percent"])

    def test_never_ran_counts(self):
        some = {"a": {"x": "same", "y": "missing"}, "b": None}
        mac = {"b": {"use": {"explored": {"functions": [{"name": "menu A", "how": "menu", "did": [["outside", "opens it"]]}] * 2}}}}
        got = ratchet.rate(some, mac); self.assertEqual((got["percent"], got["percent with those that never ran"]), (50.0, 25.0))


def seen(n=0, at=(1, 1, 5, 5), trouble=None):
    w = {"at": [0, 0, 9, 9], "in": [{"at": list(at)}]}
    return {**({"trouble": trouble} if trouble else {}), "tree": {"windows": [w]}, "use": {"explored": {"functions": [{"name": f"menu A{i}", "how": "menu", "did": [["outside", "opens it"]]} for i in range(n)]}}}


class Health(unittest.TestCase):
    def test_packs(self):
        self.assertTrue(health.packs({"a": {"x": seen(1)}, "b": {"x": seen(3)}})[0]); self.assertTrue(health.packs({"a": {"x": seen(3)}, "b": {"x": seen(0)}})[0])
    def test_packs_notices_the_old_rule(self):
        real = fn.against.genuine; fn.against.genuine = lambda: {"x": seen(0)}
        try: self.assertFalse(health.packs({"a": {"x": seen(3)}, "b": {"x": seen(0)}})[0])
        finally: fn.against.genuine = real
    def test_usable(self):
        self.assertTrue(health.usable({"unseen-1": {"x": seen()}})[0]); self.assertFalse(health.usable({"unseen-1": {"x": seen(), "y": seen(trouble="too large")}})[0])
    def test_places(self):
        self.assertTrue(health.places({"a": {"x": seen()}})[0]); self.assertFalse(health.places({"a": {"x": seen(at=(0, 0, 9, 9))}})[0])
    def test_itself(self): self.assertTrue(health.itself({"a": {"x": seen(2)}})[0])
    def test_kinds(self): self.assertEqual(dict(health.kinds_of("R\tarm\nm\t1\tM\nf\t2\tM\n=\t1\tx\nc\t1\n")), {"m": 1, "f": 1, "c": 1})
    def test_blind_lists(self): self.assertEqual([blind(f"seam-unseen-{n}") for n in (1, 4, 8, 12, 15, 14)], [False, True, True, True, True, False])


class Blind(unittest.TestCase):
    def test_controls_are_noticed(self):
        apps = ratchet.genuine(); apps = {a: apps[a] for a in sorted(apps)[:12]}
        for name, r in blind_spots.measure(apps)["faults"].items():
            if r["control"] and r["touched"]: self.assertGreater(r["share noticed"], 0.9, name)


if __name__ == "__main__": unittest.main()
