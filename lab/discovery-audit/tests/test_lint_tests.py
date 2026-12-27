"""python3 -B -m unittest discover -s discovery-audit/tests (from lab)"""
import json, sys, tempfile, unittest
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import findings_tests, lint_tests
from lint_tests import Test

HEAD = '''#import <AppKit/AppKit.h>
static int failures;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\\n", __LINE__, #c); failures++; } } while (0)
'''


def main(body, before="", end="return failures != 0;"): return Test("t", f"{HEAD}{before}\nint main(void) {{\n{body}\n{end}\n}}\n", "t.m")
def kinds(t): return [k for _, k in t.checks]


class Classes(unittest.TestCase):
    def is_(self, kind, body, **more): self.assertEqual(main(body, **more).kind, kind, body)

    def test_vacuous(self):
        self.is_("vacuous", 'printf("%s\\n", [[NSFont systemFontOfSize: 12] fontName].UTF8String);', end="return 0;")
        self.is_("vacuous", 'NSView *v = [NSView new]; if ([v isHidden]) printf("FAIL\\n");', end="return 0;")  # says FAIL, ends with 0
        self.is_("vacuous", 'CHECK(1); CHECK(YES);')
        self.is_("vacuous", "")

    def test_words_in_comments_and_texts(self):
        self.is_("vacuous", '// CHECK([a count] == 3); return 1;\n/* exit(1); assert(x == 2); */ printf("CHECK(a == 3); return 1; // exit(1)");', end="return 0;")
        self.is_("vacuous", 'const char *s = "\\"; failures++; if (x == 2) return 1; \\"";', end="return 0;")
        self.is_("vacuous", '#if 0\nCHECK(a == 3);\n#endif', end="return 0;")
        self.is_("value", 'CHECK([[v title] isEqual: @"}{ // not a comment"]);')

    def test_presence(self):
        self.is_("presence", "NSView *v = [NSView new]; CHECK(v != nil); CHECK(v); CHECK([v respondsToSelector: @selector(foo)]); CHECK([[v subviews] count] > 0);")
        self.is_("presence", "id v = [NSView new]; if (v == nil) { failures++; }")  # the question is turned round
        self.is_("presence", "id v = [NSView new]; if (v == nil) return 1;", end="return 0;")
        self.is_("presence", 'CHECK(NSClassFromString(@"NSTouchBar") != Nil); CHECK(dlsym(RTLD_DEFAULT, "f")); CHECK(CGSetIt(3) == kCGErrorSuccess);')

    def test_roundtrip(self):
        self.is_("roundtrip", 'NSButton *b = [NSButton new]; b.title = @"x"; CHECK([b.title isEqual: @"x"]); [b setTag: 7]; CHECK([b tag] == 7); [b setHidden: YES]; CHECK([b isHidden] == YES);')
        self.is_("value", 'NSButton *b = [NSButton new]; b.title = @"x"; CHECK([b.title isEqual: @"y"]);')
        self.is_("value", "NSView *b = [NSView new]; [b setTag: 7]; [b resetAll]; CHECK([b tag] == 7);")  # something happened between
        self.is_("value", "NSView *b = [NSView new], *c = [NSView new]; [b setTag: 7]; CHECK([c tag] == 7);")

    def test_value(self):
        self.is_("value", "CHECK([[NSView new] tag] == -1 && 1);")
        self.is_("value", "CHECK([x superview] == nil);")
        self.is_("value", "failures += [x count] != 3;")
        self.is_("value", "@try { [x explode]; CHECK(NO); } @catch (NSException *e) { }")
        self.is_("value", "if ([x count] != 3 && failures++ < 20) printf(\"FAIL\");")
        self.is_("value", "", before="static int calls;\n@implementation V\n- (void) mustNot { calls++; }\n@end", end="return calls != 0;")
        self.is_("value", "if ([x count] != 3) failures++; if (failures == 0) return 0;", end="return 1;")
        self.is_("value", "assert([x count] == 3);", end="return 0;")
        self.is_("value", "if (n != 3) __atomic_fetch_add(&failures, 1, 0);")

    def test_checkers(self):
        before = 'static void expect(BOOL ok, const char *what) { printf("%s", what); failures += !ok; }\nstatic void size(NSView *v, double w) { expect(NSWidth(v.frame) == w, "width"); }\n#define THERE(what, x) do { BOOL good_ = (x); failures |= !good_; } while (0)\n'
        t = main('expect([a count] == 2, "two"); expect(font != nil, "a font"); size(v, 4); THERE("there", port != NULL);', before=before); self.assertEqual(kinds(t), ["value", "presence", "value", "presence"])

    def test_macro_that_returns(self):
        self.assertEqual(kinds(main("NEED(1, [a count] == 2); NEED(2, port != NULL);", before="#define NEED(n, c) do { if (!(c)) return n; } while (0)\n", end="return 0;")), ["value", "presence"])

    def test_swift(self):
        t = Test("s", 'var failures = 0\nfunc check(_ what: String, _ ok: Bool) {\n    if !ok { failures += 1 }\n}\ncheck("a", a.count == 3)\nexit(failures == 0 ? 0 : 1)\n', "s.swift"); self.assertEqual(t.kind, "value")
        self.assertEqual(Test("s", 'print("PASS")\n', "s.swift").kind, "vacuous")

    def test_companion(self): self.assertEqual(Test("c", "int helper(void) { return 1; }", "c.c").kind, "companion")


class Flags(unittest.TestCase):
    def test_skips(self):
        self.assertIn("skip-is-ok", main('if (gl == nil) { printf("SKIP: no OpenGL\\n"); return 0; } CHECK(n == 2);').flags)
        self.assertEqual(main('if (gl == nil) { printf("SKIP: no OpenGL\\n"); return 77; } CHECK(n == 2);').flags, {"skip-is-fail"})
        self.assertIn("early-ok", main('if (geteuid() == 0) { printf("PASS\\n"); return 0; } CHECK(n == 2);').flags)
        self.assertNotIn("early-ok", main('CHECK(n == 2); if (failures == 0) { printf("PASS\\n"); return 0; }', end="return 1;").flags)

    def test_raw_count(self): self.assertIn("raw-count", main("CHECK(n == 2);", end="return failures;").flags)


class Files(unittest.TestCase):
    PATCH = """--- /dev/null
+++ b/tests/empty.c
@@ -0,0 +1,2 @@
+// CHECK(1 == 2)
+int main(void) { return 0; }
--- /dev/null
+++ b/tests/real.c
@@ -0,0 +1 @@
+int main(void) { return f() != 3; }
--- a/tests/old.c
+++ b/tests/old.c
@@ -1 +1 @@
-int a;
+int b;
--- /dev/null
+++ b/src/nothing.c
@@ -0,0 +1 @@
+int c;
"""

    def test_patch_and_gate(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); (d / "a.patch").write_text(self.PATCH); (d / "unseen-4.patch").write_text(self.PATCH.replace("empty", "blind")); tests, changed = lint_tests.collect([d])
            self.assertEqual(({t.name: t.kind for t in tests}, changed), ({"empty": "vacuous", "real": "value"}, 1))  # the blind list wasn't opened
            base = d / "base.json"; base.write_text("[]"); quiet, sys.stdout = sys.stdout, open("/dev/null", "w")
            try:
                self.assertEqual(lint_tests.main([str(d / "a.patch"), "--gate", str(base)]), 1); self.assertEqual(lint_tests.main([str(d / "a.patch"), "--json", str(base)]), 0)
                self.assertEqual(lint_tests.main([str(d / "a.patch"), "--gate", str(base)]), 0)
            finally: sys.stdout.close(); sys.stdout = quiet

    def test_printed_and_compared_elsewhere(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "ask.m").write_text("int main(void) { return 0; }"); (Path(d) / "ask.macos").write_text("x"); self.assertEqual(lint_tests.collect([Path(d)])[0][0].kind, "recorded")


class Tables(unittest.TestCase):
    def test_honest(self):
        for said, want in (("SKIP: no X", "ok, but skipped"), ("12:00 a[3:4] SKIP x", "ok, but skipped"), ("PASS: documentClassNames skips undeclared types", "ok"), ("second try, screen scale 1: PASS", "ok on the other screen"), ("DONE", "ok, a word for a script")):
            self.assertEqual(findings_tests.honest("ok", said), want)

    def test_both_tables(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a", Path(d) / "b"; a.write_text("g--x-1-x86_64\tok\t0\t0.1\tPASS\ng--y-x86_64\tok\t0\t0.1\tPASS\n"); b.write_text("g--x-1\tFAIL\t2026-12-24 01:00\tf1\n")
            quiet, sys.stdout = sys.stdout, open("/dev/null", "w")
            try: found = findings_tests.compare(a, b)
            finally: sys.stdout.close(); sys.stdout = quiet
            self.assertEqual(found, {"lost": ["g--x-1"], "gone": ["g--y"], "now skipped": []})

    def test_the_tools_as_they_are(self):
        """A vanished test is reported (repaired); a test that passes only at scale 1 still reads ok. If that changes, take tests-second-screen away"""
        self.assertEqual(findings_tests.made_up(), {"fails on Retina, passes at scale 1": "ok", "only said SKIP": "ok", "differences that `compare` reports": 1})


if __name__ == "__main__": unittest.main()
