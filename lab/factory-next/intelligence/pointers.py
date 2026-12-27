#!/usr/bin/env python3
"""pointers.py: what do the values behind a pointer look like? compat/shape/shape.py compares the shape of every message with macOS's, but takes all pointers for the same. A buffer
whose elements are of another width is a fault no answer shows: one side writes 16 bits where the other reads 64, or writes past the end of what the app gave.

pointers.py macos GENERATED ROOT [NEEDS]   against macOS: GENERATED is objc2-generated (compat/shape/get.sh), ROOT is libexec/darling of a build, NEEDS the folder of the surveyed apps
pointers.py within ROOT                    against itself: one selector, two of Darling's classes, elements of different width. Only candidates: it matters where one object passes for the other.

Findings: over   Darling's elements are wider: it writes past the end of the app's buffer, or reads past it
          under  Darling's elements are narrower: every value after the first is wrong"""
import collections, concurrent.futures, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "compat" / "shape"))
import facts as F, shape as S  # noqa: E402

SIZE = {"b": 1, "i1": 1, "i2": 2, "i4": 4, "i8": 8, "f4": 4, "f8": 8, "id": 8, "cls": 8, "sel": 8, "ptr": 8}


def size(kind):
    if kind.startswith("^"):
        return 8
    if kind.startswith("{"):
        parts = re.findall(r"b|[if]\d|id|cls|sel|ptr|v|\?|opaque|obj", kind.strip("{}"))
        sizes = [SIZE.get(p) for p in parts]
        if None in sizes or not sizes:
            return None
        at = 0
        for s in sizes:
            at = -(-at // s) * s + s
        return -(-at // max(sizes)) * max(sizes)
    return SIZE.get(kind)


class Deep(F.Facts):
    """The same facts, but a pointer says what it points at: ^i2."""

    def kind(self, t, deep=0):
        k = super().kind(t, deep)
        if k != "ptr" or deep > 8:
            return k
        t = t.strip().removeprefix("crate::")
        if m := re.fullmatch(r"Option<(.*)>", t, re.S):
            return self.kind(m[1], deep + 1)
        if m := re.match(r"(?:&(?:'\w+ )?(?:mut )?|\*mut |\*const |NonNull<)(.*)", t, re.S):
            inside = m[1].rstrip(">") if t.startswith("NonNull") else m[1]
            to = self.kind(inside, deep + 1)
            return "^id" if to in ("obj", "id") else "^" + to.lstrip("^") if not to.startswith("^") else "^ptr"
        name = t.split("<")[0].split("::")[-1]
        return self.kind(self.alias[name], deep + 1) if name in self.alias else k


def deep(code):
    """As shape.decode, with ^kind for a pointer."""
    kinds, i = [], 0
    while i < len(code):
        m = re.compile(r"[rnNoORVA+j]*").match(code, i)
        c = m.end()
        one = first(code, i)
        kind = S.decode(code[i:one])[0]
        if kind == "ptr" and c < len(code) and code[c] == "^":
            to = code[c + 1:one].lstrip("rnNoORVA+j")
            kind = "^ptr" if to.startswith("^") else "ptr" if not to or to[0] in "?" else "^" + S.decode(to)[0]
        elif kind == "ptr" and c < len(code) and code[c] == "*":
            kind = "^i1"
        kinds.append(kind)
        i = re.compile(r"[-+]?\d*").match(code, one).end()
    return kinds


def first(code, i):
    """Where the type that starts at i ends."""
    while code[i] in "rnNoORVA+j":
        i += 1
    if code[i] == "^":
        return first(code, i + 1) if code[i + 1] != "?" else i + 2
    if code[i] == "@":
        if code[i + 1:i + 2] == '"':
            return code.index('"', i + 2) + 1
        if code[i + 1:i + 2] == "?":
            i += 2
            if code[i:i + 1] == "<":
                return balanced(code, i, "<", ">")
            return i
        return i + 1
    if code[i] in "{([":
        return balanced(code, i, code[i], {"{": "}", "(": ")", "[": "]"}[code[i]])
    if code[i] == "b":
        return re.compile(r"b\d*").match(code, i).end()
    return i + 1


def balanced(code, i, opens, closes):
    depth = 0
    while True:
        depth += (code[i] == opens) - (code[i] == closes)
        i += 1
        if not depth:
            return i


def judge(want, have):
    if not (want.startswith("^") and have.startswith("^")):
        return None
    w, h = size(want[1:]), size(have[1:])
    return None if w is None or h is None or w == h else "over" if h > w else "under"


def everything(root):
    files = list(S.libraries(root, []).items())
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        for (name, _), (methods, parents, _) in zip(files, pool.map(lambda f: S.image(f[1]), files)):
            for cls, sign, selector, code in methods:
                if "^" in code or "*" in code:
                    try:
                        yield name, cls, sign, selector, deep(code)
                    except (ValueError, IndexError):
                        print("not read:", cls, selector, code, file=sys.stderr)


def macos(generated, root, needs):
    f = Deep()
    skip = {"UIKit", "WatchKit", "TVMLKit", "TVUIKit", "TVServices", "CarPlay", "ClockKit", "HealthKitUI", "MessageUI", "Messages"}
    texts = [(p, re.sub(r"^\s*///[^\n]*\n", "", p.read_text(), flags=re.M)) for p in sorted(generated.rglob("*.rs")) if p.relative_to(generated).parts[0] not in skip]
    for _, t in texts:
        f.names(t)
    for p, t in texts:
        f.read(t, p.relative_to(generated).parts[0])
    names = {rust: own for rust, (own, _) in f.classes.items()}
    want = collections.defaultdict(list)
    for (owner, sign, selector), (back, kinds, framework, protocol, _) in f.methods.items():
        cls = names.get(f.categories.get(owner) or owner, owner)
        want[(None if protocol else cls, sign, selector)].append((back, kinds, owner))
    senders, found, checked = S.senders(needs), [], 0
    for library, cls, sign, selector, have in everything(root):
        for back, kinds, owner in want.get((cls, sign, selector), []) + want.get((None, sign, selector), []):
            if len(kinds) != len(have) - 3:
                continue
            for n, (w, h) in enumerate([(back, have[0]), *zip(kinds, have[3:])]):
                checked += w.startswith("^")
                if what := judge(w, h):
                    found.append((what, len(senders.get(selector, ())), f"{sign}[{cls} {selector}]", "answer" if n == 0 else f"value {n}", w, h, library.split("/")[-1]))
    found = sorted(set(found), key=lambda x: (x[0] != "over", -x[1], x[2]))
    print(f"{checked} pointers of macOS's messages compared, {len(found)} with elements of another width")
    for row in found:
        print("\t".join(map(str, row)))


def within(root):
    by = collections.defaultdict(lambda: collections.defaultdict(set))
    for library, cls, sign, selector, kinds in everything(root):
        for n, k in enumerate(kinds):
            if k.startswith("^") and size(k[1:]):
                by[(sign, selector, n)][size(k[1:])].add(cls)
    for (sign, selector, n), sizes in sorted(by.items()):
        if len(sizes) > 1:
            print(f"{sign}{selector}\tvalue {n - 2 if n else 'back'}\t" + " | ".join(f"{s} bytes: {', '.join(sorted(c)[:6])}" for s, c in sorted(sizes.items())))


if __name__ == "__main__":
    if sys.argv[1:2] == ["macos"]:
        macos(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else None)
    elif sys.argv[1:2] == ["within"]:
        within(Path(sys.argv[2]))
    else:
        sys.exit(__doc__)
