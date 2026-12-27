#!/usr/bin/env python3
"""sites.py TARGET[,TARGET...] [WORD]: makes a copy of Darling's source in which every place that a repair could touch can be switched while the program runs (cz.h), and compiles it into CZ/obj/TARGET.
Kinds of site: cond (a condition or one half of && and ||), cmp (a comparison), stmt (a statement can be left out), ret (what a return gives back), num (a constant), name (an exception's name), set (what is stored in a variable),
round (floor, ceil, round), body (the start and end of a method or function: a guard, another answer, a value set at the end).
CZ/sites.tsv.d/FILE.tsv: number, kind, file, class, method, first and last byte in the original, type, text. A place that doesn't compile as changed is left as it was. Only what changed is made again. About 6 minutes on 4 processors for AppKit, Foundation,
CoreFoundation, QuartzCore, UIFoundation and Onyx2D together. In env.sh's setting; needs the Python package `clang` (its libclang reads the source): PYTHONPATH=folder of it."""
import hashlib, json, os, re, shlex, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE, TREE, WORK, T0 = Path(__file__).resolve().parent, os.environ["TREE"], os.environ["WORK"], time.time()
CZ = Path(os.environ.get("CZ", WORK + "/cz")); BARE = HERE.parent / "bare"; sys.path.insert(0, str(BARE)); sys.argv, ARGS = [sys.argv[0]], sys.argv[1:]
import cc
STRUCT = {"_NSRange": "R", "CFRange": "R", "NSRange": "R", "CGPoint": "P", "CGSize": "P", "CGRect": "E"}
VERSION = "6"
ROUND = {"floor", "ceil", "round", "rint", "nearbyint", "trunc"}


def letter(t):
    """A type in cz.m's letters, or None."""
    from clang.cindex import TypeKind as K
    t = t.get_canonical(); k = t.kind
    if k == K.ENUM: return letter(t.get_declaration().enum_type)
    if k == K.RECORD: return STRUCT.get(t.spelling.removeprefix("const ").removeprefix("struct "))
    if k in (K.OBJCOBJECTPOINTER, K.OBJCID): return "@"
    if k in (K.POINTER, K.OBJCCLASS, K.OBJCSEL): return None if t.kind == K.POINTER and t.get_pointee().get_canonical().kind in (K.FUNCTIONPROTO, K.FUNCTIONNOPROTO) else "^"
    return {K.BOOL: "B", K.CHAR_S: "c", K.SCHAR: "c", K.UCHAR: "C", K.CHAR_U: "C", K.SHORT: "s", K.USHORT: "S", K.INT: "i", K.UINT: "I", K.LONG: "q", K.LONGLONG: "q", K.ULONG: "Q", K.ULONGLONG: "Q", K.FLOAT: "f", K.DOUBLE: "d"}.get(k)


def collect(path, flags, base):
    """The sites of one file and the edits that make each switchable: (offset, order, text) to insert, (start, end, text) to replace."""
    from clang.cindex import Config, CursorKind as C, Index, TokenKind
    if not getattr(C, "lenient", None):  # kinds of attributes that these bindings are too old for
        known = C.from_id.__func__
        C.from_id = classmethod(lambda cls, id: known(cls, id) if id < len(cls._kinds) and cls._kinds[id] is not None else C.UNEXPOSED_ATTR); C.lenient = True
    lib = os.path.join(os.path.dirname(sys.modules["clang.cindex"].__file__), "native"); Config.set_library_path(lib if os.path.isdir(lib) else "/usr/lib/llvm-18/lib") if not Config.loaded else None
    if not os.path.isdir(lib) and not Config.loaded: Config.set_library_file("/usr/lib/llvm-18/lib/libclang.so.1")
    raw = open(path, "rb").read(); unit = Index.create().parse(path, args=flags, options=1); plus = path.endswith((".mm", ".cpp", ".cc")); sites, state = [], {"class": "", "method": "", "kind": None, "type": ""}
    EXPR = {C.CALL_EXPR, C.OBJC_MESSAGE_EXPR, C.BINARY_OPERATOR, C.COMPOUND_ASSIGNMENT_OPERATOR, C.UNARY_OPERATOR}

    macros = {(c.extent.start.offset, c.extent.end.offset) for c in unit.cursor.get_children() if c.kind == C.MACRO_INSTANTIATION and c.location.file and c.location.file.name == path}

    def span(c):
        """First and last byte in this very file, only where nothing comes out of a macro in part."""
        a, b = c.extent.start, c.extent.end
        if a.file is None or a.file.name != path or b.file is None or b.file.name != path: return None
        return a.offset, b.offset

    def whole(s):
        """Balanced brackets: a piece of a macro would not be."""
        t = raw[s[0]:s[1]]; return s[0] < s[1] and all(t.count(x) == t.count(y) for x, y in (b"()", b"[]", b"{}")) if False else s[0] < s[1] and t.count(b"(") == t.count(b")") and t.count(b"[") == t.count(b"]") and t.count(b"{") == t.count(b"}")

    def site(kind, s, type_="", edits=(), **more):
        n = base + 1 + len(sites); sites.append({"id": n, "kind": kind, "class": state["class"], "method": state["method"], "start": s[0], "end": s[1], "type": type_, "edits": [tuple(x.replace("#", str(n)) if isinstance(x, str) else x for x in e) for e in edits], **more})

    def inside(c, parent, depth, bare):
        """bare: this is a statement of its own"""
        s, k = span(c), c.kind; kids = list(c.get_children())
        if s in macros and raw[s[0]:s[1]] not in (b"YES", b"NO"): return  # what a macro stands for is written elsewhere: it can be switched as a whole (by what is around it), not in part
        if s and whole(s) and state["method"]:
            text = raw[s[0]:s[1]]
            around = lambda a, b: [(s[0], depth, a, "open"), (s[1], -depth, b, "close")]
            if bare and k in EXPR and not re.match(rb"\s*(self|_self)\s*=", text) and b"va_" not in text[:12]:
                if k != C.UNARY_OPERATOR or re.search(rb"\+\+|--", text): site("stmt", s, "", around("(cz_v(#)?(void)0:(void)(", "))"))
            if k in (C.IF_STMT, C.WHILE_STMT, C.CONDITIONAL_OPERATOR) and kids and (t := span(kids[0])) and whole(t) and not re.search(rb"self\s*=[^=]", raw[t[0]:t[1]]) and kids[0].kind != C.DECL_STMT:
                site("cond", t, "loop" if k == C.WHILE_STMT else "", [(t[0], depth + .5, "cz_b(#,!!(", "open"), (t[1], -depth - .5, "))", "close")])
            if k == C.BINARY_OPERATOR and len(kids) == 2 and (p := span(kids[0])) and (q := span(kids[1])) and p[1] <= q[0]:
                op = raw[p[1]:q[0]]; mark = re.sub(rb"/\*.*?\*/|//[^\n]*", b"", op, flags=re.S).strip().strip(b"()").strip().decode("latin1")
                if mark in ("&&", "||"):
                    for t in (p, q):
                        if whole(t) and not re.search(rb"self\s*=[^=]", raw[t[0]:t[1]]): site("cond", t, mark, [(t[0], depth + .5, "cz_b(#,!!(", "open"), (t[1], -depth - .5, "))", "close")])
                elif mark in ("<", "<=", ">", ">=", "==", "!=") and op.strip() == mark.encode() and whole(p) and whole(q) and letter(kids[0].type) in tuple("csiqCSIQfd") and letter(kids[1].type) in tuple("csiqCSIQfd"):
                    at = p[1] + op.index(mark.encode())
                    site("cmp", s, mark, [(s[0], depth + .2, "CZC(#,(", "open"), (at, at + len(mark), f"),{mark},(", "swap"), (s[1], -depth - .2, "))", "close")])
                elif mark == "=" and whole(q) and (y := letter(kids[0].type)) and y != "^" and not re.search(rb"\bself\b", raw[p[0]:p[1]].split(b"->")[0]) and not text.startswith(b"self"):
                    T = f"__typeof__({raw[p[0]:p[1]].decode('utf8', 'replace')})" if whole(p) and b"\n" not in raw[p[0]:p[1]] and b"++" not in raw[p[0]:p[1]] and b"[" not in raw[p[0]:p[1]] else None
                    if T: site("set", q, y, [(q[0], depth + .3, f"CZR(#,'{y}',{T},", "open"), (q[1], -depth - .3, ")", "close")], left=raw[p[0]:p[1]].decode("utf8", "replace"))
            if k == C.RETURN_STMT and kids and state["type"] and state["kind"] and (t := span(kids[0])) and whole(t):
                site("ret", t, state["kind"], [(t[0], depth + .5, f"CZR(#,'{state['kind']}',{state['type']},", "open"), (t[1], -depth - .5, ")", "close")])
            if k in (C.INTEGER_LITERAL, C.FLOATING_LITERAL) and re.fullmatch(rb"[\d.][\w.]*", text) and (y := letter(c.type)) and y in "iIqQfd": site("num", s, y, around(f"((__typeof__({text.decode()}))cz_{'d' if y in 'fd' else 'i'}(#,", "))"))
            if k == C.OBJC_BOOLEAN_LITERAL_EXPR if hasattr(C, "OBJC_BOOLEAN_LITERAL_EXPR") else False: pass
            if text in (b"YES", b"NO") and k != C.PARM_DECL: site("num", s, "B", around("((BOOL)cz_i(#,", "))")); return
            if k == C.DECL_REF_EXPR and c.referenced is not None:
                if c.referenced.kind == C.ENUM_CONSTANT_DECL and re.fullmatch(rb"\w+", text) and not plus: site("num", s, "enum", left=",".join(f"{x.spelling}={x.enum_value}" for x in c.referenced.semantic_parent.get_children() if x.kind == C.ENUM_CONSTANT_DECL)[:1500], edits=around(f"((__typeof__({text.decode()}))cz_i(#,", "))"))
                elif re.fullmatch(rb"NS\w+Exception", text): site("name", s, "@", around("((__typeof__(" + text.decode() + "))cz_object(#,", "))"))
            if k == C.CALL_EXPR and c.spelling in ROUND and len(kids) == 2 and re.match(rb"\w+\s*\(", text):
                site("round", s, c.spelling, [(s[0], s[0] + text.index(b"(") + 1, f"cz_f(#,{c.spelling},", "swap")])
        outer = state["kind"]
        if k == C.BLOCK_EXPR: state["kind"] = None  # a return in here is the block's
        for i, x in enumerate(kids):
            if k == C.CASE_STMT and i == 0: continue  # a constant by the language
            if k == C.DECL_STMT and x.storage_class.name == "STATIC": continue
            if k == C.VAR_DECL and x.type.kind.name == "CONSTANTARRAY" and x.kind == C.INTEGER_LITERAL: continue
            if k == C.VAR_DECL and (re.search(r"\[", c.type.spelling) and i < len(kids) - 1): continue
            if x.kind in (C.OBJC_STRING_LITERAL, C.STRING_LITERAL, C.ASM_STMT): continue
            inside(x, c, depth + 1, k == C.COMPOUND_STMT or k == C.IF_STMT and i > 0 or k in (C.WHILE_STMT, C.FOR_STMT, C.DO_STMT) and i == len(kids) - 1 and k != C.DO_STMT or k in (C.CASE_STMT, C.DEFAULT_STMT) and i == len(kids) - 1)
        state["kind"] = outer

    def body(c):
        block = next((x for x in c.get_children() if x.kind == C.COMPOUND_STMT), None)
        if block is None or not (s := span(block)) or raw[s[0]:s[0] + 1] != b"{" or not whole(s): return
        T = c.result_type; y = letter(T); void = T.get_canonical().kind.name == "VOID"; written = T.spelling
        head = raw[(span(c) or (s[0], 0))[0]:s[0]].decode("utf8", "replace")
        method = c.kind in (C.OBJC_INSTANCE_METHOD_DECL, C.OBJC_CLASS_METHOD_DECL)
        if method and (m := re.match(r"\s*[-+]\s*\(((?:[^()]|\([^()]*\))*)\)", head)): written = m[1].replace("oneway", "").replace("instancetype", "id")
        if re.search(r"\^|\(\*|__nonnull|nullable", written) and "nullable" not in written: y = None
        written = re.sub(r"\b(nullable|nonnull|inout|in|out|bycopy|byref)\b", "", written).strip()
        state.update(method=("-" if c.kind == C.OBJC_INSTANCE_METHOD_DECL else "+") + c.spelling if method else c.spelling, kind=y, type=written if y else ""); own = [x for x in c.get_children() if x.kind == C.PARM_DECL]; kinds = [letter(x.type) or "?" for x in own]
        if (y or void) and len(own) < 9 and all(x.spelling for x in own) and not c.type.kind.name == "FUNCTIONNOPROTO" and "..." not in head and "static inline" not in head and "goto" not in raw[s[0]:s[1]].decode("latin1"):
            names = ",".join(f"(void*)&{x.spelling}" for x in own) or "0"; me = "(void*)&self" if method else "0"
            t = f" void*cz_a[]={{{names}}};__attribute__((cleanup(cz_leave))) struct cz_frame cz_f={{#,{len(own)},\"{y or 'v'}{''.join(kinds)}\",cz_a,{me}}};"
            t += "if(cz_v(#)&&cz_enter(&cz_f,(void*)0))return;" if void else f"if(cz_v(#)){{{written} cz_r;if(cz_enter(&cz_f,&cz_r))return cz_r;}}"
            site("body", (s[0], s[1]), (y or "v") + "".join(kinds), [(s[0] + 1, 1e9, t, "open")], names=" ".join(x.spelling for x in own))
        for x in block.get_children(): inside(x, block, 1, True)
        state.update(method="", kind=None, type="")

    def top(c):
        for x in c.get_children():
            if x.location.file is None or x.location.file.name != path: continue
            if x.kind in (C.OBJC_IMPLEMENTATION_DECL, C.OBJC_CATEGORY_IMPL_DECL):
                name = x.spelling
                if x.kind == C.OBJC_CATEGORY_IMPL_DECL: name = next((y.spelling for y in x.get_children() if y.kind == C.OBJC_CLASS_REF), name)
                state["class"] = name; top(x); state["class"] = ""
            elif x.kind in (C.OBJC_INSTANCE_METHOD_DECL, C.OBJC_CLASS_METHOD_DECL, C.FUNCTION_DECL) and x.is_definition(): body(x)
            elif x.kind in (C.LINKAGE_SPEC, C.NAMESPACE, C.UNEXPOSED_DECL): top(x)
    top(unit.cursor); return raw, sites


def write(raw, sites):
    """The changed text. Places that lie inside each other nest: what opens later closes earlier."""
    marks, taken = [], []
    for s in sites:
        for e in s["edits"]:
            if e[3] == "swap": marks.append((e[0], 1, 0, e[1], e[2]))
            elif e[3] == "open": marks.append((e[0], 0, e[1], e[0], e[2]))
            else: marks.append((e[0], -1, e[1], e[0], e[2]))
    out, at = [], 0
    for a, _, _, b, text in sorted(marks, key=lambda m: m[:3]):
        if a < at: return None
        out += [raw[at:a], text.encode()]; at = b
    return b"".join(out + [raw[at:]])


def job(j):
    number, target, source, command, folder = j
    sys.setrecursionlimit(20000); base = number << 14; rel = os.path.relpath(source, TREE + "/src"); name = re.sub(r"\W", "_", rel).strip("_"); out = CZ / "obj" / target / (name + ".o"); table = CZ / "sites.tsv.d" / (name + ".tsv")
    key = hashlib.md5((command.replace(TREE, "@TREE@").replace(WORK, "@WORK@").replace(str(BARE), "@BARE@") + str(number) + open(HERE / "cz.h").read() + VERSION).encode() + open(source, "rb").read()).hexdigest(); keep = CZ / "obj" / target / (name + ".key")
    if os.environ.get("REKEY") and keep.exists() and out.exists(): keep.write_text(key)  # the copy is known to be this source's
    if keep.exists() and keep.read_text() == key and out.exists(): return rel, "same", 0
    out.parent.mkdir(parents=True, exist_ok=True); table.parent.mkdir(parents=True, exist_ok=True); own = f"{WORK}/obj/{target}/{name}.o"; plain = lambda why: (out.unlink(missing_ok=True), os.link(own, out) if os.path.exists(own) else None, table.write_text(""), keep.write_text(key), (rel, why, 0))[-1]
    if source.endswith((".S", ".s")): return plain("assembler")
    behind = " ".join(f"-idirafter {d}" for d in cc.BEHIND); words = shlex.split(re.sub(r" -o \S+ -c ", f" {behind} -c ", command)); flags = [w for w in words[1:] if w not in ("-c", source, "-g")]; os.makedirs(folder, exist_ok=True); os.chdir(folder)
    try: raw, sites = collect(source, flags + ["-w"], base)
    except Exception as e: return plain(f"not read: {type(e).__name__} {str(e)[:80]}")
    if only := os.environ.get("ONLY_SITES"): a, b = map(int, only.split("-")); sites = sites[a:b]  # to find a place that changes what the program does with nothing switched on
    copy = CZ / "src" / rel; copy.parent.mkdir(parents=True, exist_ok=True); sites = sites[:(1 << 14) - 2]
    flags = [w for w in flags if not w.startswith("-O")] + ["-O1", "-g0", "-w", "-femit-dwarf-unwind=always", "-include", str(HERE / "cz.h"), f"-iquote{os.path.dirname(source)}"]
    for round_ in range(12):
        text = write(raw, sites)
        if text is None: return plain("places overlap")
        copy.write_bytes(text); r = subprocess.run(["clang", *flags, "-ferror-limit=400", "-o", str(out) + ".new", "-c", str(copy)], capture_output=True, text=True, errors="replace")
        if not r.returncode: break
        bad = set(); starts = [0]
        for l in text.split(b"\n"): starts.append(starts[-1] + len(l) + 1)
        for m in re.finditer(re.escape(str(copy)) + r":(\d+):(\d+): (?:fatal )?error", r.stderr): bad.add(int(m[1]))
        # the sites whose numbers stand in a line with an error; each round takes them out
        gone = set(int(n) for l in bad for n in re.findall(rb"(?:cz_\w\(|CZ[RC]\(|cz_f=\{|cz_object\()(\d+)", text[starts[l - 1]:starts[l]])); before = len(sites); sites = [s for s in sites if s["id"] not in gone]
        if len(sites) == before: return plain("doesn't compile: " + next((l for l in r.stderr.splitlines() if "error" in l), "?")[-160:])
    else: return plain("too many rounds")
    os.replace(str(out) + ".new", out); keep.write_text(key)
    with open(table, "w") as f:
        for s in sites: f.write("\t".join([str(s["id"]), s["kind"], rel, s["class"], s["method"], str(s["start"]), str(s["end"]), s["type"], s.get("left", s.get("names", "")).replace("\t", " ").replace("\n", " "), re.sub(rb"\s+", b" ", raw[s["start"]:s["end"]][:200]).decode("utf8", "replace")]) + "\n")
    return rel, "made", len(sites)


if __name__ == "__main__":
    known = cc.index(); word = ARGS[1] if len(ARGS) > 1 else ""; numbers = CZ / "files.json"; CZ.mkdir(exist_ok=True); given = json.loads(numbers.read_text()) if numbers.exists() else {}
    jobs = []
    for t in ARGS[0].split(","):
        for source, command, folder in known[t]:
            if word and word not in source: continue
            jobs.append((given.setdefault(os.path.relpath(source, TREE), len(given) + 1), t, source, command, folder))
    numbers.write_text(json.dumps(given)); import clang.cindex
    count = {}; total = 0
    with ProcessPoolExecutor(int(os.environ.get("JOBS", os.cpu_count()))) as pool:
        for rel, how, n in pool.map(job, jobs, chunksize=1):
            total += n; h = how.split(":")[0]; count[h] = count.get(h, 0) + 1
            if h not in ("made", "same", "assembler"): print("  ", rel, how, flush=True)
    print(f"{len(jobs)} files: {count}, {total} sites, {time.time() - T0:.0f} s")
