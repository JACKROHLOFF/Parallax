"""learned.py: what genuine macOS answered about a Swift framework (learned/MODULE.tsv, made by ask.py), as source text and rules for make.py: raw values, constants, tables over the cases of an enumeration,
and for every initializer which argument ends up in which property and what the others begin with. Rules by example: an argument counts as a property's source only if both agree in every call that was made."""
import json, re
from pathlib import Path
from ask import Asker
from face import *

here = Path(__file__).resolve().parent
WHOLE = {f"{u}Int{b}" for u in ("", "U") for b in ("", 8, 16, 32, 64)}
FLOATS = {"Double", "Float", "CGFloat", "TimeInterval", "Float32", "Float64"}


def literal(s):
    out = '"'
    for c in s:
        out += {'"': '\\"', "\\": "\\\\", "\n": "\\n", "\t": "\\t", "\r": "\\r"}.get(c) or (c if c.isprintable() else f"\\u{{{ord(c):x}}}")
    return out + '"'


class Learned:
    def __init__(self, module, face, text):
        self.module, self.asker = module, Asker(module, face)
        self.answers = {}
        for line in text.split("\n"):
            if "\t" in line:
                k, v = line.split("\t", 1)
                try:
                    self.answers[k] = json.loads(v)
                except ValueError:  # "ends", or cut off
                    pass
        self.static, self.parts, self.cases, self.new = {}, {}, {}, {}
        for k, v in self.answers.items():
            what, name = k.split(" ", 1)
            if what == "static":
                path, _, last = name.rpartition(".")
                if path in self.asker.types:
                    self.static[name] = v
                else:
                    self.parts.setdefault(path, {})[last] = v
            elif what == "of":
                path, case, prop = name.rsplit(".", 2)
                self.cases.setdefault(f"{path}.{prop}", {})[case] = v
            elif what == "new" and (m := re.match(r"(.*\))\.([^.()]+)$", name, re.S)):
                self.new.setdefault(m[1], {})[m[2]] = v
        self.named = {}  # {(type, answer): [constant]}
        for name, v in self.static.items():
            if isinstance(v, dict) and "t" in v:
                self.named.setdefault(json.dumps(v, sort_keys=True), []).append(name)

    def raw(self, path, case):
        v = self.answers.get(f"raw {path}.{case}")
        return v["s"] if isinstance(v, dict) and "s" in v else v if isinstance(v, int) and not isinstance(v, bool) else None

    def own(self, t):
        return re.sub(rf"^{self.module}\.", "", re.sub(r"<.*", "", t))

    def source(self, a, t, whole=None):
        """Swift source text of an answer as a value of type T; None if it can't be written down"""
        t = t.strip()
        if t.endswith("?"):
            t = t[1:-2] if t.startswith("(") and t.endswith(")?") else t[:-1]
            if a is None:
                return "nil"
        if a is None:
            return None
        plain = t.split(".")[-1] if re.match(r"[\w.]+$", t) else ""
        own = self.asker.types.get(self.own(t))
        if isinstance(a, bool):
            return str(a).lower() if plain == "Bool" else None
        if isinstance(a, int):
            return str(a) if own is None and plain and plain not in ("String", "Any") else None
        if isinstance(a, list):
            m = re.match(r"\[(.*)\]$", t) or re.match(r"(?:Swift\.)?(?:Set|Array)<(.*)>$", t)
            if not m or len(split(m[1], ":")) > 1 or len(a) >= 20:
                return None
            parts = [self.source(x, m[1]) for x in a]
            return None if None in parts else "[" + ", ".join(parts) + "]"
        if "f" in a:
            return {"nan": ".nan", "inf": ".infinity", "-inf": "-.infinity"}.get(a["f"]) or repr(a["f"]) if own is None and plain else None
        if "s" in a:
            return literal(a["s"]) if plain in ("String", "Substring", "StaticString") and "0x" not in a["s"] else None
        if "url" in a:
            return f"Foundation.URL(string: {literal(a['url'])})!" if plain == "URL" else None
        if "date" in a:
            return f"Foundation.Date(timeIntervalSince1970: {a['date']})" if plain == "Date" else None
        if "data" in a:
            return f"Foundation.Data(base64Encoded: {literal(a['data'])})!" if plain == "Data" else None
        if "size" in a:
            return "CoreFoundation.CGSize(width: {}, height: {})".format(*a["size"]) if plain == "CGSize" else None
        if "point" in a:
            return "CoreFoundation.CGPoint(x: {}, y: {})".format(*a["point"]) if plain == "CGPoint" else None
        if a.get("t") == "Swift.Character":
            return literal(a["d"]) if plain == "Character" else None
        if "raw" in a:
            if own is not None:
                d = own[0]
                same = [c.name for c in d.body if c.kind == "case" and self.answers.get(f"raw {self.own(t)}.{c.name.strip('`')}", self) == a["raw"]] if d.kind == "enum" else []
                if same:
                    return "." + same[0]
                raw = next((of_type(m) for m in self.asker.members[self.own(t)] if m.kind in ("var", "let") and m.name == "rawValue"), None)
            else:
                raw = "Swift.Int" if isinstance(a["raw"], int) else "Swift.String"
            inner = self.source(a["raw"], raw) if raw else None
            return f"_raw({inner})" if inner is not None and plain else None
        if "case" in a and own is not None and own[0].kind == "enum":
            c = next((c for c in own[0].body if c.kind == "case" and c.name.strip("`") == a["case"]), None)
            if c is None:
                return None
            if "of" not in a:
                return "." + c.name if "(" not in c.head else None
            m = re.match(r"case\s+`?\w+`?\s*\((.*)\)\s*$", c.head)
            kinds = split(m[1]) if m else []
            if len(kinds) != 1:
                return None
            n = find(kinds[0], [":"])
            inner = self.source(a["of"], kinds[0][n + 1:] if n >= 0 else kinds[0])
            return f".{c.name}({kinds[0][:n].split()[0] + ': ' if n >= 0 and not kinds[0].startswith('_') else ''}{inner})" if inner is not None else None
        if "d" in a and own is not None:  # a value that is one of the type's constants
            same = [n for n in self.named.get(json.dumps(a, sort_keys=True), []) if n != whole]
            return f"{self.module}.{same[0]}" if len(same) == 1 and whole is None else None
        return None

    def constant(self, name, t):
        """A static property's value: (source, None), or (None, {property: source}) of what can be seen of it"""
        if name not in self.static:
            return None, None
        if (s := self.source(self.static[name], t, name)) is not None:
            return s, None
        kinds = {m.name.strip("`"): of_type(m) for m in self.asker.readable(t, name.rpartition(".")[0])}
        return None, {p: s for p, v in self.parts.get(name, {}).items() if v is not None and p in kinds and (s := self.source(v, kinds[p])) is not None}

    def table(self, name, t):
        """A property of an enumeration without payloads: {case: source}"""
        out = {c: self.source(v, t) for c, v in self.cases.get(name, {}).items()}
        return out if out and None not in out.values() else None

    def rules(self, path, d):
        """For an initializer: {property: ("is", parameter name) or ("begins with", source)}"""
        calls = []
        s = signature(d)
        for n, whole in ((1, False), (1, True), (4, True)):
            given = []
            args = self.asker.arguments(d, n, 0, whole, given)
            if args is not None and (got := self.new.get(f"{path}({args})")):
                calls.append((got, {label.strip("`") for label, *_ in given}))
        if not calls:
            return {}
        out, by = {}, {(p.label if p.label != "_" else p.name).strip("`"): p.name for p in s.params}
        kinds = {m.name.strip("`"): of_type(m) for m in self.asker.members[path] if m.kind in ("var", "let")}
        for prop in {p for got, _ in calls for p in got if not p.startswith("<") and p != "as JSON"}:
            seen = [(got[prop], {a: got.get("<" + a) for a in labels}) for got, labels in calls if prop in got]
            if len(seen) != len(calls):
                continue
            same = [a for a in by if any(a in given for _, given in seen) and all(given[a] == v and v is not None for v, given in seen if a in given)]
            if len(same) > 1:
                same = [a for a in same if a == prop or by[a].strip("`") == prop] or ([] if isinstance(seen[0][0], bool) else same)
            if same and len({json.dumps(v) for v, _ in seen}) + (same[0] == prop) > 1 or same and len(calls) == 1 and same[0] == prop:
                out[prop] = ("is", by[same[0]])
            elif len({json.dumps(v) for v, _ in seen}) == 1 and prop in kinds and seen[0][0] is not None and (v := self.source(seen[0][0], kinds[prop])) is not None:
                out[prop] = ("begins with", v)
        return out


def learned(module, face):
    f = here / "learned" / f"{module}.tsv"
    return Learned(module, face, f.read_text()) if f.exists() else None
