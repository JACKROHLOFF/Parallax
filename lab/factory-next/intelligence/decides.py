#!/usr/bin/env python3
"""decides.py stranger APP.app RECORDING [NAME]: what is wrong with an app that macOS never recorded: answers of nothing that decided something and that macOS seldom gives.
decides.py APP.app RECORDING [PART]: which of the system's answers decided what the app did, and what it would have done otherwise. For apps that live and do nothing.

Of the hundreds of answers that an app gets, few are ever looked at. This follows each answer from its place in the app's own code (seam's recording names it) to the branch that tests it, and lays the two ways after that branch side by side:
what lies only on the way that wasn't taken is what the app didn't do because of this answer. An answer that no branch tests decided nothing here.

Prints for the start and for each function of the app that was tried (PART: only those whose name holds it) the answers that decided, the weightiest first: the question, the answer, how much was left undone, and the first things of it.
No Mac and no recording of macOS is needed. Only the app's own code is read (owes.py refuses Apple's). Blind to: answers of C and Swift functions (the recording doesn't have them), and answers that are kept and tested later in another function."""
import collections, functools, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parent.parent; sys.path[:0] = [str(HERE), str(DEV / "seam")]; sys.dont_write_bytecode = True
import owes, seam
from capstone import x86

DULL = re.compile(r"^_?(swift_|objc_(release|retain|autorelease|alloc|storeStrong|destroyWeak|loadWeak|initWeak|opt_)|__stack_chk|_Block|swift::|type metadata|lazy protocol|outlined|memcpy|memset|bzero|free$|malloc$|os_|_os_|dispatch_once|__swift|\?|sub_|_\$s\w*(Ma|WOb|WOh|WOc|WOe|WOd|WOs|WOr)$)")


class Answer:
    """The value that a call gave back"""
    name = "answer"


class Code:
    """One function of the app: its blocks, and what can be reached from where"""

    def __init__(self, im, start, end):
        self.im, self.ins = im, im.read(start, end); self.at = {i.address: k for k, i in enumerate(self.ins)}; self.reach_ = {}

    def next(self, k):
        i = self.ins[k]; out = []
        if i.mnemonic.startswith("j") and i.operands and i.operands[0].type == x86.X86_OP_IMM and i.operands[0].imm in self.at: out.append(self.at[i.operands[0].imm])
        if i.mnemonic not in ("jmp", "ret", "ud2") and k + 1 < len(self.ins): out.append(k + 1)
        return out

    def reach(self, k):
        if k not in self.reach_:
            seen, todo = {k}, [k]
            while todo:
                for n in self.next(todo.pop()):
                    if n not in seen: seen.add(n); todo.append(n)
            self.reach_[k] = seen
        return self.reach_[k]

    def tested(self, address, most=6):
        """The first branches that test the answer that came back at this address: [(index of the branch, index if the answer is zero, index if it isn't)], and the address of the test"""
        k = self.at.get(address)
        if k is None: return []
        found, todo, seen = [], [(k, None, most, 0)], set()
        while todo:
            k, way, left, n = todo.pop()
            if way is None: way = owes.Way(self.im); way.reg["rax"] = Answer()
            while k < len(self.ins) and n < 160:
                if (k, bool(way.flags and any(isinstance(v, Answer) for v in way.flags[1]))) in seen: break
                seen.add((k, bool(way.flags and any(isinstance(v, Answer) for v in way.flags[1])))); i = self.ins[k]; n += 1
                if i.mnemonic == "call":
                    name = way.called(i)
                    if owes.KEEPS.match(name) and isinstance(way.reg.get("rdi"), Answer): way.reg["rax"] = way.reg["rdi"]; k += 1; continue
                if i.mnemonic.startswith("j") and i.mnemonic != "jmp":
                    nxt = self.next(k)
                    if way.flags and any(isinstance(v, Answer) for v in way.flags[1]) and len(nxt) == 2:
                        how, values, _ = way.flags; other = [v for v in values if not isinstance(v, Answer)]
                        if how == "test" and i.mnemonic in ("je", "jne", "js", "jns", "jg", "jle") or how == "cmp" and i.mnemonic in ("je", "jne") and other and isinstance(other[0], int):
                            found.append((k, how, other[0] if other else None, i.mnemonic, nxt[0], nxt[1]))
                        break
                    if left <= 0 or len(nxt) < 2: break
                    import copy
                    left -= 1; other = owes.Way(self.im); other.reg, other.slot, other.flags = dict(way.reg), dict(way.slot), way.flags; todo.append((nxt[0], other, left, n)); k = nxt[1]; continue
                if i.mnemonic in ("ret", "ud2"): break
                if i.mnemonic == "jmp":
                    nxt = self.next(k)
                    if not nxt: break
                    k = nxt[0]; continue
                way.step(i); k += 1
                if not any(isinstance(v, Answer) for v in list(way.reg.values()) + list(way.slot.values()) + list((way.flags or (0, []))[1])): break
        return found

    def calls(self, ks):
        """The names of what the app asks of others in these instructions"""
        out = []
        for k in sorted(ks):
            i = self.ins[k]
            if i.mnemonic != "call": continue
            w = owes.Way(self.im)
            for b in range(max(0, k - 14), k):  # the selector lies a few instructions before the message
                if self.ins[b].mnemonic != "call" and not self.ins[b].mnemonic.startswith("j"): w.step(self.ins[b])
            name = w.called(i)
            if name.startswith("_objc_msgSend"):
                sel = name.split("$", 1)[1] if "$" in name else w.reg.get("rsi"); name = str(sel).removeprefix("@selector(").rstrip(")") if sel else "a message"
            if name != "?" and not DULL.match(owes.plain(name)) : out.append(owes.plain(name))
        return out


def zero(answer):
    """Is this answer zero as the processor sees it? None: can't be told"""
    a = answer.split(" ")[0] if answer else ""
    if a in ("nil", "0", "NO", "0.0"): return 0
    if re.fullmatch(r"-?\d+", a): return int(a)
    if a in ("void", "", "?"): return None
    return 1 << 40 | 8  # an object: something, and no small number


def side(how, other, jump, value):
    """Is the jump taken for this value?"""
    if how == "test":
        v = value & other if isinstance(other, int) else value; return {"je": v == 0, "jne": v != 0, "js": v < 0, "jns": v >= 0, "jg": v > 0, "jle": v <= 0}[jump]
    return (value == other) == (jump == "je")


class App:
    def __init__(self, path):
        self.path = Path(path); self.images, self.codes = {}, {}

    def image(self, name):
        if name not in self.images:
            self.images[name] = None; main = next((p for p in (self.path / "Contents/MacOS").glob("*") if p.is_file() and not p.is_symlink()), None)
            try:
                import plistlib
                exe = plistlib.loads((self.path / "Contents/Info.plist").read_bytes())["CFBundleExecutable"]; main = self.path / "Contents/MacOS" / exe
            except Exception: pass
            f = main if name == "main" else owes.binary(self.path, name.split("/")[-1])
            try: self.images[name] = owes.Image(f) if f else None
            except (PermissionError, ValueError): pass
        return self.images[name]

    def code(self, image, address):
        im = self.image(image); f = im.function(address) if im else None
        if not f or f[1] - f[0] > 200000: return None
        if (image, f[0]) not in self.codes: self.codes[image, f[0]] = Code(im, *f)
        return self.codes[image, f[0]]

    @functools.lru_cache(100000)
    def decision(self, place):
        image, _, off = place.partition("+")
        try: off = int(off, 16)
        except ValueError: return None
        im = self.image(image)
        if not im: return None
        c = self.code(image, im.base + off)
        return (c, c.tested(im.base + off)) if c else None

    def undone(self, place, answer):
        """(how many calls were left undone because of this answer, the first of them, what was done instead) for the weightiest branch that tests it; None if it decided nothing or can't be told"""
        d = self.decision(place); v = zero(answer)
        if not d or v is None or not d[1]: return None
        c, best = d[0], None
        for k, how, other, jump, yes, no in d[1]:
            taken = side(how, other, jump, v); went, left = (yes, no) if taken else (no, yes)
            lost, instead = c.reach(left) - c.reach(went), c.reach(went) - c.reach(left); names = c.calls(lost)
            if best is None or len(names) > len(best[0]): best = (names, c.calls(instead))
        return best


def suspects(app, recording, name="", only=None):
    """For an app that macOS never recorded: answers of nothing that decided something and that genuine macOS seldom gives (norms.py), the most undone first: [(score, function of the app, question, undone, share of nothing on macOS, apps)].
    A question to a value that is itself shown (a text, a list) is left out: its answer follows from the value"""
    import norms
    usual = norms.Norms([name] if name else []); r = seam.Record(recording); app = App(app) if not isinstance(app, App) else app; found = {}
    for c in r.calls:
        if c.kind != "m" or not c.back or zero(" ".join(c.back)) != 0 or c.values and c.values[0].startswith("self ") or only and only not in c.part: continue
        who = c.who.replace("super ", ""); plus = "+" if who.startswith("+") else ""; s = usual.nothing(plus + r.public(who.lstrip("+")) + " " + c.name)
        if not s or s[1] < 2 or s[0] >= 0.3: continue
        u = app.undone(c.place, " ".join(c.back))
        if u and u[0]:
            k = (plus + r.public(who.lstrip("+")), c.name, tuple(c.values)); score = len(u[0]) * (1 - s[0])
            if k not in found or score > found[k][0]: found[k] = (score, c.part, str(c), u[0], *s)
    return sorted(found.values(), key=lambda f: -f[0])


def look(app, recording, only=None):
    app = App(app) if not isinstance(app, App) else app; r = seam.Record(recording); by = collections.OrderedDict()
    for c in r.calls:
        if c.kind == "m" and c.back: by.setdefault(c.part, []).append(c)
    out = []
    for part, calls in by.items():
        if only and only not in part: continue
        found = {}
        for n, c in enumerate(calls):
            u = app.undone(c.place, " ".join(c.back))
            if u and u[0]: found.setdefault((c.place, " ".join(c.back)[:60]), (len(u[0]), n, c, u))
        out.append((part, len(calls), sorted(found.values(), key=lambda x: (-x[0], -x[1]))))
    return out


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    if sys.argv[1] == "stranger":
        for score, part, what, undone, share, apps in suspects(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "")[:20]: print(f"{score:5.1f}  {what[:150]} -> nothing ({share:.0%} of {apps} apps on macOS)\n       in {part or 'the start'}; left undone: {', '.join(undone[:6])[:200]}")
        sys.exit()
    for part, n, found in look(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None):
        if not found: continue
        print(f"\n{part or 'the start'}: {n} answers, {len(found)} decided something")
        for weight, at, c, (lost, instead) in found[:5]: print(f"  {weight:4} left undone  {str(c)[:130]} -> {' '.join(c.back)[:50]}\n         would have: {', '.join(lost[:7])[:230]}\n         instead: {', '.join(instead[:3])[:120] or 'nothing'}")
