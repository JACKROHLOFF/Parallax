#!/usr/bin/env python3
"""repair.py appkit|foundation [CLASS,...]: repairs without anyone thinking about them. Takes the methods without arguments that always say one thing where macOS always says another (a start value that was never set, an old
size, nil for an empty list), writes small changes into the source (another constant, a value set in the initializers, an empty object in place of nil), compiles each, asks the class's recorded calls, and keeps a change only if
more answers are macOS's and none that was right is lost. About 3 seconds a try. In env.sh's setting; the tree must be one that may be changed (git -C $TREE diff shows what was kept).
WORK/repair-GROUP.tsv: class, method, macOS, before, what was tried, kept or not. DRY=1 only lists the changes. A method that returns a fixed value is left alone (CONSTANTS=1 tries it too): that macOS always said the same
in the recorded state, a window that is not shown for example, is no proof that it always does. Afterwards: calls.sh GROUP and tests.py over everything, since a class's change reaches its subclasses."""
import collections, lzma, os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; TREE, WORK, T0 = os.environ["TREE"], os.environ["WORK"], time.time()
CALLS = HERE.parents[1] / "compat/calls"; group = sys.argv[1]; only = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None
code = (CALLS / "against.py").read_text(); sys.path.insert(0, str(CALLS)); sys.argv = ["against.py", group, "-", "-"]; a = {"__file__": str(CALLS / "against.py"), "__name__": "x"}; exec(code[:code.index("def odd(")], a)


def answers(path): return {k: a["clean"](v) for k, v in a["load"](path).items()}


mac = answers(CALLS / f"macos/{group}.tsv.xz"); cases = collections.defaultdict(list)
for l in open(f"{WORK}/calls/{group}.cases"): f = l.rstrip("\n").split("\t"); cases[f[1]].append(f)


def ask(cls):
    """The class's calls that are answered as macOS answers them, and all answers."""
    r = subprocess.run([HERE / "calls.sh", group, cls], capture_output=True, text=True, env={**os.environ, "TOP": "0", "PARTS": "4"}); ours = answers(f"{WORK}/calls/{group}-some.tsv")
    return {f[0] for f in cases[cls] if f[0] in mac and ours.get(f[0]) == mac[f[0]]}, ours


# where each method is compiled from
made, objects = {}, [str(p) for p in Path(WORK, "obj").rglob("*.o")]
for i in range(0, len(objects), 400):
    out = subprocess.run(["llvm-nm", "-A", "--defined-only", *objects[i:i + 400]], capture_output=True, text=True, errors="replace").stdout
    for m in re.finditer(r"^(\S+\.o): *\S+ [tT] ([-+])\[(\w+)(?:\(\w*\))? (\S+)\]$", out, re.M): made.setdefault((m[3], m[2] + m[4]), m[1])


def source(o): return next(x for x in open(o + ".d").read().replace("\\\n", " ").split()[1:] if x.endswith((".m", ".mm")))


def method(text, sign, sel):
    """Start of the type, start and end of the body."""
    head = r"\s*".join(re.escape(p) + r"\s*\([^{;]*?\)\s*\w+" for p in sel.split(":")[:-1]) if ":" in sel else re.escape(sel)
    if m := re.search(r"^" + re.escape(sign) + r"\s*\(((?:[^()]|\([^()]*\))*)\)\s*" + head + r"\s*\{", text, re.M):
        i, n = m.end(), 1
        while n and i < len(text): n += {"{": 1, "}": -1}.get(text[i], 0); i += 1
        return m[1], m.end(), i - 1


def written(value, kind):
    """macOS's answer as source text, if it is something plain."""
    if re.fullmatch(r"-?[\d.]+(e[-+]?\d+)?", value):
        if re.search(r"\bBOOL\b|\bBoolean\b|\bbool\b", kind): return {"0": "NO", "1": "YES"}.get(value)
        return value
    if m := re.fullmatch(r"\{(-?[\d.]+) (-?[\d.]+)\}", value): return f"{'NSMakeRange' if 'Range' in kind else 'NSMakePoint' if 'Point' in kind else 'NSMakeSize'}({m[1]}, {m[2]})" if re.search("NSRange|NSPoint|NSSize", kind) else None
    if m := re.fullmatch(r"\{\{(-?[\d.]+) (-?[\d.]+)\} \{(-?[\d.]+) (-?[\d.]+)\}\}", value): return f"NSMakeRect({m[1]}, {m[2]}, {m[3]}, {m[4]})" if "NSRect" in kind else None
    if re.fullmatch(r'"[ -!#-\[\]-~]{0,40}"', value): return "@" + value
    return {"nil": "nil", "NULL": "NULL", "array0()": "[NSArray array]", "dictionary0()": "[NSDictionary dictionary]"}.get(value)


def initializers(text, cls):
    """Places behind self = [super init...] in the class's own initializers."""
    for m in re.finditer(r"^@implementation\s+" + cls + r"\b(.*?)^@end", text, re.S | re.M):
        for i in re.finditer(r"^-\s*(?:\((?:id|instancetype|" + cls + r" *\*)\))?\s*init[^{;]*\{", m[1], re.M):
            start = m.start(1) + i.end(); end = text.find("\n}", start); body = text[start:end]
            if "Coder" in i[0]: continue  # what a file says is no start value
            if not (s := re.search(r"(if\s*\(+\s*)?((?:self\s*=\s*)?\[super\s+init)", body)): continue
            n, k = 0, s.start(2) + s[2].index("[")
            while True:  # the end of the message
                n += {"[": 1, "]": -1}.get(body[k], 0); k += 1
                if not n: break
            if s[1]:
                g = re.match(r"[\s)]*(?:([!=]=)\s*(?:nil|NULL|0)\s*\)*)?\s*(\{|return[^;]*;|\{\s*return[^;]*;\s*\})", body[k:])
                if not g or (g[1] == "==") != ("return" in g[2]): continue
                at = k + g.end() if g[1] != "==" or "}" in g[2] or not g[2].startswith("{") else None
                if at: yield start + at, start, end
            elif body[k] == ";":
                if g := re.match(r";\s*if\s*\((?:self\s*==\s*(?:nil|NULL)|!\s*self|nil\s*==\s*self)\)\s*(?:\{\s*return[^;]*;\s*\}|return[^;]*;)", body[k:]): yield start + k + g.end(), start, end
                elif g := re.match(r";\s*if\s*\((?:self|self\s*!=\s*(?:nil|NULL))\)\s*\{", body[k:]): yield start + k + g.end(), start, end
                elif not re.match(r";\s*if\s*\([^)]*self", body[k:]): yield start + k + 1, start, end


def changes(cls, sign, sel, want, had):
    """New texts for one file each: what it is, path, text."""
    o = made.get((cls, sign + sel)); own = made.get((cls, "-init")) or made.get((cls, "-initWithFrame:")) or next((x for (c, s), x in made.items() if c == cls and s.startswith("-init")), None)
    if o:
        path = source(o); text = open(path, errors="surrogateescape").read(); found = method(text, sign, sel)
        if not found: return
        kind, i, j = found; body = re.sub(r"\s+", " ", re.sub(r"//.*|/\*.*?\*/", "", text[i:j])).strip(); value = written(want, kind)
        if value is None or not (r := re.fullmatch(r"return ([^;]*);", body)): return
        e, brace = r[1], re.search(r"return\s[^;]*;", text[i:j]); put = lambda new: text[:i + brace.start()] + new + text[i + brace.end():]
        if value == "nil": e = re.sub(r"\s*\?:\s*(\[NS(Array array|Dictionary dictionary)\]|@\"\")$", "", e)
        plain = re.fullmatch(r"nil|NO|YES|NULL|-?[\d.]+f?|@?\"[^\"]*\"|NSZero\w+|CG\w+Zero|NSMake\w+\([^()]*\)|[A-Z]\w+", e); place = re.fullmatch(r"_\w+|\w+EXTRA\(\w+, self\)->_?\w+|self->_?\w+", e)
        if plain:
            if os.environ.get("CONSTANTS"): yield "constant", path, put(f"return {value};")
        elif value in ("[NSArray array]", "[NSDictionary dictionary]") or value.startswith("@"): yield "never nil", path, put(f"return {e} ?: {value};") if had == "nil" else text
        elif value == "nil" and had in ("array0()", "dictionary0()"): yield "nil when empty", path, put(f"return [{e} count] != 0 ? {e} : nil;")
        elif value == "nil" and had == '""': yield "nil when empty", path, put(f"return [{e} length] != 0 ? {e} : nil;")
        elif place and value != "nil" and sign == "-":
            spots = list(initializers(text, cls)); out, shift = text, 0
            for at, start, end in spots:
                inside = text[start:end]
                if k := re.search(r"(?<![\w>.])" + re.escape(e) + r"\s*=\s*[^;=][^;]*;", inside): s, t, w = start + k.start(), start + k.end(), f"{e} = {value};"
                else: s = t = at; w = f"\n        {e} = {value};"
                out = out[:s + shift] + w + out[t + shift:]; shift += len(w) - (t - s)
            if spots: yield "start value", path, out
    elif own and sign == "-" and had not in ("no class", "no receiver"):  # it inherits the method: its own start value through the setter
        path = source(own); text = open(path, errors="surrogateescape").read(); setter = "set" + (sel[2:] if re.match(r"is[A-Z]", sel) else sel[0].upper() + sel[1:]); value = written(want, "BOOL" if want in ("0", "1") and had in ("0", "1") else "NSSize" if want.count("{") == 1 else "NSRect")
        spots = list(initializers(text, cls)); out, shift = text, 0
        if value and value != "nil" and spots:
            for at, *_ in spots: w = f"\n        [self {setter}: {value}];"; out = out[:at + shift] + w + out[at + shift:]; shift += len(w)
            yield "start value of its own", path, out


full = answers(f"{WORK}/calls/{group}.tsv"); wrong = collections.defaultdict(list)
for cls, cs in cases.items():
    by = collections.defaultdict(list)
    for f in cs:
        if f[0] in mac and f[0] in full: by[(f[2], f[3])].append(f[0])
    for (sign, sel), ids in by.items():
        want, had = {mac[i] for i in ids}, {full[i] for i in ids}
        if ":" not in sel and len(want) == len(had) == 1 and want != had and not (min(want) + " " + min(had)).startswith(("raises", "ends", "void")) and "absent" not in min(had): wrong[cls].append((sign, sel, min(want), min(had), ids))
log = open(f"{WORK}/repair-{group}.tsv", "a"); tried = kept = gained = 0
for cls in sorted(wrong):
    if only and cls not in only: continue
    before = None
    for sign, sel, want, had, ids in wrong[cls]:
        for what, path, text in changes(cls, sign, sel, want, had):
            old = open(path, errors="surrogateescape").read()
            if text == old: continue
            if os.environ.get("DRY"): print(f"{cls} {sign}{sel}: {had} -> {want}: {what} in {os.path.basename(path)}"); tried += 1; continue
            if before is None: before, _ = ask(cls)
            os.replace(path, path + ".before"); open(path, "w", errors="surrogateescape").write(text)  # a new file: the tree may share its files with another one
            tried += 1; target = Path(made.get((cls, sign + sel)) or next(x for (c, s), x in made.items() if c == cls and s.startswith("-init"))).parent.name
            built = subprocess.run([sys.executable, HERE / "cc.py", target], capture_output=True, text=True, env=os.environ).stdout; good = os.path.relpath(path, TREE + "/src") not in built
            right, ours = ask(cls) if good else (set(), {}); lost = before - right
            ok = good and len(right) > len(before) and not lost
            print("\t".join([cls, sign + sel, want, had, what, f"kept +{len(right) - len(before)}" if ok else "doesn't compile" if not good else f"loses {len(lost)}" if lost else "no help", os.path.relpath(path, TREE)]), file=log, flush=True)
            if ok: kept += 1; gained += len(right) - len(before); before = right; os.unlink(path + ".before"); break
            os.replace(path + ".before", path); os.utime(path); subprocess.run([sys.executable, HERE / "cc.py", target], capture_output=True, env=os.environ)
print(f"{tried} changes tried, {kept} kept, {gained} more answers are macOS's, {time.time() - T0:.0f} s")
