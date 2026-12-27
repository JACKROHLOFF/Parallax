#!/usr/bin/env python3
"""trespass.py: where does what the factory wrote reach into the state of a class that Darling wrote by hand, and leave something there that Darling's own methods can't live with?
Comparing answers doesn't show it: the answer is right, and the next change of the same object ends the app (setCloudKitContainerOptions: put a dictionary that can't be changed in the
place of one that Darling's setOption:forKey: changes).

  trespass.py WRITTEN SOURCE     WRITTEN: factory/objc/written (its archives are unpacked into LAB/scratch/intel/written), SOURCE: Darling's source tree

Reported: each generated method that assigns an instance variable declared in Darling's own class, and whether the types agree: MUTABLE = Darling keeps something that can be changed there and
the factory puts in something that can't; the others are for reading."""
import collections, re, subprocess, sys
from pathlib import Path

OUT = Path("/srv/lab/scratch/intel/written")
IVAR = re.compile(r"^\s*(?:@\w+\s+)?(?:IBOutlet\s+|__weak\s+|__strong\s+|__unsafe_unretained\s+)*([A-Za-z_][\w ]*?(?:<[^;>]*>)?(?:\s*\*)*)\s*(\**_\w+(?:\s*,\s*\**\s*_\w+)*)\s*;")
METHOD = re.compile(r"^\s*([-+])\s*\(")


def unpack(written):
    for a in sorted(Path(written).glob("*.tar.xz")):
        to = OUT / a.name.removesuffix(".tar.xz")
        if not to.exists(): to.mkdir(parents=True); subprocess.run(["tar", "xJf", str(a), "-C", str(to)], check=True)


def ivars(text, cls):
    """{name: type} of the variables that a class declares, in its interface, an extension or its implementation"""
    found = {}
    for m in re.finditer(rf"@(?:interface|implementation)\s+{cls}\b[^\n{{]*(?:\n[^\n{{@-]*)?\{{(.*?)\n\s*\}}", text, re.S):
        for line in m[1].split("\n"):
            if v := IVAR.match(line.split("//")[0]):
                for n in v[2].split(","): found[n.strip().lstrip("* ")] = v[1].strip()
    return found


def main(written, source):
    unpack(written); hand = collections.defaultdict(dict)
    files = subprocess.run(["grep", "-rlE", r"@(interface|implementation) +\w+", str(Path(source) / "src"), "--include=*.m", "--include=*.h", "--include=*.mm"], capture_output=True, text=True).stdout.split("\n")
    texts = [Path(f).read_text(errors="replace") for f in files if f and "/tests/" not in f]
    classes = {m for g in OUT.glob("*/src/*.m") for m in re.findall(r"@implementation\s+(\w+)", g.read_text(errors="replace"))}
    for t in texts:
        for c in set(re.findall(r"@(?:interface|implementation)\s+(\w+)", t)) & classes: hand[c] |= ivars(t, c)
    bad, other = [], []
    for g in sorted(OUT.glob("*/src/*.m")):
        t = g.read_text(errors="replace")
        for part in re.finditer(r"@implementation\s+(\w+)\s*(\([^)]*\))?(.*?)\n@end", t, re.S):
            cls, body = part[1], part[3]
            if cls not in hand: continue
            for method in re.split(r"\n(?=[-+]\s*\()", body)[1:]:
                head = method.split("{")[0].split("\n")[0].strip()
                for name, value in re.findall(r"(?<![\w.>])(?:self->)?(_\w+)\s*=\s*(?!=)([^;]*);", method):
                    if name not in hand[cls]: continue
                    kind = hand[cls][name]; fresh = re.search(r"mutableCopy|Mutable|\ballocWithZone|\[\[\s*NS(Mutable)\w+ alloc", value)
                    row = (g.parent.parent.name, cls, head[:110], name, kind, value.strip()[:120])
                    (bad if "Mutable" in kind and not fresh and value.strip() not in ("nil", "NULL", "0") else other).append(row)
    print(f"{len(classes)} classes in what the factory wrote, {sum(1 for c in classes if c in hand and hand[c])} of them also Darling's own with state")
    print(f"== MUTABLE state replaced by something that can't be changed: {len(bad)}"); [print("  " + " | ".join(r)) for r in bad]
    print(f"== other assignments to Darling's own variables, for reading: {len(other)} in {len({r[1] for r in other})} classes")
    return bad, other


if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(*sys.argv[1:])
