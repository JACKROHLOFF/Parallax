#!/usr/bin/env python3
"""wide.py OPENBLAS OUT.c [EXPORTS]: LAPACK's and BLAS's Fortran names with 64-bit integers ("dgesv$NEWLAPACK$ILP64"), carried out by an engine whose integers have 32 bits.

NumPy's own builds for macOS 14 ask for 35 of these names, so every Python app that brings NumPy does. Fortran hands every number over by address, so a bridge has to know for each integer whether the routine reads it, writes it, and how many there are. LAPACK's sources say so in one form ("\\param[out] IPIV", "IPIV is INTEGER array, dimension (min(M,N))"); this tool reads that and writes the bridges. A routine whose text it can't read is left out and named.
 * a number that doesn't fit into 32 bits ends the program with a message, as factory/engines/bind.py's bridges do;
 * arrays go through a copy, and only what the engine changed is written back: a caller may give a shorter array, or none, where the routine wouldn't touch it (a question for the size of the workspace).
 * LOGICAL has the width of INTEGER. GUESS: Accelerate does the same.
OPENBLAS is a checkout of OpenBLAS with lapack-netlib. EXPORTS: a list of names that the engine has (nm -D); others are left out."""
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "factory/engines"))
import bind  # the head of the generated file: how the engine is opened

# Where the text names no size that the arguments give. xGELSD: LIWORK >= 3*MINMN*NLVL + 11*MINMN, and NLVL is at most 32 for any 32-bit size.
SIZES = {("gelsd", "IWORK"): "107*MIN(M,N)"}
HELPERS = '''
static inline int fit(const long *number)
{
    if (!number) return 0;
    if (*number < INT_MIN || *number > INT_MAX) {
        fprintf(stderr, "@AREA@: %ld is more than %s takes\\\\n", *number, "@ENGINE@");
        abort();
    }
    return (int)*number;
}

// An array for the engine. What the routine reads is copied; elsewhere stands a number that it hardly writes itself.
#define UNTOUCHED 0x5AA5C33C
static int *narrowed(const long *from, long count, int reads)
{
    if (count < 1) count = 1;
    int *to = malloc((size_t)(count + 16) * sizeof(int));  // some room, should a description be short by one
    if (!to) abort();
    for (long i = 0; i < count; i++)
        to[i] = !reads || !from ? UNTOUCHED : from[i] > INT_MAX ? INT_MAX : from[i] < INT_MIN ? INT_MIN : (int)from[i];
    return to;
}

static void widened(long *to, int *from, long count, int reads)
{
    if (count < 1) count = 1;
    for (long i = 0; to && i < count; i++) {
        if (from[i] != (reads ? (int)to[i] : UNTOUCHED)) to[i] = from[i];
    }
    free(from);
}
#define MAX(A, B) ((long)(A) > (long)(B) ? (long)(A) : (long)(B))
#define MIN(A, B) ((long)(A) < (long)(B) ? (long)(A) : (long)(B))
'''


def balanced(s):
    depth = 0
    for i, c in enumerate(s):
        depth += (c == "(") - (c == ")")
        if not depth: return s[1:i]


def commas(s):
    out, depth, last = [], 0, 0
    for i, c in enumerate(s):
        depth += (c == "(") - (c == ")")
        if c == "," and not depth: out.append(s[last:i]); last = i + 1
    return [x.strip() for x in out + [s[last:]]]


def routine(text, name):
    """(result, [argument], {argument: type}, {argument: (reads, writes)}, {array: size}) or the reason why not"""
    code = "\n".join(l for l in text.split("\n") if l[:1] not in ("*", "C", "c", "!"))
    code = re.sub(r"\n     [^ \n]", " ", code)
    head = re.search(r"^ +(?:RECURSIVE +)?(?:(SUBROUTINE)|((?:INTEGER|LOGICAL|REAL|DOUBLE PRECISION|COMPLEX\*16|COMPLEX)) +FUNCTION) +" + name.upper() + r" *\(([^)]*)\)", code, re.M)
    if not head: return "no head"
    args, kinds, arrays = [a.strip() for a in head[3].split(",") if a.strip()], {}, set()
    if re.search(r"^ +EXTERNAL +.*\b(" + "|".join(args or ["-"]) + r")\b", code, re.M): return "takes a function"
    for m in re.finditer(r"^ +(CHARACTER(?:\*\( *\* *\))?(?:\*\d)?|INTEGER|LOGICAL|REAL|DOUBLE PRECISION|COMPLEX\*16|COMPLEX) +([^\n]*)", code[head.end():], re.M):
        for item in commas(m[2]):
            n = re.match(r"\w+", item)
            if n and n[0] in args and n[0] not in kinds:
                kinds[n[0]] = m[1]
                if "(" in item: arrays.add(n[0])
    if set(args) - set(kinds): return f"no type for {', '.join(sorted(set(args) - set(kinds)))}"
    if any("*(" in k for k in kinds.values()): return "takes text"
    said = {}
    for m in re.finditer(r"\\param\[(in|out|in,out|in, out|inout)\] (\w+)[^\n]*\n(.*?)(?=\\param|\\verbatim\s*\n\*>\s*Authors|\*> *Authors:|\\ingroup|$(?![\s\S]))", text, re.S): said[m[2].upper()] = (m[1], " ".join(re.sub(r"^\*>", "", l).strip() for l in m[3].split("\n")))
    ways, sizes, numbers = {}, {}, {a for a in args if kinds[a] in ("INTEGER", "LOGICAL") and a not in arrays}
    for a in args:
        if kinds[a] not in ("INTEGER", "LOGICAL"): continue
        if a not in said: return f"nothing said about {a}"
        ways[a] = ("in" in said[a][0], "out" in said[a][0])
        if a not in arrays: continue
        own = SIZES.get((name[1:], a))
        if not own:
            m = re.search(r"array,? *(?:of )?(?:dimension|DIMENSION|length)[^(]*(?=\()", said[a][1])
            inside = m and balanced(said[a][1][m.end():])
            if not inside: return f"no size for {a}"
            own = "*".join(f"({x})" for x in commas(inside))
        own = re.sub(r"(?<=\d) *(?=[A-Za-z(])", "*", own.upper().replace(" ", ""))
        if not re.fullmatch(r"[\w+*/(),-]+", own) or set(re.findall(r"[A-Z]\w*", own)) - numbers - {"MAX", "MIN"}: return f"a size that isn't in the arguments: {a}({own})"
        # MAX and MIN with more than two
        while m := re.search(r"\b(MAX|MIN)(?=\()", own):
            inner = balanced(own[m.end():]); parts = commas(inner); built = parts[-1]
            for p in reversed(parts[:-1]): built = f"{m[1].lower()}@({p},{built})"
            own = own[:m.start()] + (built if len(parts) > 1 else f"({inner})") + own[m.end() + len(inner) + 2:]
        sizes[a] = own.replace("max@", "MAX").replace("min@", "MIN")
    for a in sizes:  # a size that the routine itself finds (how many eigenvalues) is at most N
        for n in set(re.findall(r"[A-Z]\w*", sizes[a])) - {"MAX", "MIN"}:
            if not ways[n][0]:
                if "N" not in numbers: return f"a size known only afterwards: {a}({sizes[a]})"
                sizes[a] = re.sub(rf"\b{n}\b", "N", sizes[a])
    return head[2] or "", args, kinds, ways, sizes


def bridge(name, found):
    result, args, kinds, ways, sizes = found
    c = {"": "void", "INTEGER": "long", "LOGICAL": "long", "REAL": "float", "DOUBLE PRECISION": "double"}.get(result, "void")
    whole = {"COMPLEX": "float _Complex", "COMPLEX*16": "double _Complex"}.get(result)
    engine = whole or {"long": "int"}.get(c, c)
    params = ([f"{whole} *back"] if whole else []) + [("char *" if kinds[a].startswith("CHAR") else "long *" if a in ways else "void *") + a for a in args]
    types = ["char *" if kinds[a].startswith("CHAR") else "int *" if a in ways else "void *" for a in args]
    chars = sum(t == "char *" for t in types)
    lines = [f"static __attribute__((used)) {c} wide_{name}({', '.join(params) or 'void'})", "{", f"    ENGINE({engine} (*engine)({', '.join(types + ['size_t'] * chars) or 'void'}), \"{name}_\");"]
    single = [a for a in args if a in ways and a not in sizes]
    if single: lines.append("    int " + ", ".join(f"n{a} = fit({a})" if ways[a][0] else f"n{a} = 0" for a in single) + ";")
    for a, size in sizes.items():
        size = re.sub(r"[A-Z]\w*", lambda m: m[0] if m[0] in ("MAX", "MIN") else f"(long)n{m[0]}", size)
        lines.append(f"    long c{a} = {size}; int *n{a} = narrowed({a}, c{a}, {int(ways[a][0])});")
    call = f"engine({', '.join([('n' + a if a in sizes else '&n' + a) if a in ways else a for a in args] + ['1'] * chars)});"
    lines.append(f"    {'*back = ' if whole else f'{c} result = ' if c != 'void' else ''}{call}")
    for a in single:
        if ways[a][1]: lines.append(f"    if ({a}) *{a} = n{a};")
    for a in sizes: lines.append(f"    widened({a}, n{a}, c{a}, {int(ways[a][0])});" if ways[a][1] else f"    free(n{a});")
    if c != "void": lines.append("    return result;")
    return "\n".join(lines + ["}", f'NAME("{name}$NEWLAPACK$ILP64", "wide_{name}")'])


def main(source, out, exports=None):
    folder = Path(source) / "lapack-netlib"
    public = set(re.findall(r"\bLAPACK_GLOBAL(?:_SUFFIX)?\((\w+),", (folder / "LAPACKE/include/lapack.h").read_text()))
    have = exports and {l.split()[-1].split("@")[0] for l in open(exports) if l.strip()}
    made, left = {}, {}
    for file in sorted((folder / "BLAS/SRC").glob("*.f")) + sorted((folder / "SRC").glob("*.f")):
        name = file.stem
        if file.parent.parent.name != "BLAS" and name not in public or name in made or have and name + "_" not in have: continue
        found = routine(file.read_text(errors="replace"), name)
        if isinstance(found, str): left[name] = found
        else: made[name] = bridge(name, found)
    head = bind.HEAD + HELPERS.replace("\\\\n", "\\n")
    for a, b in (("@NOTE@", "\n// The names whose integers have 64 bits: numbers go through 32-bit copies, since the library's have 32. Written by lapack/wide.py from the descriptions in LAPACK's sources."), ("@AREA@", "LAPACK"), ("@ENGINE@", "libopenblas.so.0")): head = head.replace(a, b)
    Path(out).write_text(head + "\n" + "\n".join(made[n] for n in sorted(made)) + "\n#endif\n")
    print(f"{len(made)} names with 64-bit integers; {len(left)} left out: " + "; ".join(f"{n} ({w})" for n, w in sorted(left.items())))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4): sys.exit(__doc__)
    main(*sys.argv[1:])
