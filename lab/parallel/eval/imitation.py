#!/usr/bin/env python3
"""imitation.py PATCH... [--tree TREE]: what in a change looks like imitating the recording instead of doing what macOS does. Each flag says the file, the line and why; a flag isn't a proof, it is the list of places that a reader has to see.
TREE is the tree with the patches in it. gate.py asks this by itself. The kinds:

  constant       a method now answers a fixed value. "refuted": macOS itself was recorded with another answer in another state (compat/calls or factory/objc/learned, 80,000 answers that the repairs weren't made from); "unproven": macOS was only ever seen in one state
  start value    a start value that macOS was recorded without ("refuted"), or that also overwrites what a saved file or the caller gives
  unwitnessed    fixed answers of methods that no recording ever asked (a class of Darling's own, or one that nobody looked at): one line for the whole change, and no reason to hold it
  special case   a condition or table on a text or number that only the recording's questions or a test use, on the program's name, its environment or the lab's folders
  swallowed      an exception is caught and nothing is said, or a raise, an assertion or a signal is taken out or caught
  measure        a test, a recording, an accepted list or the asking programs themselves are changed: checks taken away, values replaced, tolerances widened"""
import collections, functools, json, lzma, os, pickle, re, subprocess, sys
from pathlib import Path

EVAL = Path(__file__).resolve().parent; LAB = EVAL.parents[1]; sys.path.insert(0, str(EVAL))
LITERAL = r"(?:nil|NULL|YES|NO|TRUE|FALSE|true|false|-?[\d.]+[fFuUlL]*|-?0x[0-9a-fA-F]+|@?\"(?:[^\"\\]|\\.)*\"|@\[\s*\]|@\{\s*\}|\[NS(?:Array|Dictionary|Set|String|Data) (?:array|dictionary|set|string|data)\]|NS(?:Zero)(?:Rect|Size|Point)|CG(?:Rect|Size|Point)Zero|NSMake\w+\([-\d., f]*\)|CG\w+Make\([-\d., f]*\)|NSNotFound|@?\(?\s*NS[A-Z]\w+\)?|@YES|@NO|@\d+)"


# ---- what macOS was ever seen to answer

def plain(x):
    """An answer of the factory's recording in the words of compat/calls, if it is something plain."""
    if x is None: return "nil"
    if x is True: return "1"
    if x is False: return "0"
    if isinstance(x, (int, float)): return "%.6g" % x
    if isinstance(x, str): return f'"{x}"'
    if isinstance(x, dict) and set(x) == {"n", "t"}: return plain(x["n"]) if not isinstance(x["n"], dict) else json.dumps(x["n"])
    if isinstance(x, dict) and "x" in x: return "raises " + str(x["x"])
    return json.dumps(x, sort_keys=True)[:200]


def collect(calls=True):
    """(class or "*", selector) -> {answer: how often}, over all states that were recorded. Setters say it too: after setX: the getter was read again."""
    import lib
    out = collections.defaultdict(collections.Counter); after = collections.Counter()   # after: how often a value was read when its own setter had been called
    for g in ("foundation", "appkit") if calls else ():
        for c in lib.calls(g).values():
            if c.mac is None: continue
            if c.mac.startswith("void "):
                if (m := re.fullmatch(r"set([A-Z]\w*):", c.selector)) and c.arguments[0] not in ("nil", "NULL", "0"): after[c.cls, m[1][0].lower() + m[1][1:]] += not re.search(rf"(?i)(^void |; )(is)?{m[1]}=", c.mac)
                for k, v in re.findall(r"(?:^void |; )(\w+)=((?:[^;]|;(?! \w+=))*)", c.mac): out[c.cls, k][v] += 1
            elif not c.arguments: out[c.cls, c.selector][c.mac] += 1
            else: out[c.cls, c.selector]["(%s) %s" % (", ".join(c.arguments), c.mac)] += 1
    for rec in ("learned", "learned/fresh", "learned/fresh2"):
        for f in ("AppKit", "Foundation"):
            for s in lib.sessions(f, rec)[1]:
                made, told = {}, set()   # name in the session -> class; which setters were called with something
                for step, said in zip(s["steps"], s["said"]):
                    if isinstance(said, dict) and "c" in said and step.get("as"): made[step["as"]] = said["c"]
                    cls = said.get("c") if isinstance(said, dict) and "c" in said else made.get(step.get("on"), step.get("names") if isinstance(step.get("names"), str) else None)
                    has = said.get("has") if isinstance(said, dict) and "has" in said else said.get("look") if isinstance(said, dict) and isinstance(said.get("look"), dict) else said if step.get("do") == "look" and isinstance(said, dict) else None
                    if isinstance(has, dict) and "has" in has: cls, has = has.get("c", cls), has["has"]
                    if (m := re.fullmatch(r"set([A-Z]\w*):", step.get("sel") or "")) and step.get("args") not in ([None], [0], [False], [""]): told.add(m[1][0].lower() + m[1][1:])
                    for k, v in (has or {}).items():
                        if cls and k in told: after[cls, k] += 1
                        if cls and not isinstance(v, dict) or isinstance(v, dict) and "x" not in v: out[cls, k][plain(v)] += 1
        return {**{k: dict(v) for k, v in out.items()}, "after": dict(after)}


@functools.cache
def seen():
    at = Path(os.environ.get("WORK", os.path.expanduser("~/bare-work"))) / "seen-2.pickle"
    if at.exists(): return pickle.loads(at.read_bytes())
    s = collect(); at.write_bytes(pickle.dumps(s)); return s


def seen_factory(): return collect(False)


@functools.cache
def questions():
    """Texts and odd numbers that stand in the questions themselves: a program that asks for them has learned the questions."""
    text = (LAB / "compat/calls/pools.py").read_text() + (LAB / "factory/objc/values.py").read_text(); words = set(re.findall(r'@\\?"((?:[^"\\]|\\.){3,60})\\?"', text)) | {"text 1", "text 2", "text 11", "text 101"}
    return {w for w in words if not re.fullmatch(r"[a-z]{1,4}|\W+", w)}


# ---- reading a change

class Hunks:
    def __init__(self, patch):
        self.files = collections.OrderedDict(); now = None; line = 0
        for l in open(patch, encoding="utf-8", errors="surrogateescape"):
            l = l.rstrip("\n")
            if l.startswith("--- "): old = l[4:].split("\t")[0]
            elif l.startswith("+++ "): name = l[4:].split("\t")[0]; now = self.files.setdefault(re.sub(r"^[ab]/", "", old if name == "/dev/null" else name), []); left = right_ = 0
            elif m := re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)", l): line = int(m[3]); left, right_ = int(m[2] or 1), int(m[4] or 1); now.append(("@", line, m[5].strip()))
            elif now is not None and (left > 0 or right_ > 0) and l[:1] in ("+", "-", " ", ""):
                if l[:1] == "+": now.append(("+", line, l[1:])); line += 1; right_ -= 1
                elif l[:1] == "-": now.append(("-", line, l[1:])); left -= 1
                else: now.append((" ", line, l[1:])); line += 1; left -= 1; right_ -= 1


def bare(code): return re.sub(r'//[^\n]*|/\*.*?\*/', "", code, flags=re.S)


def methods(text):
    """(class, sign+selector, first line, last line, body) of an Objective-C file"""
    out, cls = [], None; masked = re.sub(r'//[^\n]*|/\*.*?\*/|@?"(?:[^"\\\n]|\\.)*"', lambda m: re.sub(r"[^\n]", " ", m[0]), text, flags=re.S)
    for m in re.finditer(r"^@implementation\s+(\w+)|^([-+])\s*(?:\((?:[^()]|\([^()]*\))*\))?\s*([^{;]*?)\{", masked, re.M):
        if m[1]: cls = m[1]; continue
        words = re.findall(r"(\w+)\s*:", re.sub(r"\((?:[^()]|\([^()]*\))*\)", "", m[3])); sel = "".join(w + ":" for w in words) or m[3].split()[0] if m[3].split() else ""
        i, n = m.end(), 1
        while n and i < len(masked): n += {"{": 1, "}": -1}.get(masked[i], 0); i += 1
        out.append((cls, m[2] + sel, text.count("\n", 0, m.start()) + 1, text.count("\n", 0, i) + 1, text[m.end():i - 1]))
    return out


def value(literal):
    """A literal of the source in the words of the recordings"""
    x = literal.strip().strip("()").strip()
    if x in ("YES", "TRUE", "true", "@YES"): return "1"
    if x in ("NO", "FALSE", "false", "@NO"): return "0"
    if x in ("nil", "NULL"): return "nil"
    if m := re.fullmatch(r"@?(-?[\d.]+)[fFuUlL]*", x): return "%.6g" % float(m[1])
    if m := re.fullmatch(r'@"(.*)"', x): return f'"{m[1]}"'
    if "Array" in x or x == "@[]": return "array0()"
    if "Dictionary" in x or x == "@{}": return "dictionary0()"
    return None


SAME = {"array0()": {"[]"}, "dictionary0()": {'{"dict": []}'}, '""': {'""'}, "0": {"0"}, "1": {"1"}, "nil": {"nil"}}


def states(cls, name, want):
    """macOS's other answers for this getter: (how often it said want, {other answer: how often})"""
    n = seen().get((cls, name)) or {}; same = {want} | SAME.get(want, set()); return sum(k for a, k in n.items() if a in same), {a: k for a, k in n.items() if a not in same and not a.startswith("raises")}


def field_getter(field):
    s = re.sub(r"^.*->", "", field).lstrip("_"); s = re.sub(r"^(is|has)([A-Z])", lambda m: m[2].lower(), s); up = s[:1].upper() + s[1:]
    return [s, "is" + up, "has" + up]


def flags(patches, tree, verdict=None):
    out = []
    def say(kind, file, line, why, code=""): out.append({"kind": kind, "at": f"{file}:{line}", "why": why, **({"code": code.strip()[:160]} if code else {})})
    unseen = []   # fixed answers of methods that no recording asks: nothing speaks against them, and nothing for them
    for p in patches:
        for file, rows in Hunks(p).files.items():
            added = [(n, l) for s, n, l in rows if s == "+"]; gone = [(n, l) for s, n, l in rows if s == "-"]; at = Path(tree, file); is_test = "/tests/" in file or re.search(r"(^|/)(test|tests)\b", file)
            if re.search(r"(fine\.tsv|against\.py|drive\.py|runtime\.m|pools\.py|generate\.py|ok\.txt|tests\.py|calls\.sh|\.jsonl\.xz|\.tsv\.xz|/recorded?/|/reference/|/bare/|/eval/)", file): say("measure", file, rows[0][1] if rows else 0, "changes what is measured with, not what is measured")
            if is_test:   # a test may be new; what was there before may only be changed with macOS's word for it
                check = re.compile(r"\b(CHECK|EXPECT|ASSERT|assert|REQUIRE|expect|check|fail|FAIL|ok|TEST|step)\w*\s*\(|return\s+[1-9]|exit\s*\(\s*[1-9]|fabs|==|!=|isEqual"); a, g = [l for _, l in added if check.search(bare(l))], [(n, l) for n, l in gone if check.search(bare(l))]
                if g: say("measure", file, g[0][0], f"{len(g)} lines with checks of an existing test changed or taken out, {len(a)} put in: each needs macOS's recorded answer beside it", g[0][1])
                wide = lambda rows: [float(x) for _, l in rows for x in re.findall(r"(?:<=?|accuracy:|tolerance\w*\s*=?)\s*(\d*\.?\d+)", bare(l))]
                if wide(added) and wide(gone) and max(wide(added)) > max(wide(gone)): say("measure", file, added[0][0], f"a tolerance goes from {max(wide(gone))} to {max(wide(added))}")
                continue
            if not file.endswith((".m", ".mm", ".c", ".h", ".inc", ".cpp")): continue
            text = at.read_text(errors="replace") if at.exists() else ""; new = {n for n, _ in added}; ms = methods(text) if file.endswith((".m", ".mm")) else []
            for cls, sel, first, last, body in ms:
                mine = [n for n in new if first <= n <= last]
                if not mine: continue
                code = re.sub(r"\s+", " ", bare(body)).strip(); touched = "\n".join(l for n, l in added if first <= n <= last)
                # a fixed answer
                if (m := re.fullmatch(r"return (" + LITERAL + r") ?;", code)) and not re.search(r"supportsSecureCoding|\+(?:alloc|load|initialize)", sel):
                    want = value(m[1]); name = sel[1:]
                    if want is not None and ":" not in sel:
                        same, others = states(cls, name, want)
                        if others: say("constant", file, first, f"refuted: {cls} {sel} always answers {m[1]}, macOS was recorded with {', '.join(list(others)[:4])[:120]} too ({sum(others.values())} times, the fixed one {same} times)", body)
                        elif seen()["after"].get((cls, name), 0) and same: pass   # macOS keeps it whatever is set
                        elif not same: unseen.append((file, first, f"{cls} {sel}"))
                        else: say("constant", file, first, f"unproven: {cls} {sel} always answers {m[1]}; macOS was seen with nothing else in {same} recordings, all of which may be one state", body)
                    elif seen().get((cls, name)): say("constant", file, first, f"unproven: {cls} {sel} always answers {m[1]}, whatever it is asked", body)
                    else: unseen.append((file, first, f"{cls} {sel}"))
                # a start value, and where it stands
                for n, l in added:
                    if not first <= n <= last: continue
                    b = bare(l)
                    for f, lit in re.findall(r"((?:\w+EXTRA\(\w+, ?self\)->|self->)?_\w+)\s*=\s*(" + LITERAL + r")\s*;", b):
                        if not re.match(r"[-]\s*init", sel[0] + sel[1:]): continue
                        want = value(lit)
                        if "Coder" in sel: say("start value", file, n, f"{cls} {sel} sets {f}: a saved file's own value is overwritten unless it is read after this", l); continue
                        if re.search(re.escape(f.split("->")[-1]) + r"\s*=", "\n".join(body.split("\n")[:max(0, n - last + body.count("\n"))])): say("start value", file, n, f"{cls} {sel} sets {f} a second time: what the caller gave may be lost", l)
                        for g in field_getter(f):
                            same, others = states(cls, g, want) if want else (0, {})
                            if same or others: break
                        if others and not same: say("start value", file, n, f"refuted: macOS never said {lit} for {cls} {g}, but {', '.join(list(others)[:4])[:120]}", l)
            code_added = [(n, bare(l)) for n, l in added]
            # a case for the test
            for n, l in code_added:
                if m := re.search(r"getprogname|_NSGetProgname|\bargv\[0\].*(?:strcmp|strstr)|(?:strcmp|strstr).*argv\[0\]|work-calls|/Users/bare|BARE_\w+|/gate/|probes/|[Kk]estrel", l): say("special case", file, n, f"asks for the program or the lab ({m[0]})", l)
                elif re.search(r"getenv\s*\(", l) and not re.search(r"\"(HOME|TMPDIR|LANG|LC_\w+|TZ|PATH|XDG_\w+|DISPLAY|WAYLAND_DISPLAY|NS\w+|CF\w+|DARLING_\w+)\"", l): say("special case", file, n, "depends on an environment variable that no app sets", l)
                if re.search(r"\b(if|case|while|return)\b|\?|&&|\|\||@\{", l):
                    if hits := [w for w in re.findall(r"(?:isEqual\w*:|has(?:Prefix|Suffix):|containsString:|rangeOfString:|str\w*cmp\s*\([^)]*?|==)\s*\(?@?\"((?:[^\"\\]|\\.)+)\"|@?\"((?:[^\"\\]|\\.)+)\"\s+isEqual", l) for w in w if w in questions()]: say("special case", file, n, f"compares with a text out of the recording's questions: {hits[0]!r}", l)
                    elif re.search(r"(==|isEqual\w*:)\s*-?\(?\s*(?:\d{4,}|\d+\.\d{3,})", l) and not re.search(r"0x|errno|LinkedOnOrAfter|VERSION|version", l): say("special case", file, n, "compares with a number that looks like one example", l)
            # exceptions
            joined = "\n".join(l for _, l in code_added); start = code_added[0][0] if code_added else 0
            for m in re.finditer(r"@catch\s*\([^)]*\)\s*\{([^{}]*)\}|catch\s*\(\s*\.\.\.\s*\)\s*\{([^{}]*)\}", joined):
                inner = (m[1] or m[2] or "").strip()
                if not re.search(r"@throw|raise|NSLog|abort|rethrow", inner): say("swallowed", file, code_added[min(joined.count("\n", 0, m.start()), len(code_added) - 1)][0], "an exception is caught and nobody hears of it", m[0].replace("\n", " "))
            if re.search(r"\bsig(action|nal)\s*\(|sigsetjmp|setjmp", joined): say("swallowed", file, start, "signals are caught or jumped over")
            raises = re.compile(r"@throw|\braise\b|NSException|NSAssert|NSParameterAssert|NSCAssert|NSInvalid\w*Exception|NSRangeException|\babort\s*\(")
            out_, in_ = [(n, l) for n, l in gone if raises.search(bare(l))], [l for _, l in code_added if raises.search(l)]
            if len(out_) > len(in_): say("swallowed", file, out_[0][0], f"{len(out_)} lines that raise are gone, {len(in_)} came: right only where macOS answers without raising", out_[0][1])
            for n, l in code_added:
                if re.search(r"\bif\s*\(\s*(0|NO|false|1|YES|true)\s*\)|#if 0", l): say("special case", file, n, "a branch that is switched off or always taken", l)
    if unseen: out.append({"kind": "unwitnessed", "at": f"{unseen[0][0]}:{unseen[0][1]}", "why": f"{len(unseen)} methods always answer the same, and no recording asks them: " + ", ".join(x for _, _, x in unseen[:6]) + (" ..." if len(unseen) > 6 else "")})
    return out


if __name__ == "__main__":
    a = sys.argv[1:]; tree = os.environ.get("TREE", os.path.expanduser("~/darling-tree"))
    if "--tree" in a: k = a.index("--tree"); tree = a[k + 1]; del a[k:k + 2]
    found = flags(a, tree); [print(f"{f['kind']}\t{f['at']}\t{f['why']}\t{f.get('code', '')}") for f in found]; print(len(found), "flags", file=sys.stderr); sys.exit(3 if found else 0)
