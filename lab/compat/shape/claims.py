#!/usr/bin/env python3
"""claims.py FACTS ROOT [OVER...]: the protocols that a class follows on macOS and doesn't claim in Darling (shape.py finds them), sorted by what is missing.
  ready  the class has every method that the protocol requires; only the claim is missing. A program sees no difference between that and a missing method: Swift's casts fail, and a generic type of the
         program's own that asks for the protocol can't be made at all (its type comes back as null, and the program crashes where it makes the first object)
  write  methods are missing, named in the last column: writing them comes first. Claiming a protocol whose methods aren't there would only move the crash.
claims.py --write CLAIMS TREE [FRAMEWORK...]: adds the ready ones of a saved list (compat/asked/claims.macos says which macOS makes) to Darling's source. Where a class above gets the same protocol, that is enough.
One line each: kind, framework, class, protocol, methods missing. Left out: libraries that consist of placeholders (their classes answer nothing at all)."""
import collections, concurrent.futures, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv, given = sys.argv[:1], sys.argv[1:]
import shape

CODING = [("-", "encodeWithCoder:"), ("-", "initWithCoder:")]
BASE = {"Foundation", "CoreFoundation", "QuartzCore", "AppKit"}  # what the other frameworks stand on
KNOWN = {"NSCoding": CODING, "NSSecureCoding": CODING + [("+", "supportsSecureCoding")], "NSCopying": [("-", "copyWithZone:")], "NSMutableCopying": [("-", "mutableCopyWithZone:")],
         "NSFastEnumeration": [("-", "countByEnumeratingWithState:objects:count:")]}


def main():
    facts, root, over = json.loads(Path(given[0]).read_text()), Path(given[1]), [Path(p) for p in given[2:]]
    with concurrent.futures.ThreadPoolExecutor() as pool:
        libraries = shape.libraries(root, over)
        images = dict(zip(libraries, pool.map(shape.image, libraries.values())))
    has, parents, home = collections.defaultdict(set), {}, {}
    for name, (methods, above, _) in images.items():
        parents.update(above)
        for cls in above:
            home[cls] = Path(name).name
        for cls, sign, selector, _ in methods:
            has[cls].add((sign, selector))
    required = collections.defaultdict(set)
    for owner, sign, selector, _, _, _, protocol, optional in facts["methods"]:
        if protocol and not optional:
            required[shape.named(owner)].add((sign, selector))
    required.update({k: set(v) for k, v in KNOWN.items()})
    count = collections.Counter(len(has[c]) > 3 for c in home)
    out = []
    for kind, _, _, cls, protocol in shape.methods(facts, root, over, {})[0]:
        if kind != "protocol":
            continue
        chain = [cls, *shape.up(cls, parents)]
        got = set().union(*(has[c] for c in chain if c != "NSObject"))
        # NSObject answers some of them for everybody: that counts only where the protocol's meaning is what NSObject does
        lacks = sorted("".join(m) for m in required[protocol] - got)
        if len(has[cls]) == 0:
            continue
        out.append(("write" if lacks else "ready", home.get(cls, "?"), cls, protocol, " ".join(lacks)))
    for row in sorted(set(out)):
        print("\t".join(row))


def write(claims, tree, only):
    """The claims go into the implementation files: a class extension where the class has its own framework's protocol, else a category in the framework that declares the protocol, which is
    how macOS does it. Headers stay as they are: they import each other in circles, and a claim there would need the protocol declared in every order."""
    rows = [l.split("\t") for l in Path(claims).read_text().splitlines()]
    ready = {(cls, protocol) for kind, framework, cls, protocol, _ in rows if kind == "ready" and (not only or framework in only)}
    tree, above, home, protocols, bodies = Path(tree), {}, {}, {}, {}
    for place in ("src/external/cocotron", "src/external/foundation", "src/frameworks", "src/private-frameworks"):
        for p in sorted((tree / place).rglob("*.[hm]")):
            if p.is_symlink() or "tests" in p.parts or "dev-stubs" in p.parts:
                continue
            text = p.read_text(errors="surrogateescape")
            if p.suffix == ".h":
                for m in re.finditer(r"^@interface (\w+)\s*:\s*(\w+)", text, re.M):
                    above[m[1]], home[m[1]] = m[2], p
                if p.parts[-3] == "include" or "Headers" in p.parts:
                    for m in re.finditer(r"^@protocol (\w+)\s*(?:<[^>]*>)?\s*$", text, re.M):
                        protocols.setdefault(m[1], p)
            for m in re.finditer(r"^@implementation (\w+)[ \t]*$", text, re.M):
                if p.suffix == ".m":
                    bodies.setdefault(m[1], []).append(p)
    todo = collections.defaultdict(lambda: collections.defaultdict(list))
    for cls, protocol in sorted(ready):
        up = above.get(cls)
        while up and (up, protocol) not in ready:
            up = above.get(up)
        header = protocols.get(protocol)
        if up:
            print("inherited", cls, protocol)
        elif not header or len(bodies.get(cls, [])) != 1:
            print("left", cls, protocol, "no such protocol in the headers" if not header else f"{len(bodies.get(cls, []))} implementations")
        elif cls in home and (home[cls].parent == header.parent or header.parent.name in BASE or home[cls].parent.name not in BASE):
            todo[bodies[cls][0]][cls, True].append((protocol, header))
        else:  # the first implementation file of the framework that declares the protocol
            root = header.parents[2]
            files = [p for p in sorted([*root.glob("src/*.m"), *root.glob("*.m")]) if re.search(r"^@implementation", p.read_text(errors="surrogateescape"), re.M)]
            if files and cls in home:
                todo[files[0]][cls, False].append((protocol, header))
            else:
                print("left", cls, protocol, "no place for a category in", root.name)
    for p, classes in todo.items():
        text = p.read_text(errors="surrogateescape")
        for (cls, own), wanted in classes.items():
            wanted = [w for w in wanted if not re.search(rf"^@interface {cls} \(\w*\) <[^>]*\b{w[0]}\b", text, re.M)]
            if not wanted:
                continue
            names = ", ".join(protocol for protocol, _ in wanted)
            imports = "".join(f"#import <{h.parent.name}/{h.name}>\n" for h in dict.fromkeys(h for _, h in wanted))
            imports = "".join(l + "\n" for l in imports.splitlines() if l not in text)
            note = "// As on macOS (compat/shape/claims.py); programs ask for it with conformsToProtocol: and in Swift's casts.\n"
            if own:
                at = re.search(rf"^@implementation {cls}[ \t]*$", text, re.M).start()
                text = f"{text[:at]}{imports}{note}@interface {cls} () <{names}>\n@end\n\n{text[at:]}"
            else:
                h = home[cls]
                line = f"#import <{h.parent.name}/{h.name}>\n"
                text = f"{text.rstrip()}\n\n{'' if line in text or line in imports else line}{imports}{note}@interface {cls} ({wanted[0][1].parent.name}Claims) <{names}>\n@end\n@implementation {cls} ({wanted[0][1].parent.name}Claims)\n@end\n"
            print("written", cls, names, p.relative_to(tree))
        p.write_text(text, errors="surrogateescape")


if given[0] == "--write":
    write(given[1], given[2], given[3:])
else:
    main()
