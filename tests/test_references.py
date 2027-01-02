"""What differs, and why: on recordings in which the differences were planted, so that it is known what has to come out"""

import json
import lzma
import tempfile
import unittest
from pathlib import Path

from parallax import recording, references
from parallax.references import Reference, Suite, compare, judge


def mac(version="27.3.1", build="26C91", kind="virtual", machine="arm64", answers=None, unsteady=None, walled=False, rounds=3, questions="q", **who) -> Reference:
    return Reference({"kind": kind, "version": version, "build": build, "machine": machine, "model": "", "locale": "en_US", "zone": "GMT", **who},
                     {"s": Suite(questions, answers or {}, rounds, unsteady or {}, walled, "p", {"date": "2027"})})


class Compare(unittest.TestCase):
    def test_each_cause_is_found_and_no_other(self):
        """A full cross of version, kind and processor: what is planted is what comes out"""
        some = []
        for version, build in (("15.6.1", "24G90"), ("26.6.2", "25G83"), ("27.3.1", "26C91")):
            for kind in ("virtual", "native"):
                for machine in ("arm64", "x86_64"):
                    answers = {"same": "1", "version": "old" if version < "26" else "new", "kind": kind, "processor": machine, "both": f"{version} {kind}"}
                    some.append(mac(version, build, kind, machine, answers))
        found = {one.key: one.causes for one in compare(some, "s").differences}
        self.assertEqual(found, {"version": ["version"], "kind": ["kind"], "processor": ["processor"], "both": ["version", "kind"]})
        self.assertEqual(compare(some, "s").same, 1)
        change = next(one for one in compare(some, "s").differences if one.key == "version").changes
        self.assertEqual(change, [("15.6.1 24G90", "26.6.2 25G83")])

    def test_a_cause_is_only_named_if_nothing_else_differs(self):
        some = [mac("15.6.1", "24G90", "virtual", answers={"1": "a"}), mac("27.3.1", "26C91", "native", answers={"1": "b"})]
        one = compare(some, "s").differences[0]
        self.assertEqual((one.causes, one.could_be), ([], ["version", "kind"]))
        # A third one settles it
        some.append(mac("27.3.1", "26C91", "virtual", answers={"1": "b"}))
        self.assertEqual(compare(some, "s").differences[0].causes, ["version"])

    def test_the_sandbox_is_a_cause_too(self):
        some = [mac(answers={"1": "a"}), mac("27.3", "26C80", answers={"1": "b"}, walled=True)]
        self.assertEqual(compare(some, "s").differences[0].could_be, ["version", "walled"])

    def test_what_isnt_steady_says_nothing(self):
        some = [mac("15.6.1", "24G90", answers={"1": "a", "2": "x"}), mac(answers={"2": "x"}, unsteady={"1": ["b", "c"]})]
        found = compare(some, "s")
        self.assertEqual((found.differences, found.unsteady, found.same), ([], {"1"}, 1))

    def test_an_answer_that_is_missing_is_no_difference(self):
        found = compare([mac("15.6.1", "24G90", answers={"1": "a"}), mac(answers={"1": "a", "2": "b"})], "s")
        self.assertEqual((found.differences, found.partly, found.same), ([], {"2"}, 1))

    def test_other_questions_arent_compared(self):
        found = compare([mac("15.6.1", "24G90", answers={"1": "a"}), mac(answers={"1": "b"}), mac("14.6.1", "23G93", answers={"1": "c"}, questions="older")], "s")
        self.assertEqual(list(found.left_out), ["14.6.1-23G93-virtual-arm64"])
        self.assertEqual(len(found.differences), 1)

    def test_asked_once_is_said(self):
        self.assertIn("asked only once", " ".join(compare([mac(answers={"1": "a"}, rounds=1), mac("15.6.1", "24G90", answers={"1": "a"})], "s").remarks))

    def test_where_a_mac_keeps_its_files_is_no_difference(self):
        a, b = '"/private/var/folders/1x/abc_0000gn/T/f" /Users/jo/x', '"/var/folders/zz/yyy_0000gp/T/f" /Users/parallax/x'
        self.assertEqual(compare([mac(answers={"1": a}), mac("15.6.1", "24G90", answers={"1": b})], "s").differences, [])

    def test_the_page(self):
        text = references.page(compare([mac("15.6.1", "24G90", answers={"1": json.dumps({"end": "exit 0", "out": "same\nold"})}), mac(answers={"1": json.dumps({"end": "signal 6", "out": "same\nnew"})})], "s"))
        for wanted in ("macOS's version", "**virtual**", "old", "signal 6", "1 between 15.6.1 24G90 and 27.3.1 26C91"):
            self.assertIn(wanted, text)
        self.assertNotIn("same | ", text)


class Judge(unittest.TestCase):
    OLD = {"1": "a", "2": "old", "3": "old", "4": "old", "5": "a", "6": "v"}
    NEW = {"1": "a", "2": "new", "3": "new", "4": "new", "5": "a", "6": "v"}

    def some(self):
        return [mac("15.6.1", "24G90", answers=self.OLD), mac(answers=self.NEW), mac(kind="native", answers={**self.NEW, "6": "n"})]

    def verdicts(self, some=None, **more):
        return {one.key: one.verdict for one in judge(some or self.some(), "s", {"1": "a", "2": "old", "3": "new", "4": "other", "5": "b", "6": "v"}, **more)}

    def test_against_all(self):
        self.assertEqual(self.verdicts(), {"1": "right", "2": "right for some", "3": "right for some", "4": "wrong for all", "5": "wrong", "6": "right on a virtual Mac only"})

    def test_like_one_version(self):
        its = self.verdicts(like="27")
        self.assertEqual((its["1"], its["2"], its["3"], its["4"], its["5"]), ("right", "wrong", "right", "wrong", "wrong"))
        self.assertEqual(self.verdicts(like="15")["2"], "right")
        with self.assertRaisesRegex(ValueError, "no macOS 14"):
            self.verdicts(like="14")

    def test_only_settled_ones_go_on_to_a_repair(self):
        judged = judge(self.some(), "s", {})
        self.assertEqual(references.settled(judged), {"1": ["15.6.1", "27.3.1"], "5": ["15.6.1", "27.3.1"]})
        self.assertEqual(references.settled(judge(self.some(), "s", {}, like="27.3"))["2"], ["27.3.1"])

    def test_an_empty_answer_is_one(self):
        some = [mac("15.6.1", "24G90", answers={"1": ""}), mac(answers={"1": ""})]
        self.assertEqual(references.settled(judge(some, "s", {"1": ""})), {"1": ["15.6.1", "27.3.1"]})

    def test_what_isnt_macos_is_never_a_measure(self):
        with self.assertRaisesRegex(ValueError, "real macOS"):
            judge([mac(kind="simulated", answers={"1": "a"})], "s", {"1": "a"})
        some = [*self.some(), mac("99", "X", kind="simulated", answers={"1": "zzz"})]
        self.assertEqual(self.verdicts(some)["1"], "right")

    def test_unclear_is_no_measure(self):
        some = [mac("15.6.1", "24G90", answers={"1": "a"}), mac(kind="native", answers={"1": "b"})]
        self.assertEqual(self.verdicts(some)["1"], "no measure")


class Kept(unittest.TestCase):
    def test_there_and_back(self):
        answers = {"10": "x\ty", "9": "\u2028 \x85 é", "a": "", "b": "\udcff"}
        with tempfile.TemporaryDirectory() as folder:
            at = references.write(Path(folder), mac(answers=answers, unsteady={"z": ["1", "2"]}))
            self.assertEqual(at.name, "27.3.1-26C91-virtual-arm64")
            again = references.load(Path(folder))
            self.assertEqual((again[0].suites["s"].answers, again[0].suites["s"].unsteady), (answers, {"z": ["1", "2"]}))
            # Another suite comes beside it, a new recording of the same takes its place
            other = mac()
            other.suites = {"t": Suite("q", {"1": "a"})}
            references.write(Path(folder), other)
            references.write(Path(folder), mac(answers={"1": "new"}))
            self.assertEqual({name: suite.answers for name, suite in references.load(Path(folder))[0].suites.items()}, {"s": {"1": "new"}, "t": {"1": "a"}})
            # One that was cut short is noticed
            (at / "s.tsv.xz").write_bytes(lzma.compress(b""))
            with self.assertRaisesRegex(ValueError, "doesn't hold as many"):
                references.load(Path(folder))

    def test_virtual_and_native_stay_apart(self):
        with tempfile.TemporaryDirectory() as folder:
            references.write(Path(folder), mac(answers={"1": "a"}))
            references.write(Path(folder), mac(kind="native", answers={"1": "b"}))
            self.assertEqual([one.name for one in references.load(Path(folder))], ["27.3.1-26C91-native-arm64", "27.3.1-26C91-virtual-arm64"])
            with self.assertRaisesRegex(ValueError, "darling is no Mac"):
                references.write(Path(folder), mac(kind="darling"))

    @unittest.skipUnless(recording.CALLS.is_dir(), "the lab isn't here")
    def test_the_answers_from_before(self):
        before = recording.recorded_before()
        self.assertEqual([one.name for one in before], ["27.3.1-26C91-virtual-arm64"])
        self.assertEqual({name: len(suite.answers) for name, suite in before[0].suites.items()}, {"calls-foundation": 15554, "calls-appkit": 17664})
        # The cleaning is the same as the one that Darling's answers go through
        import re
        its = {"re": re}
        exec(re.search(r"^OUTSIDE = \[.*?\)\]$", (recording.CALLS / "against.py").read_text(), re.M | re.S)[0], its)
        for text in ("/Volumes/SystemRoot/probes/calls-12/home/x", "/Volumes/SystemRoot/System", "/private/var/folders/a/b/T/x", "/Users/jo/x <NSObject: 0x*>", "AABBCCDD-0011-2233-4455-66778899aabb", "/Users/jo/a/work-calls/f", "/private/etc/x"):
            theirs = text
            for pattern, word in its["OUTSIDE"]:
                theirs = pattern.sub(word, theirs)
            self.assertEqual(references.plain(text), theirs)


if __name__ == "__main__":
    unittest.main()
