#!/usr/bin/env python3
"""unseen.py: which apps are there for making repairs, and which only for judging them. Only what is won in apps that nobody made anything for tells whether repairs reach unknown apps.

    unseen.py draw N     draws the next N sealed apps by lot (seeded by their names, so nobody picks) and writes them into unseen.json; the ones drawn before stay
    unseen.py list       the sets

  shown    apps whose failure was given to a writer, or looked at by a person: a win there proves nothing beyond itself
  known    the other apps of the development set: cases may be made from them; a win there while another app was shown is "another app"
  sealed   recorded on macOS and with tried functions, never used for cases. Their results are read as numbers only. Once somebody reads why one of them fails, it moves to known (`open`), and a new one is drawn
  out of reach   drawn as sealed, and their makers' servers can't be reached from this laboratory (26 December, before any sealed app had run): others were drawn in their place by the same lot
  blind    the recordings of farm/reference/BLIND: closed to all of this, for the final number"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; FILE = HERE / "unseen.json"; sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True


def sets(): return json.loads(FILE.read_text())


def pool():
    import evidence, functions
    pinned, s = json.loads((evidence.LAB / "farm/pinned.json").read_text()), sets(); names = set(pinned) if isinstance(pinned, dict) else {p if isinstance(p, str) else p.get("token") or p.get("app") for p in pinned}
    return sorted((a for a, r in evidence.genuine().items() if a in names and functions.functions(r) and not any(a in some for some in s.values())), key=lambda a: hashlib.sha256(("sealed " + a).encode()).hexdigest())


if __name__ == "__main__":
    a = sys.argv[1:]; s = sets()
    if a[:1] == ["draw"] and len(a) == 2: s["sealed"] += pool()[:int(a[1])]; FILE.write_text(json.dumps(s, indent=1) + "\n")
    elif a[:1] == ["open"] and len(a) == 2: s["sealed"].remove(a[1]); s["known"].append(a[1]); FILE.write_text(json.dumps(s, indent=1) + "\n")
    elif a != ["list"]: sys.exit(__doc__)
    print({k: len(v) for k, v in s.items()}, "left to draw from:", len(pool()))
