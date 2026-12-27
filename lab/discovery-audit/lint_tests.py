#!/usr/bin/env python3
"""Does a green guest test prove what its name says? Reads the test's source and says how much its checks can notice.

  lint_tests.py [PATH...]              files, folders, patches (new test files in them). Without PATH: every test source in this repository's patches
  lint_tests.py --json OUT             the same as a list; --list CLASS names the tests of one class; --show NAME says how each check of a test was read
  lint_tests.py --gate BASELINE.json   ends with 1 if a test is `vacuous` that BASELINE (an earlier --json) didn't have as such. In a lab: lint_tests.py $LAB/src/darling-work/tests/src ...

Classes, by the strongest check a test makes (a test that has one real comparison counts as `value`, however many weak ones it has; see `checks` for the counts):
  vacuous    nothing in it can make it end with an error; only a crash or a hang fails it
  presence   only asks if something is there: not nil, a class, a selector, a symbol, more than none, a call that answered "success"
  roundtrip  beside presence only reads back, from the same object, the very value it has just set
  value      compares an answer with a value of its own, with a model, or with what else has to be the same
  recorded   can't fail, but what it prints is compared elsewhere (NAME.macos beside it, or tests/run.py)
  companion  has no main: a part of another test. Counted apart
Flags: skip-is-ok (says SKIP and then ends with 0, which alltests.py counts as a pass), skip-is-fail (ends with 77, which it counts as a failure),
  early-ok (a condition in main ends it with 0 before checks that are still to come, whatever it says),
  raw-count (returns its number of failures: 256 of them would be a pass).
`says`: where the test says its expectations come from (macos, documentation, source, model, nothing): what its comment claims, not proof.

What it can't see: a comparison with a wrong expectation, checks in a loop over an empty list, code that is never reached, a check whose condition is always true
for a reason outside its own words. So `value` means "can notice a wrong answer", not "is a good test". It reads words, it doesn't compile.
How right it is: HAND_CHECKED in findings_tests.py has what a reader made of 72 single checks and 26 whole tests; "findings_tests.py precision" counts again how many agree."""
import argparse, collections, json, re, sys
from pathlib import Path
import common

PAIR, BRACKET = {"(": ")", "[": "]", "{": "}"}, re.compile(r"[][(){}]")
ORDER = ["vacuous", "presence", "roundtrip", "value"]
SOURCE = (".c", ".m", ".mm", ".swift")


def mask(text):
    """Comments gone, texts empty (their length stays, so that places agree with the source), #if 0 left out"""
    def one(m):
        s = m[0]
        if s[0] == "/": return re.sub(r"[^\n]", " ", s)
        return s[0] + re.sub(r"[^\n]", "~", s[1:-1]) + s[-1]
    text = re.sub(r'"""[\s\S]*?"""|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])+\'|//[^\n]*|/\*[\s\S]*?\*/', one, text)
    return re.sub(r"^[ \t]*#[ \t]*if 0\b[\s\S]*?^[ \t]*#[ \t]*(?:endif|else)\b", lambda m: re.sub(r"[^\n]", " ", m[0]), text, flags=re.M)


def closing(s, i):
    """Where the bracket at i closes"""
    want = []
    for m in BRACKET.finditer(s, i):
        c = m[0]
        if c in PAIR: want.append(PAIR[c])
        else:
            if want and want[-1] == c: want.pop()
            if not want: return m.start()
    return len(s) - 1


def split(s, separators=(",",)):
    """The parts of s between separators that stand outside brackets"""
    out, depth, start, i = [], 0, 0, 0
    while i < len(s):
        depth += (s[i] in "([{") - (s[i] in ")]}")
        for sep in separators if depth == 0 else ():
            if s.startswith(sep, i): out.append(s[start:i]); i += len(sep) - 1; start = i + 1; break
        i += 1
    return [p.strip() for p in out + [s[start:]]]


def bare(q):
    """Without brackets round the whole"""
    q = q.strip()
    while q[:1] == "(" and closing(q, 0) == len(q) - 1: q = q[1:-1].strip()
    return q


def blocks(s):
    """Every function, method and macro: (name, its parameters, begin, end, macro?)"""
    out = [(m[1], [p.strip() for p in (m[2] or "").split(",")], m.start(), m.end(), True) for m in re.finditer(r"^[ \t]*#[ \t]*define[ \t]+(\w+)\(([^)]*)\)(?:\\\n|[^\n])*", s, re.M)]
    clean = re.sub(r"^[ \t]*#(?:\\\n|[^\n])*", lambda m: re.sub(r"[^\n]", " ", m[0]), s, flags=re.M)  # same length, without directives
    i = start = 0
    while i < len(clean):
        c = clean[i]
        if c in ";}": start = i + 1
        elif c in "([": i = closing(clean, i)
        elif c == "{":
            end = closing(clean, i); start += len(clean[start:i]) - len(clean[start:i].lstrip()); head = clean[start:i]
            plain = re.sub(r"__attribute__\s*\(\(.*?\)\)", lambda m: " " * len(m[0]), head); m, k = None, 0
            while n := re.compile(r"([A-Za-z_]\w*)\s*(?:<[^>]*>)?\s*\(").search(plain, k): m, k = n, closing(plain, n.end() - 1) + 1  # the last name with brackets: macros may stand before
            if swift := list(re.finditer(r"\bfunc\s+(\w+)[^(\n]*\(", head)):
                f = swift[-1]; inside = head[f.end() - 1:]; out.append((f[1], [(re.findall(r"\w+", x.split(":")[0]) or [""])[-1] for x in split(inside[1:closing(inside, 0)])], start + f.start(), end, False))
            elif re.search(r"@(?:implementation|interface|protocol)(?:(?!@end)[^{;])*$", head) or re.search(r"\bextern\s+\"", head) or re.search(r"\b(?:class|extension|enum|struct)\b[^()=]*$", head):
                if "extern" in head or re.search(r"\b(?:class|extension|struct)\b", head): i += 1; start = i; continue  # look inside
            elif method := re.search(r"(?:^|\n|@end|@implementation[^\n]*\n)\s*[-+]\s*\([^)]*\)\s*(\w+)", head): out.append((method[1], re.findall(r"\)\s*(\w+)", head[method.end():]), start, end, False))
            elif m and "=" not in head[:m.start()]:
                inside = head[m.end() - 1:]; out.append((m[1], [(re.findall(r"\w+", p.split(":")[0]) or [""])[-1] for p in split(inside[1:closing(inside, 0)])], start, end, False))
            i = end; start = end + 1
        i += 1
    return out


def counts(v):
    """v++, ++v, v += ..., atomic_fetch_add(&v, ...)"""
    v = re.escape(v)
    return rf"\b{v}(?:\s*\[[^]]*\])?\s*(?:\+\+|\+=|\|=|&=|-=)|\+\+\s*{v}\b|(?:fetch_add|_add_and_fetch|Increment\w*|Add\w*|fetch_or)\s*\([^;()]*&\s*{v}\b"


FAILVAR = r"\b\w*(?:fail|bad|wrong|error|mistake|broken|lost|missed)\w*\b"
ABORT = r"\b(?:abort|__builtin_trap|fatalError|preconditionFailure)\s*\(|@throw\b|\braise\s*\(\s*SIG"
ASSERT = r"\b(?:assert|precondition|NS(?:C?)Assert\d?|NSC?ParameterAssert|XCTAssert\w*|__Require\w*)\b"
EXITS = r"\b(?:_?exit|_Exit|quick_exit)\s*\("
SKIP = re.compile(r"\bskip", re.I)
ZERO = r"(?:0|EXIT_SUCCESS|NO|false|nil|NULL)"


class Test:
    def __init__(self, name, text, path=""):
        self.name, self.path, self.text, self.swift = name, path, text, path.endswith(".swift")
        s = self.s = mask(text); self.parts = blocks(s); self.checks = []
        mains = [b for b in self.parts if b[0] == "main"]
        self.main = mains[-1] if mains else ("", [], 0, len(s), False) if self.swift else None
        self.flags = set(); self.leaves(); self.find_checks(); self.kind = self.judge()

    # --- how it can end
    def leaves(self):
        """Every place where the program ends: (place, what it ends with)"""
        s = self.s; self.ends = []
        for m in re.finditer(EXITS, s): self.ends.append((m.start(), s[m.end():closing(s, m.end() - 1)].strip()))
        if self.main and not self.swift:
            a, b = self.main[2:4]
            for m in re.finditer(r"\breturn\b([^;]*);", s[a:b]):
                if not self.in_block_literal(a, a + m.start()): self.ends.append((a + m.start(), m[1].strip()))
        self.fails = set()  # variables that the end depends on
        for _, e in self.ends: self.fails |= set(re.findall(r"\b[A-Za-z_]\w*\b(?!\s*\()", e)) - {"EXIT_FAILURE", "EXIT_SUCCESS", "YES", "NO", "self", "true", "false"}
        for m in re.finditer(r"\breturn\s+([^;]*);", s):  # a function that ends' answer comes from: exit(report())
            if any(re.search(rf"\b{re.escape(f)}\s*\(", e) for _, e in self.ends for f in [self.inside(m.start())] if f and f != "main"): self.fails |= set(re.findall(r"\b[A-Za-z_]\w*\b(?!\s*\()", m[1]))
        if self.main:  # if (failures == 0) return 0; ... return 1;
            for m in re.finditer(r"\bif\s*\(", s[self.main[2]:self.main[3]]):
                i = self.main[2] + m.end() - 1; k = closing(s, i); then, _ = self.statement(k + 1)
                if re.search(r"\breturn\s+\w+\s*;|" + EXITS, then): self.fails |= {v for v in re.findall(r"\b[A-Za-z_]\w*\b(?!\s*\()", s[i:k]) if re.search(counts(v), s) and not re.search(rf"\bfor\s*\([^)]*\b{v}\b", s)}
        self.fails |= {v for v in re.findall(FAILVAR, s) if self.fails and re.search(counts(v), s) and self.reaches_end(v)}

    def reaches_end(self, v):
        """bad++ counts only if `bad` goes on into something that the end depends on"""
        return any(re.search(rf"\b{re.escape(f)}\s*(?:\+=|\|=|=)[^;=]*\b{re.escape(v)}\b", self.s) for f in self.fails)

    def inside(self, at):
        return next((n for n, _, a, b, _ in self.parts if a <= at <= b), "")

    def in_block_literal(self, a, at):
        """Does the return at `at` belong to a ^{ } in main?"""
        for m in re.finditer(r"\^[^;{}]*\{", self.s[a:at]):
            if closing(self.s, a + m.end() - 1) > at: return True
        return False

    def failing(self, code, macro=False):
        """Is there a step in this code that makes the test fail?"""
        if re.search(ABORT, code) or re.search(ASSERT, code): return True
        for m in re.finditer(EXITS, code):
            if not re.fullmatch(ZERO, code[m.end():closing(code, m.end() - 1)].strip()): return True
        for v in self.fails:
            if re.search(rf"{counts(v)}|\b{re.escape(v)}\s*=(?!=)\s*(?!0\s*[;,])", code): return True
        return bool(any(re.search(rf"\b{re.escape(c)}\s*\(", code) for c in self.checkers)) or macro and bool(re.search(r"\breturn\b(?!\s*0?\s*;)", code))

    # --- its checks
    def find_checks(self):
        s = self.s; self.checkers = {}; before = None
        while before != len(self.checkers):  # a checker may call another
            before = len(self.checkers)
            for name, params, a, b, macro in self.parts:
                if name == "main" or name in self.checkers: continue
                code = s[a:b]
                if macro and self.failing(code[code.index(")"):], True): self.checkers[name] = (params, a, b, macro)
                elif not macro and [p for p in params if p and p != "void"] and self.failing(code) and self.about(params, a, b): self.checkers[name] = (params, a, b, macro)
        spans = [(a, b) for _, a, b, _ in self.checkers.values()]
        outside = lambda at: not any(a <= at <= b for a, b in spans)
        for name, (params, a, b, _) in self.checkers.items():
            own = self.asks(name)
            for m in re.finditer(rf"\b{re.escape(name)}\s*\(", s):
                if not outside(m.start()) or re.search(r"\b(?:void|BOOL|bool|int|func)\s+$", s[max(0, m.start() - 12):m.start()]): continue
                args = [re.sub(r"^\w+:\s*(?!:)", "", x) if self.swift else x for x in split(s[m.end():closing(s, m.end() - 1)])]
                self.checks.append((m.start(), self.through(own, params, args, m.start())))
        for a, b in self.free(spans):
            for at, c in self.conditions(a, b):
                if outside(at): self.checks.append((at, self.judge_condition(c, at)))
        for m in re.finditer(ASSERT + r"\s*\(", s):
            if outside(m.start()): self.checks.append((m.start(), self.judge_condition(s[m.end():closing(s, m.end() - 1)], m.start())))
        rest = "".join(s[a:b] for a, b in self.free(spans))
        if not self.checks:  # return calls != 0; where calls++ stands in what must not be called
            self.checks = [(at, "value") for at, e in self.ends for v in self.fails if re.search(rf"\b{re.escape(v)}\b", e) and re.search(rf"{counts(v)}|\b{re.escape(v)}\s*=(?!=)\s*(?!0\s*[;,])", rest)]
        self.checks = sorted(dict(self.checks).items())

    def about(self, params, a, b):
        """Does what this function checks depend on what it is given? (Else its checks are counted where they stand.)"""
        asked = [self.fill(c, *self.locals(a, b)) for _, c in self.conditions(a, b)] + [self.s[a + m.end():closing(self.s, a + m.end() - 1)] for c in self.checkers for m in re.finditer(rf"\b{re.escape(c)}\s*\(", self.s[a:b])]
        return len(asked) < 4 and any(re.search(rf"\b{re.escape(p)}\b", c) for c in asked for p in params if p)

    def asks(self, name, depth=0):
        """The questions of a checker, with those of the checkers that it calls"""
        params, a, b, _ = self.checkers[name]; out = [c for _, c in self.conditions(a, b)]
        for other in self.checkers.keys() - {name} if depth < 4 else ():
            for m in re.finditer(rf"\b{re.escape(other)}\s*\(", self.s[a:b]):
                args = split(self.s[a + m.end():closing(self.s, a + m.end() - 1)]); out += [self.fill(q, self.checkers[other][0], args) for q in self.asks(other, depth + 1)]
        return [self.fill(q, *self.locals(a, b)) for q in out]

    def locals(self, a, b):
        """What a checker worked out before it asked: BOOL good = near(x, wanted); if (!good) failures++;"""
        own = {m[1]: m[2] for m in re.finditer(r"\b(?:BOOL|bool|int|long|double|float|CGFloat|id|let)\s+(\w+)\s*=(?!=)\s*([^;\n]*)[;\n]", self.s[a:b]) if not re.fullmatch(r"-?[\d.]+|YES|NO|true|false|nil|\"~*\"", m[2].strip())}
        return list(own), list(own.values())

    @staticmethod
    def fill(q, params, args):
        given = {p: x for p, x in zip(params, args) if p}
        return re.sub(r"\b[A-Za-z_]\w*\b", lambda m: f"({given[m[0]]})" if m[0] in given else m[0], q)

    def free(self, spans):
        """The code outside checkers"""
        at = 0
        for a, b in sorted(spans):
            if a > at: yield at, a
            at = max(at, b)
        yield at, len(self.s)

    def conditions(self, a, b):
        """The questions in s[a:b] whose answer makes the test fail: if (Q) failures++;  failures += Q;  ok = ok && Q;  return Q in main"""
        s = self.s; out = []
        for m in re.finditer(r"\bif\s*\(" if not self.swift else r"\b(?:if|guard)\s+(?=\S)", s[a:b]):
            if self.swift:
                begin = a + m.end(); k = begin
                while k < b and s[k] not in "{\n": k = closing(s, k) + 1 if s[k] in "([" else k + 1
                question, k = re.sub(r"\s*\belse\s*$", "", s[begin:k]), k
            else: end = closing(s, a + m.end() - 1); question, k = s[a + m.end():end], end + 1
            if counted := [x for x in split(question, ("&&",)) if any(re.search(rf"\b{re.escape(v)}\s*\+\+|\+\+\s*{re.escape(v)}\b", x) for v in self.fails)]:  # if (wrong && failures++ < 20) printf(...)
                out.append((a + m.start(), "!(" + (" && ".join(x for x in split(question, ("&&",)) if x not in counted) or question) + ")")); continue
            then, k = self.statement(k)
            other = ""
            if e := re.match(r"\s*else\b(?!\s*if\b)", s[k:]): other, _ = self.statement(k + e.end())
            wrong = self.direct(then) != (self.swift and s[a + m.start():].startswith("guard"))
            if any(macro and at == a for _, _, at, _, macro in self.parts) and re.search(r"\breturn\b\s*(?!0?\s*;)", then): wrong = True  # #define CHECK(n, c) if (!(c)) return n
            elif not self.direct(then) and not self.direct(other): continue
            out.append((a + m.start(), f"!({question})" if wrong else question))
        for v in self.fails:
            for m in re.finditer(rf"\b{re.escape(v)}\s*(\+=|\|=|&=|=(?!=))\s*([^;]*);", s[a:b]):
                if not re.fullmatch(r"-?\d+|YES|NO|true|false|\w+\s*\+\s*1", m[2].strip()): out.append((a + m.start(), m[2] if m[1] == "&=" or re.search(r"ok|right|good|pass|same", v, re.I) else f"!({m[2]})"))
        if self.main:
            for at, e in self.ends:
                if a <= at < b and (re.search(r"==|!=|[<>]|\bisEqual|\bstrcmp|\bmemcmp", re.sub(rf"\b(?:{'|'.join(map(re.escape, self.fails)) or '-'})\s*[!=>]=?\s*0|{ZERO}\s*[!=]=\s*\w+", "", e))): out.append((at, f"!({e})"))
        return [(at, q) for at, q in out if q.strip()]

    def statement(self, k):
        """The statement or block that begins at k, and where it ends"""
        s = self.s
        while k < len(s) and (s[k].isspace() or s[k] == "\\"): k += 1
        if s[k:k + 1] == "{": end = closing(s, k); return s[k:end + 1], end + 1
        if m := re.match(r"(?:if|for|while)\s*\(", s[k:]):
            inner, end = self.statement(closing(s, k + m.end() - 1) + 1); return s[k:end], end
        begin = k
        while k < len(s) and s[k] not in ";}": k = closing(s, k) + 1 if s[k] in "([{" else k + 1
        return s[begin:k + 1], k + 1

    def direct(self, code):
        """Fails here itself, not in an `if` further inside (which is a check of its own), nor in a list of ordinary checks"""
        flat = re.sub(r"\bif\s*\(", "\0", code)
        while "\0" in flat:
            i = flat.index("\0"); end = closing("(" + flat[i + 1:], 0) + i; rest = flat[end + 1:]
            j = len(rest) - len(rest.lstrip())
            stop = closing(rest, j) + 1 if rest[j:j + 1] == "{" else rest.find(";", j) + 1 or len(rest)
            flat = flat[:i] + rest[stop:]
        kept, self.checkers = self.checkers, {}
        try: hit = self.failing(re.sub(ASSERT, "", flat))
        finally: self.checkers = kept
        for name, (params, *_ ) in self.checkers.items():
            for m in re.finditer(rf"\b{re.escape(name)}\s*\(", flat):
                args = split(flat[m.end():closing(flat, m.end() - 1)]); hit |= bool(args and re.fullmatch(rf"!\s*\"~*\"|{ZERO}", args[0]))
        if self.main and not hit:  # a plain way out of main with an error
            hit = any(not re.fullmatch(ZERO, m[1].strip()) and any(e == m[1].strip() and self.main[2] <= at <= self.main[3] for at, e in self.ends) for m in re.finditer(r"\breturn\s+([^;]*);", flat) if not re.search(r"\bfork\b", code))
        return hit

    # --- how strong one question is
    def through(self, own, params, args, at):
        """A call of a checker: what the checker asks, with what it was given"""
        found = []
        for q in own or [args[0] if args else ""]:
            found.append(self.judge_condition(self.fill(q, params, args), at))
        if not own: found = [self.judge_condition(x, at) for x in args[:1]]
        return max(found, key=ORDER.index)

    def judge_condition(self, q, at, depth=0, no=False):
        """How much is known when q has to be true (no: false)"""
        q = bare(re.sub(r"\s+", " ", q.replace("\\\n", " ")))
        parts = split(q, ("&&", "||"))
        if len(parts) > 1: return max((self.judge_condition(x, at, depth, no) for x in parts), key=ORDER.index)
        parts = split(q, ("?",))
        if len(parts) == 2 and parts[0] and ":" in parts[1]:
            return max((self.judge_condition(x, at, depth, no) for x in [parts[0]] + [x for x in split(parts[1], (":",)) if re.search(r"[=<>]=|[<>]|isEqual", x)]), key=ORDER.index)
        if q[:1] == "!" and q[:2] != "!=": return self.judge_condition(q[1:], at, depth, not no)
        if re.fullmatch(r"\d+|YES|NO|true|false|TRUE|FALSE|@?\"~*\"", q): return "value" if (q in ("0", "NO", "false", "FALSE")) != no else "vacuous"  # CHECK(NO), CHECK(!"text"): must not get here
        sides = split(q, ("===", "!==", "==", "!=", "<=", ">=", "<", ">"))
        if len(sides) == 2 and all(sides) and "->" not in q:
            left, right = (bare(re.sub(r"^\((?:const )?[A-Za-z][\w ]*\*?\)\s*(?=[\w(\[@&-])", "", bare(x))) for x in sides); op = re.match(r"\s*([=!<>]+)", q[len(split(q, ("==", "!=", "<", ">"))[0]):])[1][:2]
            if no: op = {"==": "!=", "!=": "==", "<": ">=", ">=": "<", ">": "<=", "<=": ">"}[op]
            if re.fullmatch(ZERO, left): left, right = right, left; op = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}.get(op, op)
            if re.search(r"\w*(?:cmp|compare|Compare|wait)\w*\b", left): return "value"
            if re.match(r"CFGetTypeID\s*\(", left): return "presence"
            nothing = re.fullmatch(r"nil|NULL|Nil|nullptr|0|MAP_FAILED|-1|INVALID_\w+", right)
            if op in ("!=", ">") and nothing or op == ">=" and right in ("0", "1"): return "presence"
            if re.search(r"(?:Success|\bnoErr|_SUCCESS|\bS_OK|_OK)$", right): return "presence" if op == "==" else "value"
            if re.sub(r"\s", "", left) == re.sub(r"\s", "", right) and not re.search(r"[(\[]", left): return "value" if op == "!=" else "vacuous"
            return "roundtrip" if op == "==" and self.just_set(left, right, at) else "value"
        if re.search(r"\b(?:respondsToSelector|instancesRespondToSelector|conformsToProtocol|NSClassFromString|objc_getClass|objc_lookUpClass|class_getInstanceMethod|class_getClassMethod|dlsym|dlopen|isKindOfClass|isMemberOfClass|isSubclassOfClass|class_respondsToSelector)\b", q): return "presence"
        if m := re.fullmatch(r"\[(.+?)\s+isEqual(?:ToString|ToArray|ToDictionary|ToNumber|ToData)?\s*:\s*(.+)\]", q): return "value" if no or not self.just_set(m[1], m[2], at) else "roundtrip"
        if re.fullmatch(r"[A-Za-z_]\w*", q):
            if depth < 3:  # what was put into it last
                if re.search(rf"(?:\*\s*|\bid\s+|Ref\s+|\bClass\s+|\bSEL\s+){q}\b", self.s[:at]): return "value" if no else "presence"
                was = [m for m in re.finditer(rf"\b{q}\s*(?:=(?!=)|\+=|&=|\|=)\s*([^;]*)", self.s[:at])]
                if was and not re.fullmatch(r"NO|YES|false|true|0|1|\"~*\"", split(was[-1][1])[0]): return self.judge_condition(split(was[-1][1])[0], was[-1].start(), depth + 1, no)
            return "value"
        if re.fullmatch(r"\[+\w+\s+(?:new|alloc)\s*\](?:\s*(?:init|autorelease)[^]]*\])*", q) or re.fullmatch(r"\w*(?:Create|Copy)\w*\s*\(.*\)", q): return "value" if no else "presence"
        return "value"  # the answer to a question of yes and no

    def just_set(self, left, right, at):
        """left is OBJECT.name or [OBJECT name], right the value that the last setter of that name gave to the same object, and nothing was asked of the object between"""
        def same(x):
            return bare(re.sub(r"\s", "", x))
        m = re.fullmatch(r"\(*([\w>.-]+?)\.(\w+)\)*", left.strip()) or re.fullmatch(r"\(*\[\s*(\w+)\s+(\w+)\s*\]\)*", left.strip())
        if not m: return False
        who, name = re.escape(m[1]), re.sub(r"^is(?=[A-Z])", "", m[2]); name = name[:1].lower() + name[1:]; up = name[:1].upper() + name[1:]
        sets = [x for x in re.finditer(rf"\b{who}\s*\.\s*{name}\s*=(?!=)\s*([^;]*);|\[\s*{who}\s+set{up}\s*:\s*((?:[^][;]|\[[^;]*\])*)\]\s*;", self.s[:at])]
        if not sets or same(sets[-1][1] or sets[-1][2]) != same(right) or self.inside(sets[-1].start()) != self.inside(at): return False
        # text literals were emptied, so look at the source itself
        a, b = sets[-1].span(1) if sets[-1][1] else sets[-1].span(2)
        if "~" in right and self.text[a:b].strip() not in self.text[at:at + 2000]: return False
        between = self.s[sets[-1].end():at]
        return not re.search(rf"\[\s*{who}\s+(?!set)\w+[\]:]\s*[^;=!<>]*;|[(,:]\s*{who}\s*[\]),]", re.sub(r"\bset\w+", "set", between))

    # --- the whole test
    def judge(self):
        if not self.main: return "companion"
        for at, e in self.ends:
            near = self.text[max(0, at - 220):at]; near = near[max(near.rfind("}"), near.rfind("return ")) + 1:]
            if re.search(r"\"[^\"\n]*\bSKIP", near, re.I) and re.search(r"printf|puts|print|NSLog|write", near):
                if re.fullmatch(ZERO, e): self.flags.add("skip-is-ok")
                elif re.fullmatch(r"77", e): self.flags.add("skip-is-fail")
        if self.main and not self.swift:  # if (no display) { ...; return 0; } with checks still to come
            a, b = self.main[2:4]
            for m in re.finditer(r"\bif\s*\(", self.s[a:b]):
                k = closing(self.s, a + m.end() - 1); question = self.s[a + m.end():k]; then, end = self.statement(k + 1)
                if re.fullmatch(r"\{?(?:(?!\bif\b|\bfor\b)[^{}])*(?:\breturn\s+0|\bexit\s*\(\s*0\s*\))\s*;\s*\}?", then) and any(at >= end for at, _ in self.checks) and not self.in_block_literal(a, k) \
                        and not re.search(r"\barg[cv]\b|\bpid\b|\bchild\b|\bfork\b", question) and not any(re.search(rf"\b{re.escape(v)}\b", question) for v in self.fails): self.flags.add("early-ok")
        if re.search(r"\?\s*77\b", " ".join(e for _, e in self.ends)): self.flags.add("skip-is-fail")
        if any(re.fullmatch(r"\w+", e) and not re.fullmatch(r"\d+|EXIT_\w+", e) and re.search(rf"\b{e}\s*(?:\+\+|\+=)|\+\+\s*{e}\b", self.s) for _, e in self.ends): self.flags.add("raw-count")
        can = any(re.search(ABORT, self.s) or not re.fullmatch(ZERO, e) for _, e in self.ends) or bool(re.search(ABORT, self.s)) or bool(re.search(ASSERT + r"\s*\(", self.s)) or any(macro and re.search(r"\breturn\b\s*(?!0?\s*;)", self.s[a:b]) for _, a, b, macro in self.checkers.values())
        if not can: return "vacuous"
        return max((k for _, k in self.checks), key=ORDER.index, default="vacuous")

    def says(self):
        words = " ".join(re.findall(r"//[^\n]*|/\*[\s\S]*?\*/", self.text))
        return [n for n, p in (("macos", r"macOS (?:\d|27|says|gives|answers)|(?:observ|measur|read|recorded|passes|seen)\w*\b[^.]{0,60}\bmacOS|on macOS|genuine|real Mac"), ("documentation", r"developer\.apple\.com|documentation|reference|header|specification|standard\b|RFC ?\d"),
                               ("source", r"open source|OpenSwiftUI|swift-corelibs|WebKit(?:'s)? (?:source|asks|calls)|CF-\d|GNUstep"), ("model", r"\bmodel\b|formula|written out")) if re.search(p, words, re.I)] or ["nothing"]

    def row(self):
        n = collections.Counter(k for _, k in self.checks)
        return dict(name=self.name, path=self.path, kind=self.kind, checks={k: n[k] for k in ORDER if n[k]}, flags=sorted(self.flags), says=self.says())


def new_files(patch):
    """(path, text) of the test sources that a patch adds, and how many it only changes (their text isn't here)"""
    lines = patch.read_text(errors="replace").split("\n"); new, changed = [], 0
    heads = [i for i in range(len(lines) - 1) if lines[i].startswith("--- ") and lines[i + 1].startswith("+++ ")]
    for i, after in zip(heads, heads[1:] + [len(lines)]):
        name = re.sub(r"^b/", "", lines[i + 1][4:].split("\t")[0].strip())
        if not name.endswith(SOURCE) or not re.search(r"(?:^|/)tests?/", name): continue
        if lines[i][4:].startswith("/dev/null"): new.append((name, "\n".join(l[1:] for l in lines[i + 2:after] if l[:1] == "+") + "\n"))
        else: changed += 1
    return new, changed


def collect(paths):
    """[Test], each text once; how many tests are only changed by a patch"""
    tests, seen, changed = [], set(), 0; paths = [p.resolve() for p in paths]
    def add(where, name, text):
        body = re.sub(r"\s+", " ", text)
        if (Path(name).stem, body) in seen: return
        seen.add((Path(name).stem, body)); t = Test(Path(name).stem, text, f"{where}{name}")
        if t.kind in ("vacuous", "presence") and prints_for(where, name): t.kind = "recorded"
        tests.append(t)
    for p in paths:
        for f in sorted(p.rglob("*")) if p.is_dir() else [p]:
            if common.blind(f) or not f.is_file() or common.HERE in f.resolve().parents and p.is_dir() and p.resolve() != f.resolve().parent: continue
            if f.suffix == ".patch":
                new, n = new_files(f); changed += n; at = f.relative_to(common.DEV) if common.DEV in f.resolve().parents and f.is_absolute() else f
                for name, text in new: add(f"{at}:", name, text)
            elif f.suffix in SOURCE and (p.is_file() or not re.search(r"\.patch$", f.name)): add("", str(f.relative_to(common.DEV)) if common.DEV in f.resolve().parents and f.is_absolute() else str(f), f.read_text(errors="replace"))
    return tests, changed


def prints_for(where, name):
    """Is what this program prints held against something elsewhere?"""
    if where: return False
    f = Path(name) if Path(name).is_absolute() else common.DEV / name
    if any(f.with_suffix(e).exists() for e in (".macos", ".macos.xz")): return True
    run = f.parent / "run.py"
    return run.exists() and bool(re.search(rf'^\s*"{re.escape(f.stem)}": \(', run.read_text(), re.M))


def default_paths():
    """Patches of the tree that is worked on; older copies of the same work are left out"""
    return [common.DEV / p for p in ("factory/source", "upstream", "unfinished/rebase-c84a55145e/patches")]


def gate(rows, baseline):
    """Tests that are vacuous now and weren't (or weren't there) before"""
    was = {r["name"] for r in baseline if r["kind"] == "vacuous"}
    return sorted(r["name"] for r in rows if r["kind"] == "vacuous" and r["name"] not in was)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("paths", nargs="*", type=Path); p.add_argument("--json", type=Path); p.add_argument("--gate", type=Path); p.add_argument("--list"); p.add_argument("--show")
    a = p.parse_args(argv); tests, changed = collect(a.paths or default_paths()); rows = [t.row() for t in tests]
    if a.show:
        for t in tests:
            if t.name == a.show:
                print(t.path, t.kind, *sorted(t.flags))
                for at, k in t.checks: print(f"  {t.text.count(chr(10), 0, at) + 1:4} {k:9} {' '.join(t.text[at:at + 150].split())}")
        return 0
    count = collections.Counter(r["kind"] for r in rows)
    print(f"{len(rows)} test sources read; {changed} more are only changed by a patch, so their text isn't here")
    for k in (*ORDER, "recorded", "companion"): print(f"  {k:10}{count[k]:5}")
    print("  flags    ", ", ".join(f"{k} {n}" for k, n in collections.Counter(f for r in rows for f in r["flags"]).most_common()) or "none")
    judged = [r for r in rows if r["kind"] in ORDER]; print("  says     ", ", ".join(f"{k} {n}" for k, n in collections.Counter(f for r in judged for f in r["says"]).most_common()))
    if a.list:
        for r in rows:
            if a.list in (r["kind"], *r["flags"]): print(f"  {r['name']:50} {r['checks']} {r['path']}")
    if a.json: a.json.write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")
    if a.gate:
        new = gate(rows, json.loads(a.gate.read_text())); print(f"gate: {len(new)} new vacuous tests", *new); return int(bool(new))
    return 0


if __name__ == "__main__": sys.exit(main())
