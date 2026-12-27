"""When fixed_answers.py calls an answer built in and wrong, and when it must keep quiet"""
import sys, unittest
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
import fixed_answers as f

CODE = "@implementation A\n- (BOOL)go { return NO; }\n- (id) find: (id (^)(int)) a in: (NSArray *) b\n{\n  // none\n  return nil;\n}\n- (int)real { return [self x]; }\n@end\n"


class Reads(unittest.TestCase):
    def test_bodies(self): self.assertEqual(f.bodies(CODE), ([("A", "-go", "NO", 2), ("A", "-find:in:", "nil", 3), ("A", "-real", None, 8)], {"A"}))
    def test_a_log_line_before(self): self.assertEqual(f.bodies('@implementation A\n- (BOOL)go\n{\n  NSLog(@"STUB: [%@ %@]", [self description], NSStringFromSelector(_cmd));\n  return NO;\n}\n- (BOOL)no { x(); return NO; }\n@end')[0], [("A", "-go", "NO", 2), ("A", "-no", None, 7)])
    def test_category_is_no_class(self): self.assertEqual(f.bodies("@implementation A (B)\n+ (id)x { return nil; }\n@end")[1], set())
    def test_after_the_end(self): self.assertEqual(f.bodies("@implementation A\n@end\n- (id)x { return nil; }")[0], [])
    def test_getter_by_macro(self): self.assertIn(("A", "-error", None, 2), f.bodies("@implementation A\nLOCKED_GETTER(NSError *, error, _error)\n@end")[0])
    def test_same(self):
        for literal, answer in (("YES", "1"), ("nil", "0"), ("1.0", "1"), ('@"a"', '"a"'), ("@[]", "array0()")): self.assertTrue(f.same(literal, answer), literal)
        for literal, answer in (("NO", "1"), ("nil", "<X>"), ('@"a"', '"b"'), ("0", "2")): self.assertFalse(f.same(literal, answer), literal)


class Judges(unittest.TestCase):
    def rows(self, files, answer="1", chain=("A",), above={}): return f.judge([(p, f.bodies(t)) for p, t in files], [("app", {("-", chain, "go"): Counter({answer: 3})})], above)
    def test_wrong(self): r, = self.rows([("src/a.m", CODE)]); self.assertEqual((r["method"], r["apps"], r["where"], r["sure"]), ("-[A go]", 1, "src/a.m:2", True))
    def test_right(self): self.assertEqual(self.rows([("src/a.m", CODE)], "0"), [])
    def test_above(self): self.assertEqual(self.rows([("src/a.m", CODE)], chain=("Private", "A"))[0]["method"], "-[A go]")
    def test_below_answers(self): self.assertFalse(self.rows([("src/a.m", CODE), ("src/b.m", "@implementation B\n- (BOOL)go { return x; }\n@end")], above={"B": "A"})[0]["sure"])
    def test_hand_written_class_wins(self): self.assertEqual(self.rows([("src/a.m", "@implementation A\n@end"), ("written/a.m", CODE)]), [])
    def test_a_class_of_stubs_does_not_win(self): self.assertEqual(self.rows([("src/a.m", "@implementation A\n- (id)methodSignatureForSelector:(SEL)s { return x; }\n- (void)forwardInvocation:(id)i { x(); }\n@end"), ("written/a.m", CODE)])[0]["where"], "written/a.m:2")
    def test_real_hand_written_method_wins(self): self.assertEqual(self.rows([("src/a.m", "@implementation A\n- (BOOL)go { return x; }\n@end"), ("written/A+K.m", CODE.replace("n A", "n A (K)"))]), [])


if __name__ == "__main__": unittest.main()
