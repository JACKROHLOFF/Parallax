#!/usr/bin/env python3
"""bind.py SPEC.json SOURCE [--check]: joins an open-source engine of the Linux side to a library of Darling, without a line written by hand for a single function.

Many of Darling's C functions are shells that only return NULL ("STUB: … called"), and an app calculates on with what it finds. Where a Linux library does the same work under the same or a similar name, this tool
  1. reads the engine's own header with clang (types of every argument and result),
  2. looks which of these functions the Darling library exports as a shell, or should export (SPEC: "also", and the names that surveyed apps ask for, compat/demand),
  3. writes one C file with a typed bridge for each: it opens the engine at the first call and passes everything on, and
  4. takes the shell away for 64-bit programs (32-bit ones can't call a 64-bit engine; they keep theirs).
SOURCE is Darling's source tree. A bridge says so and ends the program when the engine isn't installed: wrong numbers without a word are worse.

SPEC: {"engine": [sonames], "headers": [...], "include": folder or "nix:ATTRIBUTE", "shells": [files with shells], "out": file, "area": name for messages,
       "before": C text put before the headers, "names": Python-like patterns [[regex of the engine's name, [names in Darling]]], "fortran": true, "wide": regex, "keep": [names somebody already wrote]}
 "fortran": hidden lengths of CHARACTER arguments are passed; "double": names in Darling whose REAL result is a double (f2c's convention, which macOS's older names follow); "wide": a pattern of names that also exist
 with 64-bit integers passed by value ("$ILP64"); a size that doesn't fit into the engine's 32 bits ends the program as well."""
import collections, json, os, re, subprocess, sys, tarfile
from pathlib import Path

HERE, LAB = Path(__file__).resolve().parent, Path(os.environ.get("LAB", "/srv/lab"))
CLANG = os.environ.get("CLANG") or str(LAB / "swift-compiler/usr/bin/clang")


def include(where):
    if not where.startswith("nix:"): return where
    pkgs = os.environ["MACLAB_NIXPKGS"]
    out = subprocess.run(["nix", "build", "--impure", "--no-link", "--print-out-paths", "--expr", f"(import {pkgs} {{ config = {{ }}; overlays = [ ]; }}).{where[4:]}"], capture_output=True, text=True, check=True).stdout
    return out.split()[0].rstrip(":") + "/include"


def functions(spec):
    """{name: (result, [argument types])} of every function that the engine's headers declare, with typedefs resolved"""
    text = spec.get("before", "") + "\n" + "\n".join(f"#include <{h}>" for h in spec["headers"]) + "\n"
    said = subprocess.run([CLANG, "-x", "c", "-", "-I", include(spec["include"]), "-fsyntax-only", "-w", "-Xclang", "-ast-dump=json"], input=text, capture_output=True, text=True)
    if said.returncode: sys.exit(said.stderr[:3000])
    found, names = {}, {}

    def real(t):
        """A type without the names that headers give it"""
        bare = re.sub(r"\b(const|volatile)\b", "", t).strip()
        return t if "*" in t or "[" in t or names.get(bare, bare) == bare else real(names[bare])

    for node in json.loads(said.stdout)["inner"]:
        if node.get("kind") == "TypedefDecl": names[node["name"]] = node["type"].get("desugaredQualType", node["type"]["qualType"])
        if node.get("kind") != "FunctionDecl" or node.get("variadic"): continue
        types = [p["type"].get("desugaredQualType", p["type"]["qualType"]) for p in node.get("inner", []) if p["kind"] == "ParmVarDecl"]
        whole = node["type"].get("desugaredQualType", node["type"]["qualType"]); found[node["name"]] = (real(whole[:whole.index("(")].strip()), [real(t) for t in types])
    return found


def plain(t):
    """Our own spelling of a type, which needs none of the engine's headers: what counts is how it is passed"""
    if "(*)" in t or t.endswith("*") or t.endswith("]"): return "char *" if re.fullmatch(r"(const )?char( const)? ?\*", t) else "void *"
    t = re.sub(r"\b(const|volatile)\b", "", t).strip()
    if t.startswith("enum "): return "int"
    known = {"_Complex float": "float _Complex", "_Complex double": "double _Complex", "unsigned long": "size_t", "__float16": "short"} | {t: t for t in ("int", "float", "double", "void", "long", "unsigned int", "size_t", "short", "unsigned short", "char")}
    if t not in known: sys.exit(f"a type that this tool doesn't know: {t}")
    return known[t]


def asked():
    names = set()
    for archive in sorted((HERE.parents[1] / "compat/demand").glob("needs-*.tar.xz"))[-1:]:
        with tarfile.open(archive) as t:
            for m in t:
                if m.name.endswith(".json"):
                    app = json.load(t.extractfile(m)); names |= {n[1:] for part in ("hard", "weak") for some in app.get(part, {}).values() for n in some if n[0] == "_"}
    return names


def bridges(spec, exported):
    """C text, and the names it brings"""
    engine, wanted, out, brought = functions(spec), asked(), [], {}
    double, wide = re.compile(spec.get("double") or r"(?!)"), re.compile(spec.get("wide") or r"(?!)")
    for name, (result, types) in sorted(engine.items()):
        names = []
        for rule, forms in spec["names"]:
            if m := re.fullmatch(rule, name): names = [m.expand(f) if f[0] != "^" else m.expand(f[1:]).upper() for f in forms]; break
        # Only what macOS has: the engine's own additions stay inside.
        names = [n for n in names if n in wanted or n.split("$")[0] in exported or "$" in n and n.split("$")[0] in spec.get("keep", [])]
        names = [n for n in names if n not in spec.get("keep", [])]
        if not names: continue
        types = [plain(t) for t in types]; result = plain(result)
        chars = sum(t == "char *" for t in types) if spec.get("fortran") and not name.startswith("cblas_") else 0
        while chars and types[-1] == "size_t": types.pop()  # the header may name the hidden lengths itself; a program doesn't pass them
        groups = collections.defaultdict(list)
        for n in names:
            kind = "wide" if n.endswith("$ILP64") else "double" if double.fullmatch(n) and result == "float" else "complex" if "_Complex" in result else "same"
            if kind == "wide" and not wide.fullmatch(name): continue
            groups[kind].append(n)
        for kind, some in groups.items():
            own = f"bridge_{name}" + ("" if kind == "same" else f"_{kind}")
            given = ["long" if t in ("int", "size_t") and kind == "wide" and i >= spec.get("enums", {}).get(name.split("_", 1)[0], 0) else t for i, t in enumerate(types)]
            if kind == "wide":  # leading arguments that say how, not how many, stay as they are; the engine's header knows them as enums
                raw = engine[name][1]; given = ["long" if t == "int" and "CBLAS_" not in raw[i] else t for i, t in enumerate(types)]
            params = [f"{t}{'' if t.endswith('*') else ' '}a{i}" for i, t in enumerate(given)]
            pass_on = [f"NARROW(a{i})" if g == "long" and types[i] == "int" else f"a{i}" for i, g in enumerate(given)] + ["1"] * chars
            pointer = f"{result} (*)({', '.join(types + ['size_t'] * chars) or 'void'})"
            call = f"ENGINE({pointer.replace('(*)', '(*engine)')}, \"{name}\")"
            back = {"same": result if result != "void" else "int", "double": "double", "complex": "void", "wide": result}[kind]
            if kind == "complex": params.insert(0, f"{result} *back"); body = f"*back = engine({', '.join(pass_on)});"
            elif result == "void": body = f"engine({', '.join(pass_on)});" + (" return 0;" if back == "int" else "")
            else: body = f"return engine({', '.join(pass_on)});"
            out.append(f"static __attribute__((used)) {back} {own}({', '.join(params) or 'void'})\n{{\n    {call};\n    {body}\n}}")
            out += [f'NAME("{n}", "{own}")' for n in sorted(some)]
            for n in some: brought[n] = name
    return "\n".join(out), brought


HEAD = '''/*
 * This file is part of Darling.
 *
 * Copyright (C) 2026 Darling Developers
 *
 * Darling is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * Darling is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with Darling.  If not, see <http://www.gnu.org/licenses/>.
 */

// Generated: @AREA@'s functions, carried out by @ENGINE@ on the Linux side.
// The types come from that library's own header.@NOTE@

#ifdef __LP64__
#include <dispatch/dispatch.h>
#include <elfcalls.h>
#include <limits.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>

extern struct elf_calls *_elfcalls;

// Darling's package tooling (elfdep) reads this section to list the library in the package's dependencies.
__attribute__((used, section("__TEXT,__elfoptional"))) static const char hostLibrarySoname[] = "@ENGINE@";

static void *library;

static void openLibrary(void *unused)
{
    sigset_t all, before;

    // The threads that the library starts for itself inherit this: a signal for the program must not end up on one of them,
    // where none of Darling's thread state exists.
    sigfillset(&all);
    pthread_sigmask(SIG_SETMASK, &all, &before);
    library = _elfcalls ? _elfcalls->dlopen("@ENGINE@") : NULL;
    pthread_sigmask(SIG_SETMASK, &before, NULL);
}

static void *engineFunction(const char *name)
{
    static dispatch_once_t once;
    dispatch_once_f(&once, NULL, openLibrary);

    void *function = library ? _elfcalls->dlsym(library, name) : NULL;
    if (!function) {
        // There is no result that would say "not calculated".
        fprintf(stderr, "@AREA@: %s needs %s, which is missing%s\\n", name, "@ENGINE@", library ? " this function" : "");
        abort();
    }
    return function;
}

#define ENGINE(DECLARATION, NAME) static DECLARATION; if (!engine) engine = engineFunction(NAME)
#define NAME(EXPORTED, BRIDGE) __asm__(".globl \\"_" EXPORTED "\\"\\n.set \\"_" EXPORTED "\\", _" BRIDGE);
'''
NARROW = '''
static inline int NARROW(long size)
{
    if (size < INT_MIN || size > INT_MAX) {
        fprintf(stderr, "@AREA@: a size of %ld is more than %s takes\\n", size, "@ENGINE@");
        abort();
    }
    return (int)size;
}
'''
SHELL = re.compile(r"^void\* (\w+)\(void\)\n\{\n\s*if \(verbose\) puts\(\"STUB: \w+ called\"\);\n\s*return NULL;\n\}\n\n?", re.M)


def main(spec, source, check=False):
    spec, source = json.loads(Path(spec).read_text()), Path(source)
    exported = {n for f in spec["shells"] for n in SHELL.findall((source / f).read_text())} | set(spec.get("also", []))
    text, brought = bridges(spec, exported)
    head = HEAD + (NARROW if "NARROW(" in text else "")
    note = "".join(f"\n// {l}" for l in spec.get("note", []))
    for a, b in (("@NOTE@", note), ("@AREA@", spec["area"]), ("@ENGINE@", spec["engine"])): head = head.replace(a, b)
    left = exported - set(brought); asks = asked()
    print(f"{spec['area']}: {len(brought)} names carried out by {len(set(brought.values()))} functions of {spec['engine']}; {len(left)} shells stay, asked for by apps: {' '.join(sorted(left & asks)) or 'none'}")
    if check: return
    (source / spec["out"]).write_text(head + "\n" + text + "\n#endif\n")
    for f in spec["shells"]:
        s = (source / f).read_text(); gone = []
        rest = SHELL.sub(lambda m: gone.append(m[0]) or "" if m[1] in brought else m[0], s)
        rest = re.sub(r"\n#ifndef __LP64__ // 64-bit programs have [^\n]*\n\s*#endif\n", "\n", rest)  # from an earlier run
        if gone: (source / f).write_text(rest.rstrip("\n") + f"\n\n#ifndef __LP64__ // 64-bit programs have {Path(spec['out']).name}\n" + "".join(x.rstrip("\n") + "\n\n" for x in gone).rstrip("\n") + "\n#endif\n")


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], "--check" in sys.argv)
