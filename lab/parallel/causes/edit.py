"""edit.py: a switch that helped (site, how, argument) written as a change of Darling's source, the way a person would write it. render() gives (start, end, new text) for the original file, or None where no clean change exists."""
import re

CODE = re.compile(rb'//[^\n]*|/\*.*?\*/|@?"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'', re.S)


def blank(raw):
    """The same text with comments and strings as spaces, so that brackets can be counted."""
    return CODE.sub(lambda m: re.sub(rb"[^\n]", b" ", m[0]), raw)


def close(t, i):
    """The place behind the bracket that closes the one at i."""
    pair = {b"(": b")", b"[": b"]", b"{": b"}"}; o = t[i:i + 1]; c, n = pair[o], 0
    for k in range(i, len(t)):
        x = t[k:k + 1]
        if x == o: n += 1
        elif x == c:
            n -= 1
            if not n: return k + 1
    return None


def statement(t, i):
    """First and last byte of the statement that begins at or after i."""
    while t[i:i + 1].isspace(): i += 1
    if t[i:i + 1] == b"{": return i, close(t, i)
    if m := re.match(rb"(if|while|for|switch)\s*\(", t[i:]):
        e = close(t, i + m.end() - 1); _, e = statement(t, e)
        if m[1] == b"if" and (x := re.match(rb"\s*else\b", t[e:])): _, e = statement(t, e + x.end())
        return i, e
    k = i
    while k < len(t):
        x = t[k:k + 1]
        if x in b"([{": k = close(t, k); continue
        if x == b";": return i, k + 1
        if x == b"}": return None
        k += 1


def line(raw, a, b):
    """Widened to whole lines where nothing else stands on them."""
    s = raw.rfind(b"\n", 0, a) + 1; e = raw.find(b"\n", b); e = len(raw) if e < 0 else e + 1
    return (s, e) if not raw[s:a].strip() and not raw[b:e].strip() else (a, b)


def indent(raw, a): s = raw.rfind(b"\n", 0, a) + 1; return re.match(rb"[ \t]*", raw[s:])[0].decode()


def unwrap(raw, a, b, by):
    """Takes { and } off a block and moves its lines to the left."""
    body = raw[a:b]
    if body[:1] == b"{":
        if re.search(rb"^\s*(?:const\s+|static\s+)?\w+\s*\*?\s+\*?\w+\s*=", body[1:], re.M): return body.decode("utf8", "surrogateescape")  # it has variables of its own
        body = body[1:-1].strip(b"\n"); lines = body.rstrip().split(b"\n"); own = min((len(l) - len(l.lstrip()) for l in lines if l.strip()), default=0)
        return "\n".join((by + l[own:].decode("utf8", "surrogateescape")) if l.strip() else "" for l in lines).lstrip()
    return body.decode("utf8", "surrogateescape")


def guard(arg, names, types, raising):
    """A guard at the start of a method as source: "if a0 < 0 raise NSRangeException" -> if (index < 0) ..."""
    def term(t):
        if m := re.fullmatch(r"a(\d)(?:\.(\d|m))?", t):
            n = int(m[1]); k = types[1 + n]; x = names[n]
            if m[2] is None: return x
            if m[2] == "m": return f"NSMaxRange({x})"
            return x + {"R": (".location", ".length"), "P": (".x", ".y"), "E": (".origin.x", ".origin.y", ".size.width", ".size.height")}[k][int(m[2])]
        if m := re.fullmatch(r"\.(\w+)", t): return f"[self {m[1]}]"
        return t
    m = re.fullmatch(r"(?:if (.*?) )?(ret|raise)(?: (.*))?", arg)
    if not m: return None
    conditions = []
    for c in (m[1] or "").split(" and ") if m[1] else []:
        a, op, b = c.split(); x, y = term(a), term(b)
        if types[1 + int(a[1])] == "@" and b == "0": conditions.append(f"{x} {op} nil"); continue
        if types[1 + int(a[1])] in "iqsc" and b.startswith(".") and op in (">=", ">"): x = f"{x}"; y = f"(NSInteger){y}"
        conditions.append(f"{x} {op} {y}")
    return conditions, m[2], m[3]


def literal(v, k):
    """A value of kind k as source text."""
    if k == "@":
        if v == "nil": return "nil"
        if v.startswith("s:"): return '@"' + v[2:].replace("\\", "\\\\").replace('"', '\\"') + '"'
        return {"array": "[NSArray array]", "set": "[NSSet set]", "dictionary": "[NSDictionary dictionary]"}.get(v)
    p = v.split()
    if k == "B" or k == "c" and v in ("0", "1"): return {"0": "NO", "1": "YES"}.get(v)
    if k == "R": return f"NSMakeRange({'NSNotFound' if p[0] == '9223372036854775807' else p[0]}, {p[1]})"
    if k == "P": return None if len(p) != 2 else f"CGSizeMake({p[0]}, {p[1]})"
    if k == "E": return f"CGRectMake({', '.join(p)})"
    if k in "iIqQsSC" and re.fullmatch(r"-?\d+", v): return "NSNotFound" if v == "9223372036854775807" else v
    if k in "fd" and re.fullmatch(r"-?[\d.]+(e-?\d+)?", v): return v
    return None


def render(raw, site, how, arg):
    kind, file, cls, method, a, b, type_, left, _ = site; t = blank(raw); old = raw[a:b]
    if kind == "stmt":
        e = re.match(rb"\s*;", t[b:])
        if not e: return None
        before = t[:a].rstrip()
        if before.endswith((b")", b"else")): return [(a, b + e.end(), "{\n" + indent(raw, a) + "}")] if False else None
        s, z = line(raw, a, b + e.end()); return [(s, z, "")]
    if kind == "name": return [(a, b, arg.removeprefix("s:"))]
    if kind == "num":
        if type_ == "B": return [(a, b, "YES" if arg != "0" else "NO")]
        if type_ == "enum":
            names = dict(x.split("=") for x in left.split(",") if "=" in x); by = {v: n for n, v in reversed(names.items())}
            return [(a, b, by[arg])] if arg in by else None
        return [(a, b, arg + ("." if False else ""))] if re.fullmatch(r"-?[\d.]+", arg) and (type_ in "fd" or "." not in arg) else None
    if kind == "round": return [(a, a + t[a:b].index(b"("), "")] if how == 1 else [(a, a + t[a:b].index(b"("), {2: "floor", 3: "ceil", 4: "round"}[how])]
    if kind == "cmp":
        depth = 0; ops = []
        for m in re.finditer(rb"[(\[{]|[)\]}]|->|<<|>>|<=|>=|==|!=|<|>", t[a:b]):
            if m[0] in b"([{": depth += 1
            elif m[0] in b")]}": depth -= 1
            elif not depth and m[0].decode() == type_: ops.append(m)
        return [(a + ops[0].start(), a + ops[0].end(), {1: "<", 2: "<=", 3: ">", 4: ">=", 5: "==", 6: "!="}[how])] if len(ops) == 1 else None
    if kind == "cond":
        yes = how == 1
        if type_ in ("&&", "||"):
            if yes != (type_ == "&&"): return None  # it decides the whole condition: that is tried at the if itself
            if m := re.match(rb"\s*" + re.escape(type_.encode()) + rb"\s*", t[b:]): return [(a, b + m.end(), "")]
            if m := re.search(rb"\s*" + re.escape(type_.encode()) + rb"\s*$", t[:a]): return [(m.start(), b, "")]
            return None
        if m := re.search(rb"\b(if|while)\s*\(\s*$", t[:a]):
            start = m.start(); head = close(t, start + t[start:].index(b"("))
            if not head: return None
            s = statement(t, head)
            if not s: return None
            other = re.match(rb"\s*else\b", t[s[1]:]); o = statement(t, s[1] + other.end()) if other else None; by = indent(raw, start); after = bool(re.search(rb"\belse\s*$", t[:start]))
            if m[1] == b"while": return None if yes else [(*line(raw, start, s[1]), "")]
            if yes: return [(start, (o or s)[1], unwrap(raw, *s, by) if not after else raw[s[0]:s[1]].decode("utf8", "surrogateescape"))]
            if o: return [(start, o[1], unwrap(raw, *o, by) if not after else raw[o[0]:o[1]].decode("utf8", "surrogateescape"))]
            if after: e = re.search(rb"\s*\belse\s*$", t[:start]); return [(e.start(), s[1], "")]
            return [(*line(raw, start, s[1]), "")]
        if m := re.match(rb"\s*\)*\s*\?", t[b:]):  # a ? b : c
            k = b + m.end(); n = 0; first = k
            while k < len(t):
                x = t[k:k + 1]
                if x in b"([{": k = close(t, k); continue
                if x == b"?": n += 1
                elif x == b":":
                    if not n: break
                    n -= 1
                elif x in b";)]}": return None
                k += 1
            z = k + 1
            while z < len(t) and t[z:z + 1] not in (b";", b",", b")", b"]", b"}", b":"): z = close(t, z) if t[z:z + 1] in (b"(", b"[", b"{") else z + 1
            return [(a, z, (raw[first:k] if yes else raw[k + 1:z]).strip().decode("utf8", "surrogateescape"))]
        return None
    if kind in ("ret", "set") and arg.startswith("~"):
        w, _, v = arg[1:].partition(" "); x = old.decode("utf8", "surrogateescape"); simple = re.fullmatch(r"[\w.>\-]+|\[[^\[\]]*\]", x); X = x if simple else f"({x})"
        if w in ("or",): v = literal(v, "@"); return [(a, b, f"{X} ?: {v}")] if v else None
        if w == "nil": return [(a, b, f"[{X} count] != 0 ? {X} : nil")] if simple else None
        if w == "copy": return [(a, b, f"[[{x} copy] autorelease]")] if kind == "ret" else [(a, b, f"[{x} copy]")]
        if w in ("floor", "ceil", "round"): return [(a, b, f"{w}({x})")]
        if w == "not": return [(a, b, x[1:] if x.startswith("!") and simple else f"!{X}")]
        if w == "neg": return [(a, b, f"-{X}")]
        if w == "add" and re.fullmatch(r"-?[\d.]+", v): return [(a, b, f"{x} {'-' if v[0] == '-' else '+'} {v.lstrip('-')}")] if type_ not in "RPE" else None
        if w in ("max", "min") and re.fullmatch(r"-?[\d.]+", v): return [(a, b, f"{'MAX' if w == 'max' else 'MIN'}({x}, {v})")] if type_ not in "RPE" else None
        return None
    if kind in ("ret", "set"):
        v = literal(arg, type_); return [(a, b, v)] if v is not None and v.encode() != old else None
    if kind == "body":
        by = indent(raw, a) + "    "; names = left.split()
        if arg.startswith("post "):
            m = re.fullmatch(r"post (\w+) (.*)", arg); v = m[2]; k = "@" if v.startswith(("s:", "array", "set", "dict")) or v == "nil" else "d"
            if re.fullmatch(r"a\d", v): v = names[int(v[1])]
            else: v = literal(v, k) if " " not in v else None
            return None if v is None else [("end", "", f"[self set{m[1][0].upper()}{m[1][1:]}: {v}];")]
        g = guard(arg, names, type_, False)
        if not g or not g[0]: return None
        conditions, act, what = g
        if act == "raise": do = f"[NSException raise: {what} format: @\"{'%c[%s %s]' % (method[0], cls, method[1:]) if method[:1] in '+-' else method}: {names[int(re.search(r'a(\d)', arg)[1])]} is out of range\"];"
        elif type_[0] == "v": do = "return;"
        else:
            v = literal(what or "0", type_[0]); do = f"return {v};" if v else None
        return None if do is None else [(a + 1, a + 1, f"\n{by}if ({' || '.join(conditions) if len(conditions) == 1 else ' && '.join(conditions)})\n{by}    {do}\n")]
    return None


def apply(raw, edits):
    """The new text; edits are (start, end, text). "end" edits aren't placed by this."""
    out, at = [], 0
    for a, b, text in sorted(edits):
        if a < at: return None
        out += [raw[at:a], text.encode("utf8", "surrogateescape")]; at = b
    return b"".join(out + [raw[at:]])
