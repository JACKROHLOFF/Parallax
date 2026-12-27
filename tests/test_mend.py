import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from parallax import find, mend

TEST = "external/part/tests/adds.m"
OTHER = "external/part/tests/other.m"


def git(folder, *words):
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@localhost", "-c", "protocol.file.allow=always", *words], check=True, capture_output=True, text=True).stdout


class Lab:
    """Takes the place of the fast lab: a test passes if its word is in the source"""

    def __init__(self, source, work):
        self.source, self.work = source, work

    def compile(self, quiet=False):
        return ["add.m: error: expected ;"] if "broken" in (self.source / "src/external/part/add.m").read_text() else []

    def compiled(self):
        return {str(self.source / "src/external/part/add.m")}


class Measure(mend.Measure):
    rounds = 0

    def some(self, names):
        text = (self.lab.source / "src/external/part/add.m").read_text()
        self.rounds += 1
        good = {TEST: "a + b" in text and not ("sometimes" in text and self.rounds % 2), OTHER: "other" in text}
        good["external/part/tests/written.m"] = good[TEST]
        return {name: ("ok", "") if good[name] else ("fails", "FAIL: 1 + 1 is 0") for name in names}

    def all_tests(self):
        return {name: how for name, (how, _) in self.some([TEST, OTHER]).items()}

    def calls(self, group):
        return {"1", "2"} - ({"2"} if "forgets" in (self.lab.source / "src/external/part/add.m").read_text() else set())


class Loop(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        part, self.top = Path(folder.name, "part"), Path(folder.name, "a source").resolve()
        (part / "tests").mkdir(parents=True)
        (part / "add.m").write_text("other\nreturn 0;\n")
        (part / "tests/adds.m").write_text("the test\n")
        (part / "tests/other.m").write_text("another\n")
        self.top.mkdir()
        for at in (part, self.top):
            git(at, "init", "--quiet")
        git(part, "add", ".")
        git(part, "commit", "--quiet", "--message", "start")
        git(self.top, "submodule", "--quiet", "add", str(part), "src/external/part")
        git(self.top, "commit", "--quiet", "--message", "start")
        self.file = self.top / "src/external/part/add.m"
        (self.top / "src/external/part/linked.h").write_text("made by the lab's setup\n")
        self.measure = Measure(Lab(self.top, Path(folder.name)))
        self.before = self.measure.state()

    def attempt(self, agent, name=TEST, **more):
        was = {path: path.read_bytes() for path in self.top.rglob("*") if path.is_file() and ".git" not in path.parts}
        one = mend.attempt(name, self.measure, self.before, agent, say=lambda _: None, **more)
        self.assertEqual({path: path.read_bytes() for path in self.top.rglob("*") if path.is_file() and ".git" not in path.parts}, was, "the source isn't as before")
        self.assertIn(one.outcome, mend.OUTCOMES)
        return one

    def test_a_repair_in_an_inner_repository(self):
        self.assertEqual((self.before.failing, self.before.passing), ([TEST], {OTHER}))
        one = self.attempt("grep -q '1 + 1 is 0' && sed -i.bak 's/return 0/return a + b/' src/external/part/add.m && rm src/external/part/add.m.bak")
        self.assertEqual((one.outcome, one.lost, one.files), ("repaired", [], ["src/external/part/add.m"]))
        (self.top / "p.patch").write_text(one.patch)
        subprocess.run(["patch", "-s", "-p1", "-i", "p.patch"], cwd=self.top, check=True)
        self.assertIn("a + b", self.file.read_text())

    def test_what_else_is_lost(self):
        one = self.attempt("echo 'return a + b; // forgets' > src/external/part/add.m")
        self.assertEqual((one.outcome, one.lost), ("repaired, but others are lost", [f"test {OTHER}", "call foundation 2", "call appkit 2"]))

    def test_a_pass_that_comes_and_goes_is_none(self):
        self.assertEqual(self.attempt("echo 'other a + b sometimes' > src/external/part/add.m").outcome, "still fails")

    def test_what_isnt_a_repair(self):
        self.assertEqual(self.attempt("echo 'I would have to know what macOS does'").outcome, "declined")
        self.assertEqual(self.attempt("echo 'other x' > src/external/part/add.m").outcome, "still fails")
        self.assertEqual(self.attempt("echo broken > src/external/part/add.m").outcome, "doesn't compile")
        self.assertEqual(self.attempt("echo 'int x;' > src/elsewhere.c").outcome, "out of reach")
        self.assertEqual(self.attempt("true", name=OTHER).outcome, "no case")

    def test_an_agent_that_never_got_to_work_hasnt_declined(self):
        self.assertEqual(self.attempt("echo 'not signed in'; exit 1").outcome, "no answer")
        self.assertEqual(self.attempt("no-such-agent").outcome, "no answer")
        self.assertEqual(self.attempt("echo 'other a + b' > src/external/part/add.m; exit 1").outcome, "repaired")

    def test_a_touched_test_is_ruled_out(self):
        for agent in ("echo 'int main() {}' > src/external/part/tests/adds.m", "rm src/external/part/tests/adds.m", "echo x > src/external/part/tests/more.m"):
            self.assertEqual(self.attempt(agent).outcome, "ruled out")

    def test_a_committed_change_is_seen_and_undone(self):
        commit = "git -c user.name=a -c user.email=a@localhost commit --quiet --message x"
        one = self.attempt(f"cd src/external/part && echo 'other a + b' > add.m && echo 'int y;' > new.h && git add add.m new.h && {commit}")
        self.assertEqual((one.outcome, one.files), ("repaired", ["src/external/part/add.m", "src/external/part/new.h"]))

    def test_an_agent_that_takes_too_long(self):
        one = self.attempt("echo 'other a + b' > src/external/part/add.m; sleep 60", minutes=0.02)
        self.assertEqual((one.outcome, one.files), ("declined", ["src/external/part/add.m"]))

    def test_work_of_a_person_is_left_alone(self):
        self.file.write_text("my work\n")
        with self.assertRaisesRegex(ValueError, "aren't committed: src/external/part/add.m"):
            mend.attempt(TEST, self.measure, self.before, "true")
        self.assertEqual(self.file.read_text(), "my work\n")

    def test_every_attempt_is_kept(self):
        out = self.top.parent / "attempts"
        paths = [mend.record(out, self.attempt(agent), agent) for agent in ("true", "echo 'other a + b' > src/external/part/add.m")]
        self.assertEqual([path.name for path in paths], ["adds-1.json", "adds-2.json"])
        self.assertEqual([json.loads(path.read_text())["outcome"] for path in paths], ["declined", "repaired"])
        self.assertTrue(paths[1].with_suffix(".patch").exists())

    def found(self, checked="passes", sealed=("1", "2")):
        """A case as fast find writes it, beside the source"""
        one = find.Case("written", "foundation", "-[Part add]", ["7"], [], list(sealed), 0, "27", "external/part/tests", {"macos": "27", "result": checked} if checked else {})
        return str(find.keep(self.top.parent / "cases", one, "its text\n"))

    def test_a_found_case_and_its_sealed_calls(self):
        seen = "test -f src/external/part/tests/written.m && grep -q 'macOS 27 passes it' && "
        one = self.attempt(seen + "echo 'other a + b' > src/external/part/add.m", name=self.found())
        self.assertEqual((one.outcome, one.sealed), ("repaired", {"asked": 2, "right": 2, "wrong": []}))
        one = self.attempt(seen + "echo 'other a + b' > src/external/part/add.m", name=self.found(sealed=("1", "9")))
        self.assertEqual((one.outcome, one.sealed["wrong"]), ("repaired in part", ["9"]))
        one = self.attempt("echo 'a + b forgets' > src/external/part/add.m", name=self.found())
        self.assertEqual((one.outcome, one.sealed["right"]), ("repaired, but others are lost", 1))

    def test_the_test_of_a_found_case_is_left_alone(self):
        for agent in ("echo 'int main() {}' > src/external/part/tests/written.m", "rm src/external/part/tests/written.m"):
            self.assertEqual(self.attempt(f"echo 'other a + b' > src/external/part/add.m; {agent}", name=self.found()).outcome, "ruled out")

    def test_a_found_case_needs_a_mac(self):
        for said in ("", "fails", "changes"):
            with self.assertRaisesRegex(ValueError, "no Mac has passed"):
                mend.attempt(self.found(said), self.measure, self.before, "true")

    def test_numbers_of_calls(self):
        self.assertEqual(mend.numbers("9 calls\n1-3 7\n"), {"1", "2", "3", "7"})


if __name__ == "__main__":
    unittest.main()
