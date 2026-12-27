#!/usr/bin/env python3
"""python3 -B -m unittest discover -s discovery-audit/tests -p 'test_grade_audit.py'   (no lab needed)"""
import sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent)]
import common, grade_audit as g, unused_facts as u, against


def app(title="Main", size=(800, 600), on=20, items=30, words=50, cls="NSWindow", texts=(), **more):
    e = [{"kind": "label", "class": "NSTextField", "text": t, "at": [10, 90, 50, 20]} for t in texts]
    return {"log": "", "alive": True, "colours": 50, "steps": {"quit": "ended with 0"}, "windows": [[title, [0, 0, *size]]],
            "use": {"windows": [{"title": title, "class": cls, "holds": 3}], "menus": {"items": items, "on": on}, "texts": {"count": 0, "words in the picture": words},
                    **({"tree": {"windows": [{"title": title, "class": cls, "at": [0, 0, *size], "in": e}]}} if texts else {})}, **more}


NONE = {"trouble": "not fetched: too large"}


class Rates(unittest.TestCase):
    def test_wilson(self):
        low, high = g.wilson(44, 90)
        self.assertAlmostEqual(low, 0.388, 3); self.assertAlmostEqual(high, 0.590, 2)
        self.assertEqual(g.wilson(0, 0), (0.0, 1.0)); self.assertEqual(g.wilson(5, 5)[1], 1.0); self.assertGreater(g.wilson(5, 5)[0], 0.5)

    def test_apps_that_never_ran_are_in_the_denominator(self):
        s = g.summary(g.audit({"a": app(), "b": NONE, "c": NONE}, {}))
        self.assertEqual((s["as farm.py counts"]["n"], s["of all drawn"]["n"], s["of all drawn"]["k"]), (1, 3, 1))
        self.assertEqual(s["never ran"], {"not fetched: too large": 2})


class Sides(unittest.TestCase):
    def wrong(self, here, there): return g.audit({"a": here}, {"a": ("p", there)})[0].get("wrong")

    def test_the_same_app_has_nothing_against_it(self): self.assertEqual(self.wrong(app(), app()), [])

    def test_a_complaint_is_not_the_app(self):
        self.assertIn(g.WRONG[0][0], self.wrong(app("", (600, 140), cls="NSPanel"), app("Login")))
        self.assertNotIn(g.WRONG[0][0], self.wrong(app("", cls="NSPanel"), app("", cls="NSKVONotifying__NSAlertPanel")))

    def test_texts_and_menus(self):
        self.assertIn("under half of the texts", self.wrong(app(texts=["One"]), app(texts=["One", "Two", "Three"])))
        self.assertIn("under half of the menu items are on", self.wrong(app(on=2), app()))
        self.assertEqual(self.wrong(app(), app(texts=["One"])), [])  # no tree here: nothing is said about texts

    def test_states_of_macos(self):
        self.assertEqual([g.mac_state(x) for x in (None, NONE, app(), {"alive": True}, {"alive": False}, {"alive": True, "use": {"status": {"items": 1}}})], ["not recorded", "unusable", "window", "nothing", "ended", "item"])

    def test_the_recording_that_knows_most_counts(self):
        rich = app(); rich["use"]["explored"] = {"functions": [{"name": "x"}]}
        self.assertEqual(g.genuine({"macos": {"a": app()}, "explore": {"a": rich}})["a"][0], "explore")
        self.assertEqual(g.genuine({"explore": {"a": rich}, "macos": {"a": app()}, "z": {"a": NONE}})["a"][0], "explore")

    def test_against_takes_the_last_name(self):
        """What grades-order says, with against.py's own code; the blind lists aren't laid before it. Skipped once genuine() is repaired: then the finding is done."""
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "reference").mkdir(); (Path(t) / "reference/BLIND").write_text("")
            for n in ("explore-1", "macos-27.3.1"): (Path(t) / "reference" / f"{n}.tar.xz").symlink_to(common.REFERENCE / f"{n}.tar.xz")
            with mock.patch.object(against, "HERE", Path(t)), mock.patch.dict("os.environ"):
                __import__("os").environ.pop("REFERENCE", None)
                known = sum("explored" in (r.get("use") or {}) for r in against.genuine().values())
        if known: self.skipTest(f"repaired: {known} recordings with functions come through")
        self.assertEqual(known, 0)


class Facts(unittest.TestCase):
    def test_a_new_field_is_noticed(self):
        found = u.fields({"use": {"menus": {"on": 3}, "brand new": 1, "web": {"at first": [{"text": "x"}]}}})
        known = {"against.py": u.texts('"""brand new"""\nx["use"]["menus"]["on"]'), "farm.py": {"web", "text"}}
        v = u.sort(found, known)
        self.assertEqual((v["use.menus.on"], v["use.brand new"], v["use.web.text"]), ("compared", "unread", "graded only"))


if __name__ == "__main__": unittest.main()
