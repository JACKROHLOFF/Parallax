#!/usr/bin/env python3
"""written.py save MODULE...|all     keeps what build.py wrote (LAB/factory/MODULE/MODULEWritten.swift) in factory/swift/written/MODULE.tar.xz: our source and a recipe (where the library lives, what it links to)
written.py again MODULE...|all    builds the frameworks from there, without any file of macOS's: compiled against the Darling that is here, linked, laid into PARTS. What this Darling has itself already, or
                                  what doesn't fit it, is left out line by line and said (LAB/factory/MODULE/left-out.txt). Modules that another one imports come first. JOBS=1: how many at a time; DRY=1: nothing is laid down
written.py check MODULE...|all    is any function body in what we wrote that stands in macOS's interface file? (save asks this too, and refuses)

The names and types in these sources are those of macOS's public interface; the bodies are ours (make.py), or open source's with the credit in the file's head. What is written by hand lies in edges/ and isn't copied."""
import collections, fcntl, hashlib, io, json, os, re, subprocess, sys, tarfile, tempfile, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import build as b  # noqa: E402
from alive import alive  # noqa: E402

library, Stop = b.library, b.Stop
WRITTEN = Path(os.environ.get("WRITTEN") or here / "written")
WAY = b"1"  # another number when the fitting itself changes, so that every module is fitted from the start once more
NEEDS_DONORS = "headers of open source (donors.sh)"


def names(args, there):
    return sorted(there) if args == ["all"] else args


def squash(text):
    return re.sub(r"\s+", "", text)


def bodies(module):
    """The function bodies that macOS's interface file shows (of functions that applications get copies of), without white space"""
    out = set()
    text = b.face(module)
    for d in b.every(b.parse(b.bare(text) if "/*" in text else text)[0]) if text else ():
        if d.kind in ("func", "init", "var", "subscript", "deinit") and isinstance(d.body, str):
            body = squash(d.body)
            if len(body) >= 24 and re.search(r"\w\(|=|return", body):
                out.add(body)
    return out


def check(module, text):
    # A body of one expression can be the same by itself (two ways to write `a == b` don't exist); those that say more have to be ours
    ours, open_source = squash(text), squash("".join(t for t, _ in b.donors(module)))  # Apple's own open source has some of them, with a licence that lets us take them
    return [x for x in bodies(module) if x in ours and x not in open_source and (x.count("(") > 1 or len(x) > 60)]


def save(module):
    folder = b.FACTORY / module
    report = json.loads((folder / "report.json").read_text()) if (folder / "report.json").exists() else {"stopped": "never built"}
    if "stopped" in report:
        return f"{module}: not finished: {report['stopped'][:100]}"
    text = (folder / f"{module}Written.swift").read_text()
    if same := check(module, text):
        return f"{module}: NOT SAVED: {len(same)} bodies stand in macOS's interface file too, like {same[0][:90]}"
    m = b.Module(module)
    recipe = {"module": module, "homes": [[h, n] for h, n, _ in m.homes], "kind": m.kind, "under": m.under, "beside": sorted(m.beside), "names": report.get("names"), "asked": report.get("asked"), "left": [[l["name"], l["why"][:160]] for l in report["left"] if not l["clients"]],
              "donors": sorted({c for _, c in m.donors}), "needs": [NEEDS_DONORS] if list(b.DONORS.glob(f"*/{module}/Headers")) else []}
    if (second := folder / "second-names.txt").exists():
        recipe["second"] = {l.split()[1]: l.split()[0] for l in second.read_text().splitlines()}
    WRITTEN.mkdir(exist_ok=True)
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w:xz", preset=9) as tar:
        for name, data in ((f"{module}Written.swift", text), ("recipe.json", json.dumps(recipe, indent=1))):
            info = tarfile.TarInfo(name)
            info.size = len(data.encode())
            tar.addfile(info, io.BytesIO(data.encode()))
    (WRITTEN / f"{module}.tar.xz").write_bytes(raw.getvalue())
    return f"{module}: {len(text) >> 10} KB in {len(raw.getvalue()) >> 10} KB; {report['names'][0]} of {report['names'][1]} names" if report.get("names") else f"{module}: {len(text) >> 10} KB in {len(raw.getvalue()) >> 10} KB"


def read(module):
    with tarfile.open(WRITTEN / f"{module}.tar.xz") as tar:
        return alive(tar.extractfile(f"{module}Written.swift").read().decode()), json.loads(tar.extractfile("recipe.json").read())


class Again(b.Module):
    """A module whose source is finished"""

    def __init__(self, name):
        text, recipe = read(name)
        self.name, self.above, self.begin, self.text = name, (name,), time.time(), text
        self.whole = text  # as the factory wrote it, before anything gave way
        self.folder = b.FACTORY / name
        self.folder.mkdir(parents=True, exist_ok=True)
        self.objc = b.SDK / f"{name}.framework"
        homes = [(h, n, None) for h, n in recipe["homes"]]
        # This Darling may have its Swift part in the other home, or none of them at all
        homes = [h for h in homes if b.usable(h[0])] or homes
        homes.sort(key=lambda h: (b.compile_words(name) is not None and b.link_edge(h[0]) is not None and b.swift_part(h[0], name), h[1]), reverse=True)
        self.homes, self.install, self.tbd = homes, homes[0][0], None
        self.own, self.edge = b.compile_words(name), b.link_edge(self.install)
        self.under = bool(recipe["under"] and self.objc.exists() and (list(self.objc.glob("Modules/module.modulemap")) or list(self.objc.glob("Headers/*.h"))))
        if self.under:
            b.describe(name)
        self.kind = "added to" if self.own else "joined" if self.edge else "instead" if self.install in library.index(b.ARCH) else "new"
        self.edges = [*sorted((here / "edges").glob(f"{name}.swift")), *sorted((here / "edges").glob(f"{name}+*.swift"))]
        self.beside, self.out_of_it, self.recipe = set(recipe["beside"]), [], recipe
        # What came out of the last time with the same source, the same tool and the same Darling beside it: AppIntents takes 16 minutes from the start, and two rounds from there. Only a start: all is compiled again
        own = [(self.own[2] / s).resolve() for s in self.own[1]] if self.own else []
        what = hashlib.sha256(b"".join(f.read_bytes() for f in (WRITTEN / f"{name}.tar.xz", *self.edges, *(here / "edges").glob(f"{name}.bodies"), *own)) + WAY).hexdigest()[:16]
        self.fitted, self.source = self.folder / f"fitted-{b.ARCH}-{what}.json", hashlib.sha256((WRITTEN / f"{name}.tar.xz").read_bytes() + WAY).hexdigest()[:16]
        # Something written by hand beside it has changed: the last fit of the same source is still the best start, most of what gave way gives way again. What it left out isn't tried again, and it says so
        last = self.fitted if self.fitted.exists() else next((f for f in sorted(self.folder.glob(f"fitted-{b.ARCH}-*.json"), key=lambda f: -f.stat().st_mtime) if (old := json.loads(f.read_text())).get("source") == self.source and set(old.get("taken", self.taken())) <= set(self.taken())), None)  # what the hand has given back must come from the source again
        self.goes_on = bool(last and not os.environ.get("FROM_THE_START"))
        if self.goes_on:
            self.text, self.out_of_it, self.beside = (lambda d: (d["text"], d["out"], set(d["beside"])))(json.loads(last.read_text()))
            if last != self.fitted: print(f"{name}: begins with its last fit; the {len(self.out_of_it)} lines that gave way then aren't tried again (FROM_THE_START=1 does)", flush=True)

    def second_names(self, out):
        """As they were found where macOS's lists are at hand (build.py), as far as this Darling has the thing itself"""
        have = set(library.exports(out, b.ARCH))
        asked = here / "edges/second.json"  # and those that only applications tell of (seconds.py)
        both = {**self.recipe.get("second", {}), **(json.loads(asked.read_text()).get(self.name, {}) if asked.exists() else {})}
        return {theirs: ours for theirs, ours in both.items() if ours in have and theirs not in have}

    def over(self, lines, i):
        """A line that makes a value of a type the written way (`_make`), which Darling's own type of that name doesn't have. A structure takes a neutral value. For a class the hand-written part of the module says how
        Darling's own initializer is called, with what the written one was given: `// bridge: IntentParameter: self.init(title: {title|""}, given: {default|nil})`"""
        line, deep = lines[i], len(lines[i]) - len(lines[i].lstrip())
        if "self.init(_make: ())" in line:
            head = next((l for l in reversed(lines[:i]) if l.strip() and len(l) - len(l.lstrip()) < deep and l.rstrip().endswith("{")), "")
            of = re.search(r"\b(?:struct|class|enum|actor|extension) ([\w.]+)", head)
            if not of: return line
            name = of[1].split(".")[-1]; how = {m[1]: m[2] for e in self.edges for m in re.finditer(r"^// bridge: (\w+): (.*)$", e.read_text(), re.M)}.get(name)
            if how:
                given = {m[1]: m[2] or m[1] for m in re.finditer(r"[(,] ?(\w+)(?: (\w+))?: ", line.split(" { ")[0])}
                return line.replace("self.init(_make: ())", re.sub(r"\{(\w+)\|([^}]*)\}", lambda m: given.get(m[1], m[2]), how))
            return line if "convenience" in line else line.replace("self.init(_make: ())", f'self = _neutral("{name}.init")')
        return re.sub(r"\b(?:[A-Z]\w*\.)*([A-Z]\w*)\(_make: \(\)(?:, \[[^\]]*\])?\)", lambda m: m[0] if m[1] == "Self" else f'_neutral("{m[1]}")', line)

    def grow(self, lines, i, end):
        """Darling has a type of this name itself, a smaller one as a rule: what it hasn't yet is added to it, instead of giving up the whole type (26 December: 109 lines of Darling's own took 1,400 names away from
        StoreKit, and AppIntents lost half of its names the same way). Gives back the lines of the extensions that take the type's place at the end of the file. What Darling's type has as well gives way line by line in
        the next round. It can't take over: cases of an enumeration, stored values (they are computed, and neutral) and initializers that fill them in."""
        head = re.match(r"\s*(?:@\S+(?:\([^)]*\))?\s+)*(?:public |final |indirect )*(struct|class|enum|actor) (\w+)(<[^{]*?>)?\s*(?::\s*([^{]*?))?\s*(?:where [^{]*)?\{", lines[i])
        above, known, deep = [], None, len(lines[i]) - len(lines[i].lstrip())
        for j in range(i - 1, -1, -1):  # the types that this one lies in
            if not deep: break
            level = len(lines[j]) - len(lines[j].lstrip())
            if lines[j].strip() and level < deep and lines[j].rstrip().endswith("{"):
                outer = re.search(r"\b(?:struct|class|enum|actor|extension) ([\w.]+)", lines[j]); deep = level
                if not outer: return []
                above.insert(0, outer[1]); known = re.search(r"\bextension [\w.]+", lines[j])  # an extension names its type in full, also one of another module's
        if not head or end - i < 2: return []
        full = ".".join([*above, head[2]]); full = full if known or full.startswith(self.name + ".") else f"{self.name}.{full}"; out, inner = [f"extension {full} {{"], []
        attributes = re.match(r"\s*((?:@available\([^)]*\)\s+)*)", lines[i])[1]
        step = next((len(l) - len(l.lstrip()) for l in lines[i + 1:end] if l.strip()), 2); j = i + 1
        while j < end - 1:
            line, last = lines[j], j + 1; depth = line.count("{") - line.count("}")
            while depth > 0 and last < end - 1: depth += lines[last].count("{") - lines[last].count("}"); last += 1
            if last > j + 1: inner += lines[j:last]  # a type inside, or something of several lines
            else:
                line = re.sub(r"_kept\.get\(\"[^\"]*\", (\"[^\"]*\")\)", r"_neutral(\1)", line); line = re.sub(r"_kept\.keep\(\"([^\"]*)\", [^)]*\)", r'_unfinished("\1")', line)
                kept = re.match(r"(\s*(?:@\S+(?:\([^)]*\))? )*(?:public|internal) )(?:final )?(?:let|(?:internal\(set\) |private\(set\) )?var) (`?\w+`?): ([^={]+?)(?: = .*)?$", line)
                if kept and " static " not in line: line = f'{kept[1]}var {kept[2]}: {kept[3]} {{ get {{ _unfinished("{head[2]}.{kept[2]}"); return _neutral("{head[2]}.{kept[2]}") }} }}'
                if line.strip() and "_kept" not in line and not re.match(r"\s*(?:indirect )?case |\s*(?:@\S+ )*(?:internal|public|convenience|required|override) (?:(?:convenience|required|override) )*init\b.*self\.\w+ = ", line) and "_make: Void" not in line: out.append(line)
            j = last
        out += [*inner, "}"]
        if attributes: out[0] = attributes + out[0]
        for protocol in re.split(r",\s*(?![^<]*>)", head[4] or ""):
            if protocol.strip() and head[1] != "class": out.append(f"{attributes}extension {full} : {protocol.strip()} {{}}")
        self.grown = getattr(self, "grown", []) + [full]
        return out

    @classmethod
    def labels_of(cls, line, member):
        """`_:id:content:` of a function's declaration"""
        return "".join(label + ":" for label, _, _ in cls.parameters(line, member))

    @staticmethod
    def parameters(line, member):
        """(label, name, type) of each parameter of a function's declaration"""
        at = line.find("(", re.search(rf"\b{re.escape(member)}\b", line).end()); deep, parts, last = 0, [], at + 1
        for i in range(at, len(line)):
            c = line[i]
            if c in "([{<": deep += 1
            elif c in ")]}" or c == ">" and line[i - 1] != "-": deep -= 1
            if c == "," and deep == 1 or not deep: parts.append(line[last:i]); last = i + 1
            if not deep: break
        found = []
        for x in parts:
            if x.strip():
                names, _, kind = re.sub(r"^(?:@[\w.]+(?:<[^>]*>)?(?:\([^)]*\))? +|isolated +)*", "", x.strip()).partition(":"); names = names.replace("`", "").split()
                found.append((names[0], names[-1], kind.split(" = ")[0].strip()))
        return found

    def not_to_itself(self):
        """`init<T>(value: T) where Value == T?` hands its work on to `init(value: Value)`. Written as `self.init(value: value)`, the compiler finds the same function again, and it never ends (Tab, 26 December)."""
        lines, hit = self.text.split("\n"), 0
        for i, line in enumerate(lines):
            if (m := re.search(r"\bValue == (\w+)\?", line)) and re.search(rf"\bvalue: {m[1]}\b", line) and "{ self.init(" in line and ", value: value" in line.split("{ self.init(")[1]:
                head, body = line.split("{ self.init(", 1)
                lines[i] = head + "{ self.init(" + body.replace("value: value", "value: Swift.Optional(value)", 1); hit += 1
        self.text = "\n".join(lines)
        if hit: self.say(f"{hit} functions hand an optional on, not themselves")

    def give_way(self):
        """What a file written by hand has whole goes out of the written one before anything is compiled: the compiler would complain about either of the two. In the hand-written file's head, separated by commas:
        `// takes over: Type` (its declaration and its extensions, but for those that say only that it conforms, and those of the factory's own), `// takes over: extension Type` (only these: the type stays),
        `// takes over: Type.name` (all functions, variables and initializers of that name, in the type and its extensions), `// takes over: Type.name(label:label:)` (only those with these labels; `_` for none)"""
        asked = [x.strip() for e in self.edges for line in re.findall(r"^// takes over: (.*)$", e.read_text(), re.M) for x in line.split(",") if x.strip()]
        if not asked:
            return
        self.taken_over = True
        lines, missed = self.text.split("\n"), []
        def end(i):
            depth, n = lines[i].count("{") - lines[i].count("}"), i + 1
            while depth > 0 and n < len(lines):
                depth += lines[n].count("{") - lines[n].count("}"); n += 1
            return n
        for ask in asked:
            only, name = ask.startswith("extension "), ask.removeprefix("extension ")
            of, _, member = name.partition(".")
            member, _, labels = member.partition("("); labels = labels.rstrip(")")
            declared = re.compile(rf"(?:@\S+ )*(?:(?:public|final|open|indirect) )*(?:struct|class|enum|actor|protocol) {of}\b")
            beside = re.compile(rf"(?:@\S+ )*(?:nonisolated )?extension (?:\w+\.)?{of}(?![\w.])")
            hit = 0
            for i, line in enumerate(lines):
                own, more = bool(declared.match(line)), bool(beside.match(line))
                if not (own or more):
                    continue
                last = end(i)
                if member:
                    for n in range(i + 1, last):
                        if re.search(rf"\b(?:func|var|let|init|subscript)\b(?: `?{re.escape(member)}\b)?", lines[n].split("{")[0]) and re.match(rf"\s+(?:@\S+ )*(?:\w+ )*?(?:(?:func|var|let) `?{re.escape(member)}\b|{re.escape(member)}\b(?=[?(<]))", lines[n]):
                            if labels and labels != self.labels_of(lines[n], member): continue
                            stop = end(n); lines[n:stop] = [""] * (stop - n); hit += 1
                elif own and not only or more and "_Makeable" not in line and any(x.strip(" }") for x in lines[i + 1:last]):
                    lines[i:last] = [""] * (last - i); hit += 1
            if not hit:
                missed.append(ask)
        self.text = "\n".join(lines)
        self.say(f"{len(asked)} things are written by hand" + (f"; not found in the written part: {', '.join(missed)}" if missed and not self.goes_on else ""))

    def taken(self):
        return sorted(x.strip() for e in self.edges for kind, line in re.findall(r"^// (takes over: |instead of )(.*)$", e.read_text(), re.M) for x in (line.split(",") if kind[0] == "t" else [line]) if x.strip())

    def fill_in(self):
        """edges/MODULE.bodies: only what a function does is written by hand, its declaration stays the factory's, so no name can get lost and all variants get the same body. A line each: `Type.member = body`, `Type.member(label:label:) = body`,
        several names separated by ` | `; a line that begins with a blank goes on. `Type.member[text]`: only where the declaration has this text. `*` as the type: every type. In a body $1 is the first parameter's name, $text1 the first parameter as a SwiftUI.Text, $kept a dictionary of all parameters"""
        for this, that in (x for e in self.edges for x in re.findall(r"^// instead of `(.*?)`: `(.*?)`", e.read_text(), re.M)):  # attributes that no exported name shows, such as a result builder
            self.text = self.text.replace(this, that)
        source = here / f"edges/{self.name}.bodies"
        if not source.exists():
            return
        wanted = []
        for line in source.read_text().split("\n"):
            if line.startswith("#") or not line.strip():
                continue
            if line[0] == " ":
                wanted[-1][1] += "\n   " + line
                continue
            names, body = line.split(" = ", 1)
            wanted.append([[re.fullmatch(r"([\w*]+)\.`?([\w]+)`?(?:\(([^()]*)\))?(?:\[(.*)\])?", x.strip()).groups() for x in names.split(" | ")], body, 0])
        wanted.sort(key=lambda one: all(labels is None for _, _, labels, _ in one[0]))  # with labels first: a name alone means the rest
        out, within = [], None
        for line in self.text.split("\n"):
            if m := re.match(r"(?:@\S+(?:\([^)]*\))? )*(?:(?:nonisolated|public|internal|final|open|indirect) )*(struct|class|enum|actor|protocol|extension) (?:\w+\.)*(\w+)", line):
                within = m[2] if m[1] != "protocol" else None  # what a protocol asks for has no body
            m = within and re.match(r"\s+(?:@\S+(?:\([^)]*\))? +)*(?:\w+ )*?(?:(func|var) `?(\w+)|(init)\b)", line)
            if not m or line.count("{") != line.count("}") or line.lstrip().startswith(("internal init(_make", "public init(_make")):
                out.append(line); continue
            name, kind = m[2] or m[3], m[1] or "init"
            for one in wanted:
                if not any(of in ("*", within) and what == name and (labels is None or kind != "var" and labels == self.labels_of(line, name)) and (has or "") in line for of, what, labels, has in one[0]):
                    continue
                deep, at = 0, m.end()
                for at in range(m.end(), len(line)):
                    c = line[at]
                    if c == "{" and not deep: break
                    if c in "([{<": deep += 1
                    elif c in ")]}" or c == ">" and line[at - 1] != "-": deep -= 1
                else: break
                given = self.parameters(line, name) if kind != "var" else []
                text = {"SwiftUI.Text": "{}"}
                body = re.sub(r"\$text([1-9])", lambda x: given[int(x[1]) - 1][1] if given[int(x[1]) - 1][2] == "SwiftUI.Text" else f"SwiftUI.Text({given[int(x[1]) - 1][1]})", one[1])
                body = re.sub(r"\$([1-9])", lambda x: given[int(x[1]) - 1][1], body).replace("$kept", "[" + (", ".join(f'"{n}": {n} as Any' for _, n, _ in given) or ":") + "]")
                line = line[:at] + ("{ get { " + body + " } }" if kind == "var" else "{ " + body + " }"); one[2] += 1
                break
            out.append(line)
        self.text = "\n".join(out); none = [f"{of}.{what}" for one in wanted if not one[2] for of, what, _, _ in one[0]]
        self.say(f"{sum(one[2] for one in wanted)} functions have a body written by hand" + (f"; nothing has the name {', '.join(none)}" if none else ""))

    def compare(self):
        """A comparison without a body never gets an empty answer, which would be a wrong one that nobody notices (`Date <= Date` was always false): <=, >=, > and != follow from < and ==, and those two compare what the values hold"""
        rule = {"<=": "!({1} < {0})", ">=": "!({0} < {1})", ">": "{1} < {0}", "!=": "!({0} == {1})", "==": "_alike({0}, {1})", "<": "_before({0}, {1})"}
        found = []
        def one(m):
            found.append(m[5])
            return m[1] + "{ " + rule[m[2]].format(m[3], m[4]) + " }"
        self.text = re.sub(r"""(func (<=|>=|>|!=|==|<) \((?:\w+ )?(\w+): [^(){},]+, (?:\w+ )?(\w+): [^(){},]+\) -> Swift\.Bool )\{ _unfinished\("([^"]+)"\); return _neutral\("[^"]+"\) \}""", one, self.text)
        if found:
            self.say(f"{len(found)} comparisons follow from what the values hold: {', '.join(found)[:300]}")
        if left := re.findall(r'func ((?:[<>!=]=|<|>) \([^{]*)\{[^{}]*_neutral\(', self.text):
            self.say(f"{len(left)} COMPARISONS WITH AN EMPTY ANSWER: {'; '.join(left)[:300]}")

    def leave_out(self, at, why, hand=None):
        """Takes back the declarations on these lines: a line of its own, or all of a type or extension that begins there. hand: in the copy of a file that was written by hand"""
        lines = (hand.read_text() if hand else self.text).split("\n")
        hit = 0
        for n in sorted(at, reverse=True):
            i = min(n - 1, len(lines) - 1)
            while i > 0 and (not lines[i].strip() or lines[i].strip() == "}" or lines[i].lstrip().startswith("//")):
                i -= 1
            line, end = lines[i], i + 1
            if not line.strip() or re.match(r"\s*(?:@_exported )?public import ", line) and "no such module" not in at[n]:
                continue
            depth = line.count("{") - line.count("}")
            while depth > 0 and end < len(lines):
                depth += lines[end].count("{") - lines[end].count("}")
                end += 1
            if not hand and "'_kept'" in at[n] and "_kept.get(" in line and end == i + 1:  # an extension of a type that is Darling's now: nothing is kept in it
                lines[i] = re.sub(r"_kept\.get\(\"[^\"]*\", (\"[^\"]*\")\)", r"_neutral(\1)", line)
                hit += 1
                continue
            if not hand and "_make" in at[n] + line and end == i + 1 and (other := self.over(lines, i)) and other != line:
                lines[i] = other
                hit += 1
                continue
            more = self.grow(lines, i, end) if not hand and "invalid redeclaration" in at[n] else []
            if not more:
                self.out_of_it.append(f"{at[n][:140]}\t{line.strip()[:200]}")
            lines[i:end] = [""] * (end - i)
            lines += more
            hit += 1
        if hand:
            hand.write_text("\n".join(lines))
        else:
            self.text = "\n".join(lines)
        return hit

    def compile(self):
        self.not_to_itself(); self.give_way(); self.fill_in(); self.compare()
        file = self.folder / f"{self.name}Written.swift"
        kept = [self.folder / n for n in self.kept()]
        for k in kept:
            k.write_text((here / k.name).read_text())
        # What was written by hand gives way line by line as well, in a copy: a Darling that is further may have it by itself
        for i, e in enumerate(self.edges):
            if e.parent != self.folder:
                self.edges[i] = self.folder / e.name
                self.edges[i].write_text(e.read_text())
        folder = self.own[2] if self.own else b.BUILD
        ours, beside = [str(file), *map(str, kept), *map(str, self.edges)], [str((folder / s).resolve()) for s in self.own[1]] if self.own else []
        self.objects = [self.folder / f"{Path(f).stem}.{b.ARCH}.o" for f in ours]
        primary = [x for f in ours for x in ("-primary-file", f)]
        module = b.OURS / f"{self.name}.swiftmodule"
        for n in range(80):
            if os.environ.get("ROUNDS"):  # what gave way in the last round, and why
                new = self.out_of_it[getattr(self, "told", 0):]; self.told = len(self.out_of_it)
                kinds = collections.Counter(re.sub(r"'[^']*'", "X", l.split("\t")[0]) for l in new)
                self.say(f"round {n}: {len(self.text)} characters, {sum(kinds.values())} gone: " + "; ".join(f"{c} {k[:60]}" for k, c in kinds.most_common(4)) + ("  e.g. " + new[0].replace("\t", " <- ")[:200] if new else ""))
            file.write_text(self.text)
            for step in (["-typecheck", *primary, *beside], ["-c", *primary, *beside, *[x for o in self.objects for x in ("-o", str(o))]], ["-emit-module", *b.SKIP, "-emit-module-path", str(module), "-o", str(module), "-emit-abi-descriptor-path", str(self.folder / f"{self.name}.abi.json"), *ours, *beside]):  # the descriptor: what compat/judges/frozen.py reads
                done = subprocess.run([*self.words(), *step], capture_output=True, text=True, errors="replace", cwd=folder)
                if done.returncode:
                    break
            if not done.returncode:
                self.say(f"round {n + 1}: compiles" + (f"; {len(self.grown)} of Darling's own types get what they lack" if getattr(self, "grown", None) else "") + (f"; {len(self.out_of_it)} declarations left out" if self.out_of_it else ""))
                return
            lost = set(re.findall(r"(?:no such module|missing required module|cannot load underlying module for) '(\w+)'", done.stderr))
            if any([b.describe(x) for x in lost]):
                continue
            more = {m for t in set(re.findall(r"cannot find type '(\w+)' in scope", done.stderr)) for m in b.described_with(t)} - self.beside - {self.name}
            if more:
                self.beside |= more
                continue
            found = {}
            for path, line, why in re.findall(r"^(\S+?):(\d+):\d+: error: (.*)$", done.stderr, re.M):
                if Path(path).name == file.name:
                    found.setdefault(int(line), why)
            by_hand = {}
            for path, line, why in re.findall(r"^(\S+?):(\d+):\d+: error: ((?:invalid redeclaration|redundant conformance|extension outside of file declaring \w+ '\w+' prevents automatic synthesis).*)$", done.stderr, re.M):
                if Path(path) in self.edges:
                    by_hand.setdefault(Path(path), {})[int(line)] = why
            if not found and by_hand and sum(self.leave_out(at, "compiler", hand) for hand, at in by_hand.items()):
                continue
            # Darling has it too: the compiler complains about Darling's file and says in a note where the first one stands
            if not found:
                for path, line, why in re.findall(r"^(\S+?):(\d+):\d+: note: (.*(?:declares conformance to protocol|previously declared here).*)$", done.stderr, re.M):
                    if Path(path).name == file.name:
                        found.setdefault(int(line), "Darling has it: " + why)
                    elif Path(path) in self.edges:
                        by_hand.setdefault(Path(path), {})[int(line)] = "Darling has it: " + why
                if not found and by_hand and sum(self.leave_out(at, "compiler", hand) for hand, at in by_hand.items()):
                    continue
                # The same function twice, with other attributes: the compiler sees it only when it writes the code down, and names it in full
                if not found:
                    for user, said in library.demangled({"_" + x for x in re.findall(r"error: multiple definitions of symbol '(\$s[^']+)'", done.stderr)}).items():
                        found.update(dict.fromkeys(self.lines_by_labels(said, self.text) or self.lines_of(said, self.text), "Darling has it: " + said[:120]))
            # A type that is there twice makes errors all over: it comes first and alone, or what merely follows from it is given up too
            text = self.text.split("\n")
            twice = {k: v for k, v in found.items() if "invalid redeclaration" in v and re.match(r"\s*(?:@\S+(?:\([^)]*\))?\s+)*(?:public |final |indirect )*(?:struct|class|enum|actor) ", text[k - 1])}
            if twice and self.leave_out(twice, "compiler"):
                continue
            first = min((self.rank(w) for w in found.values()), default=0)
            if not found or not self.leave_out({k: v for k, v in found.items() if self.rank(v) == first}, "compiler"):
                raise Stop("doesn't compile against this Darling:\n" + ("\n".join(l for l in done.stderr.splitlines() if "error:" in l)[:1500] or f"ended with {done.returncode}: {done.stderr[-600:]}"))
        raise Stop("still errors after 80 rounds")

    def lines_of(self, said, text, types=False):
        """Where a (demangled) name is declared: the numbers of the lines, from 1. types: also the line where a type of that name begins"""
        last = re.search(rf"\b{self.name}\.((?:\w+\.)*)(\w+)", said) or re.search(r"\(extension in \w+\):((?:\w+\.)*)(\w+)", said)
        if not last:
            return []
        of, kinds = last[1].rstrip(".").split(".")[-1], "var|let|func|case|typealias" + ("|struct|class|enum" if types else "")
        labels = re.findall(r"[(,]\s*(\w+): ", said[last.end():]) if types else []
        found, above = [], []  # above: the lines that this one is inside of, as (indentation, line)
        for i, line in enumerate(text.split("\n")):
            if not line.strip():
                continue
            deep = len(line) - len(line.lstrip())
            while above and above[-1][0] >= deep:
                above.pop()
            if (re.search(rf"\b(?:{kinds})\s+`?{re.escape(last[2])}\b", line) or last[2] == "init" and re.search(r"\binit\b", line) and (types or of in line)) and all(re.search(rf"\b{x}\b", line) for x in labels):
                found.append((i + 1, " ".join([*(a for _, a in above), line])))
            above.append((deep, line))
        inside = [n for n, where in found if of and re.search(rf"\b{re.escape(of.removesuffix('Ref'))}\b", where)] if types else []
        # A member of a type is looked for in that type alone: Darling's one hash(into:) took all 21 of StoreKit's back, and with them the types that needed theirs
        return inside if types and of and of != self.name else [n for n, _ in found]

    def lines_by_labels(self, said, text):
        """Where a function with this name and exactly these names of arguments is declared, whatever its type is called"""
        m = re.search(r"(\w+)(?:<[^()]*>)?\(((?:[^()]|\([^()]*\))*)\)[^()]*$", said.replace("@Sendable () -> ", "")) or re.search(r"(\w+)\((.*)\)", said)
        labels = re.findall(r"(?:^|, )(\w+): ", m[2]) if m else []
        if not labels or labels == ["_"] * len(labels):
            return []
        name = re.escape(m[1]); found = []
        for i, line in enumerate(text.split("\n")):
            if (d := re.search(rf"\b(?:func\s+)?`?{name}`?(?:<[^(]*>)?[?!]?\((.*)", line)) and re.search(rf"\bfunc\s+`?{name}\b" if m[1] != "init" else r"\binit\b", line[:d.end(0) - len(d[1])]) and all(re.search(rf"(?:^|, )\s*(?:@\w+\s+)*{x}\b[^,:]*:", d[1]) for x in labels if x != "_"):
                found.append(i + 1)
        return found

    def blame(self, said, why, to=None):
        """Darling has grown and has this name by now: ours gives way, in the written file or in what was written by hand"""
        hit = 0
        # A conformance that the compiler fills in by itself has nothing but its head in the source
        if m := re.search(r"([\w.<>]+)\.(?:== infix|hashValue\b|hash\()|conformance descriptor for (?:<[^>]*> )?([\w.<>]+) : ([\w.]+)", said):
            of = re.sub(r"<[^>]*>", "", m[1] or m[2]).split(".")[-1]
            protocol = m[3].split(".")[-1] if m[3] else "Equatable" if "== infix" in said else "Hashable"
            hit = self.leave_out({i + 1: why for i, l in enumerate(self.text.split("\n")) if re.match(rf"\s*extension [\w.]*\b{of}\s*:[^{{]*\b{protocol}\b", l)}, "linker")
        hit += self.leave_out(dict.fromkeys(self.lines_of(said, self.text, True), why), "linker")
        return hit + sum(self.leave_out(dict.fromkeys(self.lines_of(said, e.read_text(), True), why), "linker", e) for e in self.edges if e.parent == self.folder)

    def save(self):
        """The source is finished: what gives way here is not saved"""

    def link(self):
        for _ in range(12):
            nobody = self.once()
            if not nobody:
                return
            # Which declarations need what isn't there: said by the names of the functions that use it
            at, texts = {}, library.demangled(set(nobody))
            users = {u for o in self.objects for v in library.users(o, nobody).values() for u in v}
            why = "needs " + ", ".join(sorted(texts.values()))[:120]
            for user, said in library.demangled(users).items():
                # A class of Objective-C has two names (CKRecordZoneID is CKRecordZone.ID in the text); then the names of the arguments find the declaration. Without this, two default values kept all of CloudKit out
                at.update(dict.fromkeys(self.lines_of(said, self.text) or self.lines_by_labels(said, self.text), why))
            if not at or not self.leave_out(at, "linker"):
                raise Stop("needs names that no library of this Darling has: " + ", ".join(texts.get(x, x)[:110] for x in nobody[:6]))
            self.compile()
        raise Stop("still needs names that no library of this Darling has")

    def lost_by_hand(self, have):
        """Names that the factory's own version of these declarations had and the hand-written one doesn't: a program that asks for one of them stops. `let` for a property that macOS computes, a convenience
        initializer for a designated one, a function in an extension instead of the class: each is another name. (SwiftData's first hand-written part lost 24, and two of four applications ended at them.)"""
        if not getattr(self, "taken_over", False) or self.own:
            return []
        known = self.folder / f"names-{self.source}.json"
        if known.exists():
            named = set(json.loads(known.read_text()))
        else:
            with tempfile.TemporaryDirectory() as place:
                files = [Path(place) / f"{self.name}Written.swift", *(Path(place) / k for k in self.kept())]
                files[0].write_text(self.whole)
                for f in files[1:]: f.write_text((here / f.name).read_text())
                done = subprocess.run([*self.words(), "-c", *(x for f in files for x in ("-primary-file", str(f))), *(x for f in files for x in ("-o", f"{f}.o"))], capture_output=True, text=True, errors="replace", cwd=b.BUILD)
                if done.returncode:
                    self.say("whether the hand-written part lost names isn't known, the factory's own doesn't compile here: " + next((l for l in done.stderr.splitlines() if "error:" in l), "?")[-200:]); return []
                named = {l.split()[-1] for f in files for l in subprocess.run([str(library.NM), "-m", "--defined-only", f"{f}.o"], capture_output=True, text=True, errors="replace").stdout.splitlines() if (") external " in l or ") weak external " in l) and "private external" not in l}
            known.write_text(json.dumps(sorted(named)))
        # The witnesses of a protocol and the like depend on how it is written inside, no program asks for them by name
        return sorted(n for n in named - have if n.startswith("_$s") and not re.search(r"_[Kk]ept|_[Mm]ake|9_Makeable|TW$|Wl$|WL$|WOs$|WOe$", n))

    def tell(self, before):
        have = set(library.exports(self.out, b.ARCH))
        if lost := self.lost_by_hand(have):
            texts = library.demangled(set(lost))
            self.say(f"LOST: the hand-written part lacks {len(lost)} names that the factory's own had:\n" + "\n".join("    " + texts.get(n, n)[:170] for n in lost[:12]) + (f"\n    and {len(lost) - 12} more" if len(lost) > 12 else ""))
        (self.folder / "left-out.txt").write_text("".join(l + "\n" for l in self.out_of_it))
        wanted = {n for h, _, _ in self.homes for n in b.asked_of(h)} if (b.SHARE.parent / "demand").exists() else set()
        mine = {n for n in wanted if re.match(rf"_\$s\w*{len(self.name)}{self.name}", n)}
        self.say(f"{self.kind}: {len(have - before)} names more than before, {len(have)} altogether" + (f"; surveyed apps ask for {len(mine)}, {len(mine - have)} aren't here" if mine else "") + (f"; {len(self.out_of_it)} declarations left out (left-out.txt)" if self.out_of_it else ""))


def again(name, failed):
    if waits := sorted(needs(name) & failed):
        failed.add(name)
        print(f"{name}: left: needs {', '.join(waits)}", flush=True)
        return
    lock = (b.FACTORY / f"{name}.lock").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:  # two at once write the same files, and the compiler dies of it (signal 7, 26 December)
        print(f"{name}: waits for another run of it", flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        m = Again(name)
        before = set(b.original(m.install))
        m.compile()
        m.link()
        gone = [n for n in before - set(library.exports(m.out, b.ARCH)) if n not in b.meant_to_go(name) and not n.startswith("$ld$") and not re.search(r"C(?:Mu|Mm|Mo|N)$", n)]  # $ld$: only a linker reads those
        if gone:  # what Darling has stays, whatever else comes
            raise Stop(f"{len(gone)} names that Darling has would be gone; not laid down: " + ", ".join(sorted(gone)[:6]))
        if not os.environ.get("DRY"):
            m.lay()
        m.tell(before)
        for f in m.folder.glob(f"fitted-{b.ARCH}-*.json"):
            f.unlink()
        m.fitted.write_text(json.dumps({"source": m.source, "taken": m.taken(), "text": m.text, "out": m.out_of_it, "beside": sorted(m.beside)}))
    except Stop as e:
        failed.add(name)
        print(f"{name}: STOPPED: {e}", flush=True)
    except Exception as e:  # a pool keeps such an error to itself: the module, and all that need it, would be missing without a word
        failed.add(name)
        at = traceback.extract_tb(e.__traceback__)[-1]
        print(f"{name}: STOPPED: the tool itself: {type(e).__name__}: {e} ({Path(at.filename).name}:{at.lineno})", flush=True)


def needs(name):
    """The other kept modules that this one imports"""
    text, _ = read(name)
    return {n for n in re.findall(r"^(?:@_exported )?public import (\w+)$", text, re.M) if n != name and (WRITTEN / f"{n}.tar.xz").exists()}


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("save", "again", "check"):
        sys.exit(__doc__)
    what, args = sys.argv[1], sys.argv[2:]
    if what == "check":
        bad = 0
        for n in names(args, {f.parent.name for f in b.FACTORY.glob("*/*Written.swift")}):
            same = check(n, (b.FACTORY / n / f"{n}Written.swift").read_text())
            bad += bool(same)
            if same:
                print(n, len(same), *[x[:160] for x in same[:5]], sep="\n   ")
        sys.exit(f"{bad} modules have bodies of macOS's" if bad else None)
    if what == "save":
        with ThreadPoolExecutor(int(os.environ.get("JOBS") or 4)) as pool:
            for line in pool.map(save, names(args, {f.parent.name for f in b.FACTORY.glob("*/*Written.swift")})):
                print(line, flush=True)
        return
    todo, order = names(args, {f.name.split(".")[0] for f in WRITTEN.glob("*.tar.xz")}), []

    def visit(n, above=()):
        if n in order or n in above:
            return
        for x in sorted(needs(n) & set(todo)):
            visit(x, (*above, n))
        order.append(n)
    for n in todo:
        visit(n)
    failed, runs = set(), {}
    with ThreadPoolExecutor(int(os.environ.get("JOBS") or 1)) as pool:
        def go(n, waits):
            for w in waits:
                runs[w].result()
            again(n, failed)
        for n in order:
            runs[n] = pool.submit(go, n, [w for w in needs(n) if w in runs])
    for run in runs.values():
        run.result()
    print(f"{len(order) - len(failed)} of {len(order)} built" + (": not " + " ".join(sorted(failed)) if failed else ""))


if __name__ == "__main__":
    main()
