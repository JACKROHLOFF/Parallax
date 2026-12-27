#!/usr/bin/env python3
"""Tests of gates.py and api_coverage.py with small made-up records: python3 -B tests/test_gates.py"""
import sys, tempfile, unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
import api_coverage as cover, gates, seam

RECORD = "\n".join(l.replace(" | ", "\t") for l in """R | arm
I | 0 | App | 0
K | NSWindow | NSResponder | NSObject
K | App.Window | NSWindow | NSResponder | NSObject
K | NSButtonCell | NSActionCell | NSCell | NSObject
K | NSEvent | NSObject
K | __NSCFLocalDataTask | NSURLSessionTask | NSObject
K | XYThing | NSObject
m | 1 | M | 0+10 | App.Window | isOnActiveSpace
= | 1 | 1
m | 2 | M | 0+20 | NSButtonCell | action
= | 2 | @go:
m | 3 | M | 0+30 | NSEvent | clickCount
= | 3 | 1
m | 4 | M | 0+40 | __NSCFLocalDataTask | originalRequest
= | 4 | <NSURLRequest>
m | 5 | M | 0+44 | XYThing | hello
= | 5 | void
P | 6 | menu File > New [new:]
m | 7 | M | 0+50 | NSWindow | setAnimationBehavior: | 2
= | 7 | void
m | 8 | M | 0+58 | NSWindow | level
= | 8 | 0
c | 9 | M | - | -App.Delegate | applicationDockMenu: | <NSApplication>
= | 9 | <NSMenu>
P | 10 | menu File > New [new:] / button 'OK' [go:]
c | 11 | M | - | -App.Delegate | showPreferences: | <NSMenuItem>
= | 11 | void
P | 12 | menu App > Settings [showPreferences:]
c | 13 | M | - | -App.Delegate | showPreferences: | <NSMenuItem>
= | 13 | void
P | 14 | """.split("\n"))


def record(text=RECORD):
    with tempfile.TemporaryDirectory() as t:
        p = Path(t, "app.txt"); p.write_text(text); return seam.Record(p)


def known(**more):
    k = lambda kind, gives, repaired=None: {"kind": kind, "gives": gives, "from": "test", "repaired": repaired}
    return gates.Known({("NSWindow", "-isOnActiveSpace"): k("constant", "NO"), ("NSCell", "-action"): k("zero", "0"), ("NSEvent", "-clickCount"): k("zero", "0"), ("NSURLSessionTask", "-originalRequest"): k("constant", "nil"),
                        ("NSWindow", "-setAnimationBehavior:"): k("inert", "nothing", "x.patch"), ("NSWindow", "-level"): k("zero", "0")}, classes={"XYThing": None}, clusters={"NSEvent"},
                       unasked={s: {"framework": "AppKit", "protocol": p, "repaired": None} for s, p in (("applicationDockMenu:", "NSApplicationDelegate"), ("showPreferences:", "IMKStateSetting"))},
                       public={"NSActionCell": {"-action"}, "NSCell": {"-action"}, "NSWindow": {"-isOnActiveSpace", "-level"}, "NSEvent": {"-clickCount"}}, **more)


class Sources(unittest.TestCase):
    def test_selector(self):
        self.assertEqual(gates.selector("- (void)setA:(NSArray<id> *)a with:(void (^)(BOOL ok))b"), "-setA:with:")
        self.assertEqual(gates.selector("+ (NSString *)name "), "+name")

    def test_bodies(self):
        some = gates.methods('@implementation A (B)\n- (BOOL)yes\n{\n    return YES;\n}\n- (id)stub:(id)x\n{\n    NSLog(@"Stub called: -[A stub:]");\n    return nil;\n}\n- (void)calm\n{\n    // macOS shows no effect of this call, and nothing here depends on it.\n}\n- (int)works\n{\n    if (x) { return 1; }\n    return [self other];\n}\n@end')
        self.assertEqual({k[1]: gates.judged(b) for k, b in some.items()}, {"-yes": ("constant", "YES"), "-stub:": ("stub", "nil"), "-calm": ("silent", "nothing"), "-works": ("", None)})

    def test_patch(self):
        done, text = gates.touched("--- a/NSFoo.m\n+++ b/NSFoo.m\n@@ -1,3 +1,4 @@ @implementation NSFoo\n - (void)old\n {\n+    [self work];\n }\n+- (id)fresh:(id)x {\n+    return x;\n+}\n - (void)same {\n }\n")
        self.assertEqual(done, {("NSFoo", "-old"), ("NSFoo", "-fresh:")}); self.assertIn("[self work]", text)

    def test_mentions(self):
        self.assertEqual(gates.mentions("[d a:x b:y]; f(@selector(c:d:)); [d plain]; [d e:x];\n[z f:x]", {"a:b:", "c:d:", "plain", "e:f:", "g"}), {"a:b:", "c:d:", "plain"})


class Answers(unittest.TestCase):
    def test_differs(self):
        for gives, back, want in (("0", ["1"], True), ("0", ["0"], False), ("nil", ["<NSMenu>"], True), ("nil", ["nil"], False), ("nil", ["array0()"], None), ("YES", ["1"], False), ("0", ["void"], None), ("0", ["{{0,0},{1,0}}"], True), ("0", ["{0,0}"], False), ("nil", None, None), ("13.0", ["15"], True)):
            self.assertIs(gates.differs(gives, back), want, (gives, back))


class Gates(unittest.TestCase):
    def setUp(self): self.gates, self.parts = gates.look(record(), known()); self.by = {g["key"]: g for g in self.gates}

    def test_found_in_order(self):
        self.assertEqual([(g["n"], g["key"], g["sort"]) for g in self.gates], [(1, "-[NSWindow isOnActiveSpace]", "answer"), (2, "-[NSEvent clickCount]", "cluster"), (3, "-[NSURLSessionTask originalRequest]", "cluster"), (4, "class XYThing", "absent"),
                                                                               (5, "-[NSWindow setAnimationBehavior:]", "effect"), (6, "NSApplicationDelegate applicationDockMenu:", "callback"), (7, "IMKStateSetting showPreferences:", "callback")])

    def test_a_class_in_between_answers_itself(self): self.assertNotIn("-[NSCell action]", self.by)

    def test_same_answer_is_no_gate(self): self.assertNotIn("-[NSWindow level]", self.by)

    def test_an_action_is_no_callback(self): self.assertEqual(self.by["IMKStateSetting showPreferences:"]["times"], 1)  # the one inside "[showPreferences:]" is left out

    def test_what_lies_behind(self):
        self.assertEqual((len(self.parts), self.by["-[NSWindow isOnActiveSpace]"]["behind"], self.by["-[NSWindow setAnimationBehavior:]"]["behind"]), (3, 3, 2))

    def test_table(self):
        rows = {r["gate"]: r for r in gates.table({"a": (self.gates, self.parts, "l"), "b": (self.gates, self.parts, "l")}, {"-[NSWindow setAnimationBehavior:]": [3, 3]})}
        self.assertEqual(rows["-[NSWindow isOnActiveSpace]"]["score"], 1.0 * 2 * 6); self.assertEqual(rows["-[NSWindow setAnimationBehavior:]"]["score"], round(0.3 * 2 * 4 / 4, 1)); self.assertEqual(rows["-[NSWindow setAnimationBehavior:]"]["state"], "maybe repaired")

    def test_spearman(self): self.assertEqual((gates.spearman([1, 2, 3], [3, 2, 1]), gates.spearman([1, 1, 1], [1, 2, 3])), (-1.0, 0.0))


class Coverage(unittest.TestCase):
    def test_pairs(self):
        a, b = cover.pairs(record(), known().public)
        self.assertEqual(a, {("NSWindow", "-isOnActiveSpace"), ("NSActionCell", "-action"), ("NSEvent", "-clickCount"), ("NSWindow", "-level")}); self.assertIn(("XYThing", "-hello"), b)

    def test_curve(self):
        self.assertEqual(cover.curve([{1, 2}, {1, 2}, {1, 2}], 5), [2, 2, 2]); self.assertAlmostEqual(cover.growth(cover.curve([{i} for i in range(8)], 5)), 1); self.assertAlmostEqual(cover.growth([2] * 8), 0)

    def test_area(self): self.assertEqual((cover.area("NSView", "-draggingEntered:"), cover.area("NSUndoManager", "-undo"), cover.area("NSString", "-length")), ("drag and drop", "undo", "Foundation's values, files, threads"))


if __name__ == "__main__": unittest.main()
