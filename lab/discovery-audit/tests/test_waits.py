"""What counts as sending, posting and telling in source code: waits.py says "nobody ever does", so each way of doing it has to be known"""
import sys, tempfile, unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
import waits


def read(code, names=()):
    waits.carry(set(names))
    with tempfile.NamedTemporaryFile("w", suffix=".m") as f: f.write(code); f.flush(); return waits.source(f.name)


class Sent(unittest.TestCase):
    def test_ways(self):
        got = waits.sent("[a one]; [b two: x three: [c four: ^{ [d five]; }]]; e.six = 7; p(@selector(seven:eight:)); s = \"nine:\"; [f ten: x ? y : z];")
        self.assertLessEqual({"one", "two:three:", "four:", "five", "six", "setSix:", "seven:eight:", "nine:", "ten:"}, got); self.assertNotIn("y:", got)
    def test_a_head_is_no_sending(self): self.assertNotIn("told:by:", read("- (void) told: (id) a by: (id) b {\n  [a other];\n}")[0])
    def test_a_comment_is_no_sending(self): self.assertNotIn("told:", read("// [x told: y]\n/* [x told: y] */")[0])
    def test_a_protocol_is_no_sending(self): self.assertNotIn("told", read("@protocol P\n- (void)told;\n@end")[0])


class Posted(unittest.TestCase):
    N = "NSThingNotification"
    def state(self, code): return read(code, {self.N})[1].get(self.N)
    def test_posted(self): self.assertEqual(self.state("[c postNotificationName: NSThingNotification object: self];"), "posted")
    def test_handed_on(self): self.assertIn(self.state("name = NSThingNotification;"), ("named", "posted"))
    def test_only_defined(self): self.assertEqual(self.state('NSString *const NSThingNotification =\n    @"NSThingNotification";'), "defined")
    def test_only_watched(self): self.assertEqual(self.state("[c addObserver: self selector: @selector(x:) name: NSThingNotification object: nil];"), "watched")
    def test_keys(self): self.assertEqual(read('[self willChangeValueForKey:@"visible"];')[2], {"visible"})


if __name__ == "__main__": unittest.main()
