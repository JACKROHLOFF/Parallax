"""python3 -B -m unittest test_families: needs no Darling and no Mac. macOS's own recordings are taken for a run of Darling: whole they must score 100, damaged they must lose exactly what was damaged."""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import families, functions as fn  # noqa: E402


class Families(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.lab = Path(cls.tmp.name); cls.mac = families.genuine()
        cls.apps = {a: s for a, s in cls.mac.items() if families.sorted_functions(s)}
        for tag in ("whole", "damaged"): (cls.lab / "farm/results" / tag).mkdir(parents=True)
        cls.damaged = 0
        for a, s in cls.apps.items():
            (cls.lab / "farm/results/whole" / f"{a}.json").write_text(json.dumps(s))
            d = json.loads(json.dumps(s))
            for f in fn.functions(d):  # the settings window doesn't open any more, and says nothing about it
                if any(n == f["name"] or fn.name_of(f) == n for n, k, _ in families.sorted_functions(s) if k == "settings") and fn.facts(f)[0]: f["did"] = []; cls.damaged += 1
            (cls.lab / "farm/results/damaged" / f"{a}.json").write_text(json.dumps(d))

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def run_it(self, *a):
        r = subprocess.run([sys.executable, "-B", str(HERE / "families.py"), *a], env={**os.environ, "LAB": str(self.lab)}, capture_output=True, text=True)
        self.assertEqual(r.stderr, ""); return r

    def test_blind_lists_stay_shut(self):
        self.assertFalse({s["list"] for s in self.mac.values()} & {"unseen-4", "unseen-8", "unseen-12"})

    def test_a_recording_without_functions_hides_none_with(self):
        self.assertTrue(any(s["list"] == "explore-1" for s in self.apps.values()))

    def test_macos_against_itself(self):
        got = json.loads(self.run_it("score", "whole", "--json").stdout)
        self.assertGreaterEqual(got["all"], 99.0, [r for r in got["families"] if r["same"] != r["functions"]])

    def test_damage_is_found_in_its_family_only(self):
        r = self.run_it("score", "damaged", "whole", "--json"); got = json.loads(r.stdout)
        self.assertEqual(r.returncode, 1)
        self.assertEqual({k[3] for k in got["lost"]}, {"settings"})
        self.assertEqual(len(got["lost"]), self.damaged)

    def test_only_names_the_way_as_well(self):
        some = json.loads(self.run_it("only", "tabs", "3").stdout)
        self.assertEqual(len(some), 3)
        for app, names in some.items():
            known = {f["name"] for f in fn.functions(self.mac[app])}
            self.assertLessEqual(set(names), known | {n for n in names if " / " not in n}, app)


if __name__ == "__main__": unittest.main()
