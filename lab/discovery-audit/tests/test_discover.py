import sys, unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
import discover


def finding(id, misleads="blind to", status="measured"): return {"id": id, "status": status, "title": "t", "misleads": misleads, "reproduce": "r", "repair": "do", **({"settle": "s"} if status != "measured" else {})}


class Queue(unittest.TestCase):
    gates = [{"gate": "A b", "kind": "k", "from": "f", "state": "open", "apps": ["x"]}, {"gate": "C d", "kind": "k", "from": "f", "state": "maybe repaired", "apps": ["x"]}]
    def test_order(self):
        got = discover.queue([finding("h", status="hypothesis"), finding("b"), finding("a", "too good")], self.gates, {})
        self.assertEqual([i["id"] for i in got["items"]], ["a", "b", "h", "gate A b"]); self.assertEqual({i["state"] for i in got["items"]}, {"new"})
    def test_repaired(self):
        a, b = finding("a") | {"repaired": {"state": "done", "where": "x"}}, finding("b") | {"repaired": {"state": "needs a run in Darling", "where": "y", "left": "run it"}}
        got = discover.queue([a, b], [], {})["items"]; self.assertEqual([i["id"] for i in got], ["b"]); self.assertIn("run it", got[0]["do"])
    def test_new_known_gone(self):
        first = discover.queue([finding("a"), finding("b")], [], {}); second = discover.queue([finding("a"), finding("c")], [], first)
        self.assertEqual({i["id"]: i["state"] for i in second["items"]}, {"a": "known", "c": "new"}); self.assertEqual(second["gone"], ["b"])
        third = discover.queue([finding("a"), finding("b")], [], second); self.assertEqual(third["gone"], ["c"])


if __name__ == "__main__": unittest.main()
