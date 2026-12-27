"""headers.py: shape.py's second half. Darling's libraries are built with Darling's own headers, so a constant with another number there, or a function declared with other kinds of values, is wrong
in the library too. For each framework one file is compiled that asks clang for every constant and every C function that facts.py knows; what doesn't fit comes back as an error. Nothing is run."""
import concurrent.futures, os, re, subprocess, tempfile
from pathlib import Path

HEAD = {"CoreFoundation": "CoreFoundation/CoreFoundation.h", "Foundation": "Foundation/Foundation.h", "Dispatch": "dispatch/dispatch.h", "AppKit": "AppKit/AppKit.h"}
KINDS = """
template <class T> struct K { static constexpr char c = __is_enum(T) ? (sizeof(T) == 8 ? '8' : sizeof(T) == 4 ? '4' : sizeof(T) == 2 ? '2' : '1') : __is_class(T) || __is_union(T) ? 's' : __is_pointer(T) ? 'p'
  : __is_same(T, float) ? 'f' : __is_same(T, double) ? 'd' : __is_integral(T) ? (sizeof(T) == 8 ? '8' : sizeof(T) == 4 ? '4' : sizeof(T) == 2 ? '2' : '1') : __is_floating_point(T) ? 'x' : 'p'; };
template <> struct K<void> { static constexpr char c = 'v'; };
template <int N> struct S { char t[N]; };
template <class F> struct G;
template <class R, class... A> struct G<R(A...)> { static constexpr S<sizeof...(A) + 2> s{{K<R>::c, K<A>::c..., 0}}; };
template <class R, class... A> struct G<R(A..., ...)> { static constexpr S<sizeof...(A) + 2> s{{K<R>::c, K<A>::c..., 0}}; };
constexpr bool fits(const char *want, const char *have) { for (;; ++want, ++have) { if (*want != *have && !(*want == '?' && *have)) return false; if (!*want) return true; } }
"""
LETTER = {"v": "v", "b": "1", "i1": "1", "i2": "2", "i4": "4", "i8": "8", "f4": "f", "f8": "d", "id": "p", "cls": "p", "sel": "p", "ptr": "p", "?": "?"}
WORDS = {"v": "nothing", "1": "i1", "2": "i2", "4": "i4", "8": "i8", "f": "f4", "d": "f8", "p": "ptr", "s": "a structure", "x": "another fraction"}


def letters(back, args):
    return "".join("s" if k.startswith("{") else LETTER.get(k, "?") for k in [back, *args])


def clang(tree, text):
    sdk = tree / "Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk"
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "x.mm"
        f.write_text(text)
        env = os.environ.get("CLANG_RESOURCE")
        r = subprocess.run([os.environ.get("CLANG", "clang"), f"--target={os.environ.get('ARCH', 'x86_64')}-apple-macos15", "-isysroot", str(sdk), "-nostdinc", *(["-isystem", env] if env else []),
                            "-isystem", str(sdk / "usr/include"), "-F", str(sdk / "System/Library/Frameworks"), "-I", str(tree / "framework-include"), "-std=c++20", "-fblocks", "-w", "-ferror-limit=0", "-fsyntax-only",
                            "-fno-caret-diagnostics", "-fbracket-depth=9999", "-ftemplate-backtrace-limit=1", "-DGL_SILENCE_DEPRECATION", str(f)], capture_output=True, text=True, errors="replace")
        return r.stderr, len(text.split("\n"))


def framework(tree, name, constants, functions):
    head = HEAD.get(name, f"{name}/{name}.h")
    if not (tree / "framework-include" / head).exists():
        return name, None, []
    lines = ["#import <Foundation/Foundation.h>", f"#import <{head}>", *KINDS.strip().split("\n")]
    asked = {}
    for c, (value, _, owner) in constants:
        value = value - 2**64 if value >= 2**63 else value
        asked[len(lines) + 1] = ("constant", c, value)
        lines.append(f'_Static_assert((long long)({c}) == {"(-9223372036854775807LL - 1)" if value == -2**63 else f"{value}LL"} || sizeof({c}) == 4 && (int)({c}) == (int){value & 0xffffffff}u, "!");')
    for f, (back, args, _, more) in functions:
        asked[len(lines) + 1] = ("function", f, letters(back, args))
        lines.append(f'_Static_assert(fits("{letters(back, args)}", G<__typeof__({f})>::s.t), "!"); template struct Said_{f}_<')
        lines[-1] = lines[-1].split(" template")[0]
    said, _ = clang(tree, "\n".join(lines) + "\n")
    broken = re.search(r"fatal error: (.*)", said)
    if broken:
        return name, broken[1], []
    rows, absent = [], set()
    for m in re.finditer(r"x\.mm:(\d+):\d+: error: (.*)", said):
        n = int(m[1])
        if n not in asked:
            continue
        kind, what, want = asked[n]
        if "undeclared" in m[2] or "unknown type" in m[2]:
            absent.add(n)
        elif "static assertion" in m[2] and n not in absent:
            rows.append([kind, what, want])
    # a second look: what is the number or the function here?
    if rows:
        ask = ["#import <Foundation/Foundation.h>", f"#import <{head}>", *KINDS.strip().split("\n"), "template <long long V> struct Number; template <char... C> struct Kinds;",
               "template <class R, class... A> Kinds<K<R>::c, K<A>::c...> kinds(R(A...)); template <class R, class... A> Kinds<K<R>::c, K<A>::c...> kinds(R(A..., ...));"]
        first = len(ask) + 1
        ask += [f"Number<(long long)({w})> n{i};" if k == "constant" else f"decltype(kinds({w})) f{i};" for i, (k, w, _) in enumerate(rows)]
        said, _ = clang(tree, "\n".join(ask) + "\n")
        have = {}
        for m in re.finditer(r"x\.mm:(\d+):\d+: error: (.*)", said):
            i = int(m[1]) - first
            if 0 <= i < len(rows) and i not in have:
                have[i] = re.search(r"Number<(-?\d+)", m[2])[1] if "Number<" in m[2] else "".join(re.findall(r"'(.)'", m[2].split("Kinds<", 1)[1])) if "Kinds<" in m[2] else "?"
        rows = [(k, w, want, have.get(i, "?")) for i, (k, w, want) in enumerate(rows)]
    return name, f"{len(asked) - len(absent)} of {len(asked)}", rows


def compare(facts, tree, needs):
    by = {}
    for c, v in facts["constants"].items():
        by.setdefault(v[1], ([], []))[0].append((c, v))
    for f, v in facts["functions"].items():
        by.setdefault(v[2], ([], []))[1].append((f, v))
    rows, known, silent = [], [], []
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        for name, said, found in pool.map(lambda n: framework(tree, n, *by[n]), sorted(by)):
            (silent if said is None else known).append(name if said is None else f"{name} {said}")
            for kind, what, want, have in found:
                if kind == "function":
                    if len(have) == len(want):
                        diff = [("answer" if i == 0 else f"argument {i}", w, h) for i, (w, h) in enumerate(zip(want, have)) if w != h and w != "?" and not (i == 0 and w == "v")]
                        if not diff:
                            continue
                        text = "; ".join(f"{p}: {WORDS.get(w, w)}, not {WORDS.get(h, h)}" for p, w, h in diff)
                    else:
                        text = f"{len(want) - 1} arguments, not {len(have) - 1}"
                    rows.append((kind, len(needs.get(what, ())), name, what, text))
                else:
                    rows.append((kind, len(needs.get(what, ())), name, what, f"{want}, not {have}"))
    return rows, "asked for (known here of all): " + ", ".join(known) + f"\nno headers in Darling: {', '.join(silent)}"
