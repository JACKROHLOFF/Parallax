#!/usr/bin/env python3
"""darling_programs.py TREE [OUT.json]: which programs and files a Darling built from TREE has, and where, told from its CMake files (install, InstallSymlink, foreach, set, OUTPUT_NAME). No build is needed.
{"/usr/bin/open": "src/frameworks/CoreServices/..."}. What a CMake file puts together with string functions is not followed; such lines are counted and shown with SHOW=1."""
import json, os, re, sys
from pathlib import Path

CALL = re.compile(r"(\w+)\s*\(")


def calls(text):
    """[(command, [words])] of a CMake file"""
    text = re.sub(r"#\[\[.*?\]\]", "", text, flags=re.S)
    text = re.sub(r"(?m)(^|\s)#[^\n]*", r"\1", text)
    at, out = 0, []
    while m := CALL.search(text, at):
        depth, i, quote = 1, m.end(), False
        while i < len(text) and depth:
            c = text[i]
            if c == '"' and text[i - 1] != "\\":
                quote = not quote
            elif not quote:
                depth += (c == "(") - (c == ")")
            i += 1
        out.append((m[1].lower(), [a or b for a, b in re.findall(r'"((?:[^"\\]|\\.)*)"|([^\s"]+)', text[m.end():i - 1])]))
        at = i
    return out


def programs(tree):
    found, unclear, tree = {}, [], Path(tree)
    names = {}

    def fill(words, known):
        out = []
        for w in words:
            for _ in range(6):
                new = re.sub(r"\$\{(\w+)\}", lambda m: ";".join(known[m[1]]) if m[1] in known else m[0], w)
                if new == w:
                    break
                w = new
            out += [x for x in w.split(";") if x]
        return out[:20000]

    def settled(words):  # a variable that nobody set must not refer to itself later on
        return [re.sub(r"\$\{(\w+)\}", r"?\1?", w) for w in words]

    def run(body, known, here):
        i = 0
        while i < len(body):
            word, args = body[i]
            i += 1
            if word == "foreach":
                depth, j = 1, i
                while j < len(body) and depth:
                    depth += (body[j][0] == "foreach") - (body[j][0] == "endforeach")
                    j += 1
                items = fill([a for a in args[1:] if a not in ("IN", "LISTS", "ITEMS")], known)
                if "LISTS" in args:
                    items = [x for a in args[args.index("LISTS") + 1:] if a != "ITEMS" for x in fill(known.get(a, []), known)]
                for one in items:
                    run(body[i:j - 1], {**known, args[0]: [one]}, here)
                i = j
            elif word == "set" and args:
                known[args[0]] = settled(fill([a for a in args[1:] if a not in ("PARENT_SCOPE", "CACHE")], known))
            elif word == "list" and args[:1] == ["APPEND"]:
                known[args[1]] = known.get(args[1], []) + settled(fill(args[2:], known))
            elif word == "set_target_properties" and "OUTPUT_NAME" in args:
                a = fill(args, known)
                if "OUTPUT_NAME" in a[:-1]:
                    names[here, a[0]] = a[a.index("OUTPUT_NAME") + 1]
            elif word == "installsymlink":
                a = fill(args, known)
                if len(a) > 1 and "libexec/darling" in a[1]:
                    put(a[1], here)
            elif word == "install" and "DESTINATION" in args:
                a = fill(args, known)
                if "DESTINATION" not in a[:-1]:
                    unclear.append((str(here), a)); continue
                to = a[a.index("DESTINATION") + 1]
                stop = next((k for k, w in enumerate(a[1:], 1) if w in ("DESTINATION", "RUNTIME", "LIBRARY", "ARCHIVE", "COMPONENT", "PERMISSIONS", "RENAME", "OPTIONAL", "PATTERN", "FILES_MATCHING", "USE_SOURCE_PERMISSIONS")), len(a))
                for one in a[1:stop]:
                    name = a[a.index("RENAME") + 1] if "RENAME" in a[:-1] else names.get((here, one), Path(one).name) if a[0] == "TARGETS" else "" if one.endswith("/") else Path(one).name
                    if "${" in name or "$<" in name or "?" in name:
                        unclear.append((str(here), [name, to])); continue
                    if a[0] == "DIRECTORY":
                        source = here / one
                        for p in source.rglob("*") if source.is_dir() else []:
                            put(f"{to}/{name}/{p.relative_to(source)}", here)
                    put(f"{to}/{name}", here)

    def put(path, here):
        path = path.replace("${CMAKE_INSTALL_PREFIX}/", "").replace("//", "/")
        if "${" in path or "$<" in path or "?" in path:
            unclear.append((str(here), [path])); return
        if path.startswith("libexec/darling/"):
            found.setdefault("/" + os.path.normpath(path[len("libexec/darling/"):]), str(here.relative_to(tree)))
    files = [Path(d) / "CMakeLists.txt" for d, folders, inside in os.walk(tree) if "CMakeLists.txt" in inside and ".git" not in d]
    for f in files:
        try:
            body = calls(f.read_text(errors="replace"))
        except OSError:
            continue
        for word, args in body:  # names first: install may stand above
            if word == "set_target_properties" and "OUTPUT_NAME" in args[:-1] and "${" not in args[0]:
                names[f.parent, args[0]] = args[args.index("OUTPUT_NAME") + 1]
        run(body, {"CMAKE_CURRENT_SOURCE_DIR": [str(f.parent)], "CMAKE_SOURCE_DIR": [str(tree)], "CMAKE_CURRENT_BINARY_DIR": ["build"], "DARLING_TOP_DIRECTORY": [str(tree)]}, f.parent)
    return found, unclear


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    found, unclear = programs(sys.argv[1])
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(dict(sorted(found.items())), indent=0))
    tools = [p for p in found if re.match(r"/(usr/)?(local/)?s?bin/|/usr/libexec/", p)]
    print(len(found), "files,", len(tools), "programs;", len(unclear), "lines not followed", file=sys.stderr)
    if os.environ.get("SHOW"):
        print(*unclear[:40], sep="\n")
