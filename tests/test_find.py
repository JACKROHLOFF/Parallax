import os
import platform
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path

from parallax import find
from parallax.find import Call, Reader, Unclear, checks, written

HELPERS = "static int one(void) { return 1; }\nstatic int two(void) { return one() + 1; }\nstatic int three(void) { return 3; }\n"


def said(answer, kind="id"):
    reader = Reader(answer)
    out = checks(reader, kind, "x")
    if not reader.done():
        raise Unclear(reader.text[reader.at :])
    return out


class Answers(unittest.TestCase):
    def test_values(self):
        for answer, kind, wanted in (
            ("nil", "NSString *", ["x == nil"]),
            ("5", "long", ["x == 5"]),
            ("9223372036854775807", "unsigned long", ["x == NSNotFound"]),
            ("18446744073709551615", "unsigned long", ["x == 18446744073709551615ULL"]),
            ("-9223372036854775808", "long", ["x == LLONG_MIN"]),
            ("0.333333", "double", ["NEAR(x, 0.333333)"]),
            ("nan", "double", ["isnan(x)"]),
            ("-inf", "double", ["x == -INFINITY"]),
            ("{2 5}", "struct _NSRange", ["NSEqualRanges(x, NSMakeRange(2, 5))"]),
            ("{30 12.5}", "struct CGSize", ["(x).width == 30", "NEAR((x).height, 12.5)"]),
            ('"a \\\\ b"', "NSString *", ['[x isEqual: @"a \\\\ b"]']),
            ('array2("a", 3)', "NSArray *", ['[x isEqual: [NSArray arrayWithObjects: @"a", [NSNumber numberWithLongLong: 3], nil]]']),
            ('dictionary1("k": array0())', "NSDictionary *", ['[x isEqual: [NSDictionary dictionaryWithObjectsAndKeys: [NSArray array], @"k", nil]]']),
            ("url http://a.b/c", "NSURL *", ['[[x absoluteString] isEqual: @"http://a.b/c"]']),
            ("data 2 fffe", "NSData *", ['[x isEqual: [NSData dataWithBytes: "\\xff\\xfe" length: 2]]']),
        ):
            self.assertEqual(said(answer, kind), wanted, answer)

    def test_text_beyond_ascii(self):
        self.assertEqual(find.literal(find.unescape("\\u00e4 \\ud83d\\udc67")), '[NSString stringWithUTF8String: "\\303\\244 \\360\\237\\221\\247"]')

    def test_what_cant_be_written_down_is_left_out(self):
        for answer, kind in (("array14(\"a\", \"b\")", "NSArray *"), ("<object>", "id"), ("data 100 00ff", "NSData *"), ('"\\ud83d"', "NSString *"), ("array1(0.333333)", "NSArray *"), ("pointer", "const char *"), ("<NSLocale en_US>", "NSLocale *")):
            with self.assertRaises(Unclear, msg=answer):
                said(answer, kind)

    def test_calls(self):
        types = {"": "void", "name": "NSString *", "count": "unsigned long"}
        lines = written(Call("1", "[Thing thing]", ["@\"a\"", "2"], 'void count=2; name="a, b; c"', ""), "Thing", "-", "setName:count:", types)
        self.assertEqual(lines, ["Thing *receiver = [Thing thing];", '[receiver setName:@"a" count:2];', "CHECK([receiver count] == 2);", 'CHECK([[receiver name] isEqual: @"a, b; c"]);'])
        self.assertEqual(written(Call("1", "Thing", ["1"], "raises NSRangeException", ""), "Thing", "+", "at:", {"": "id"}), ['CHECK_RAISES(@"NSRangeException", [Thing at:1]);'])
        lines = written(Call("1", "Thing", ["ERROR"], "nil error: error NSCocoaErrorDomain 260", ""), "Thing", "+", "read:", {"": "NSString *"})
        self.assertEqual(lines, ["NSError *error = nil;", "id answer = [Thing read:&error];", "CHECK(answer == nil);", 'CHECK([[error domain] isEqual: @"NSCocoaErrorDomain"] && [error code] == 260);'])
        for answer in ("void ", "ends (SIGSEGV)", '"/Users/lab"', "absent"):
            with self.assertRaises(Unclear, msg=answer):
                written(Call("1", "Thing", [], answer, ""), "Thing", "+", "go", types)


class Drawing(unittest.TestCase):
    def table(self, differ, same):
        table = object.__new__(find.Table)
        table.group, table.version, table.helpers, table.types = "foundation", "27", HELPERS, defaultdict(dict)
        key = ("NSNumber", "+", "numberWithInt:")
        table.returns, table.sent = {key: "NSNumber *"}, Counter({"numberWithInt:": 3})
        table.calls = {key: [Call(str(n), "NSNumber", [str(n)], str(n), "nil" if n < differ else str(n)) for n in range(differ + same)]}
        return table

    def test_shown_and_sealed(self):
        (one, text, hidden), = find.draw(self.table(9, 5), None, "seed")
        self.assertEqual((len(one.shown), len(one.guards), len(one.sealed)), (4, 3, 5))
        self.assertFalse(set(one.shown) & set(one.sealed))
        for number in one.sealed:
            self.assertNotIn(f"numberWithInt:{number}]", text)
            self.assertIn(f"numberWithInt:{number}]", hidden)
        self.assertEqual((one.method, one.name, one.asked), ("+[NSNumber numberWithInt:]", "nsnumber-number-with-int-macos", 3))
        self.assertEqual(find.draw(self.table(9, 5), None, "seed")[0][1], text)

    def test_nothing_to_seal_is_no_case(self):
        self.assertEqual(find.draw(self.table(1, 5), None, "seed"), [])
        self.assertEqual(find.draw(self.table(9, 5), None, "seed", least=4), [])
        self.assertEqual(len(find.draw(self.table(2, 0), None, "seed")), 1)

    def test_only_the_helpers_that_are_needed(self):
        text = find.program("A", "+", "b", "27", [["CHECK(two() == 2);"]], HELPERS)
        self.assertLess(text.index("one(void)"), text.index("two(void)"))
        self.assertNotIn("three", text)

    def test_kept_and_read_again(self):
        with tempfile.TemporaryDirectory() as folder:
            (one, text, hidden), = find.draw(self.table(4, 1), None, "seed")
            path = find.keep(Path(folder), one, text, hidden)
            self.assertEqual((find.load(path), path.read_text(), path.with_suffix(".sealed.m").read_text()), (one, text, hidden))


class Asking(unittest.TestCase):
    def drive(self, program):
        """What drive.py says when this script takes the place of the program with the calls"""
        with tempfile.TemporaryDirectory() as folder:
            script, cases = Path(folder, "program"), Path(folder, "cases")
            script.write_text(f"#!/bin/sh\n{program}\n")
            script.chmod(0o755)
            cases.write_text("0\tNSString\t-\tlength\t0\n1\tNSString\t-\tlength\t1\n")
            done = subprocess.run([sys.executable, find.CALLS / "drive.py", script, cases, Path(folder, "out")], capture_output=True, text=True)
            return done.returncode, Path(folder, "out").read_text(), done.stderr

    def test_a_program_that_answers(self):
        code, out, _ = self.drive("printf '=0\\t5\\n=1\\t7\\nEND\\n'")
        self.assertEqual((code, out), (0, "0\t5\n1\t7\n"))

    def test_a_difference_is_shown_as_somebody_would_type_it(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in {
                "macos.tsv": "0\traises NSRangeException\n1\t5\n2\t\"\"\n3\t1\n",
                "x.tsv": "0\tends (SIGSEGV)\n1\t5\n2\tnil\n3\t0\n",
                "x.cases": "0\tNSMutableString\t-\tlength\t0\n1\tNSMutableString\t-\tlength\t1\n2\tNSMutableString\t+\tstring\t0\n3\tNSMutableString\t-\taMethodWithANameThatLeavesNoRoomForTheReceiver\t0\n",
                "survey.tsv": "C\tFoundation\tNSMutableString\tNSString\n",
            }.items():
                Path(folder, name).write_text(text)
            command = [sys.executable, find.CALLS / "against.py", "foundation", Path(folder, "x.tsv"), Path(folder, "x.cases")]
            said = subprocess.run(command, env={**os.environ, "MACOS": str(Path(folder, "macos.tsv"))}, capture_output=True, text=True, check=True).stdout
            self.assertIn("1 of 4 answers are macOS's", said)
            self.assertIn('  receiver = [NSMutableString stringWithString:@"Hello World"]\n  [receiver aMethodWithANameThatLeavesNoRoomForTheReceiver]\n    macOS    1\n    Darling  0', said)
            self.assertIn('-[NSMutableString length]  1 of 2 calls differ\n  [[NSMutableString stringWithString:@"Hello World"] length]\n    macOS    raises NSRangeException\n    Darling  ends (SIGSEGV)', said)
            self.assertIn('+[NSMutableString string]  1 of 1 calls differ\n  [NSMutableString string]\n    macOS    ""\n    Darling  nil', said)
            Path(folder, "survey.tsv").unlink()
            self.assertIn("  [#0 length]", subprocess.run(command, env={**os.environ, "MACOS": str(Path(folder, "macos.tsv"))}, capture_output=True, text=True, check=True).stdout)

    def test_a_program_that_never_starts_is_no_answer(self):
        code, _, said = self.drive("exit 2")
        self.assertEqual(code, 1)
        self.assertIn("no call was asked", said)


@unittest.skipUnless(platform.system() == "Darwin", "asks a Mac")
class OnAMac(unittest.TestCase):
    def confirm(self, line, sealed="CHECK(1);"):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "t.m")
            for end, one in ((".m", line), (".sealed.m", sealed)):
                path.with_suffix(end).write_text(find.program("NSNumber", "+", "numberWithInt:", "27", [[one]], ""))
            return find.confirm(path)["result"]

    def test_right_wrong_and_broken(self):
        self.assertEqual(self.confirm("CHECK([[NSNumber numberWithInt:3] doubleValue] == 3);"), "passes")
        self.assertEqual(self.confirm("CHECK([[NSNumber numberWithInt:3] doubleValue] == 4);"), "fails")
        self.assertEqual(self.confirm('CHECK_RAISES(@"NSRangeException", [[NSArray array] objectAtIndex:1]);'), "passes")
        self.assertEqual(self.confirm("CHECK(nowhere);"), "doesn't compile")
        if len(find.processors()) > 1:  # the integer of a number that has none
            self.assertEqual(self.confirm("CHECK([[NSNumber numberWithDouble:NAN] longLongValue] == 0);"), "fails")
        self.assertEqual(self.confirm("CHECK(1);", "CHECK(0);"), "sealed calls: fails")

    def test_it_cant_write(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(self.confirm(f'CHECK(![@"x" writeToFile:@"{folder}/x" atomically:NO encoding:4 error:NULL]);'), "passes")
            self.assertEqual(list(Path(folder).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
