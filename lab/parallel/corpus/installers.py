#!/usr/bin/env python3
"""installers.py OUT/pkg DARLING-FILES.json [VERDICTS.tsv]: what read_installers.py found, held against Darling: which programs the packages' own scripts call and Darling lacks, which functions of the Installer their JavaScript uses,
and one verdict for each cask with its reason. DARLING-FILES.json: from darling_programs.py. Verdicts are read from files, no installation was run:
  installs     nothing in the package needs what Darling's installer doesn't have
  degraded     it goes through, and a step in a script finds no program, or a check doesn't get its answer (named)
  stops        a script that ends at its first failure calls a program that isn't there (named)
  driver       it installs, and what it brings is a driver or system extension, which Darling can't load
  by hand      no package: an installer app of its own
"after" is the verdict with this folder's patches."""
import collections, json, os, re, sys
from pathlib import Path

# what ChoiceScript.mm gives the packages' JavaScript (read 25 Dec 2026, darling-installer 82026f0); a name with .* stands for everything below it
JS_HAS = ["system.version.*", "system.compareVersions", "system.files.fileExistsAtPath", "system.files.plistAtPath", "system.files.bundleAtPath", "system.sysctl", "system.propertiesOf", "system.localizedString", "system.localizedStringWithFormat", "system.env.*", "system.applications.fromIdentifier", "system.run", "system.runOnce", "system.log",
          "my.target.mountpoint", "my.target.systemVersion.*", "my.target.availableKilobytes", "my.result.*", "choices.*", "my.choice.*"]
BASE = {"[", "test", "brew"}  # brew is on no fresh Mac either
PATCHED = {"dscl", "pkill", "pgrep", "xattr", "lsappinfo", "uuidgen", "bspatch"}  # programs that ../corpus/patches bring
JS_PATCHED = {"my.target.receiptForIdentifier"}


def has_js(call):
    call = call.rstrip("()")
    return any(call == h or h.endswith(".*") and (call + ".").startswith(h[:-1]) for h in JS_HAS)


def main(folder, files, out=None):
    darling = json.loads(Path(files).read_text())
    known = {p.rsplit("/", 1)[1] for p in darling if re.match(r"/(?:usr/)?(?:local/)?s?bin/|/usr/libexec/|/Library/Developer/CommandLineTools/usr/bin/", p)} | BASE
    casks = [json.loads(p.read_text()) for p in sorted(Path(folder).glob("*.json"))]
    want, js, rows = collections.defaultdict(set), collections.defaultdict(set), []
    for c in casks:
        why, notes, lacks, scripts = [], set(), set(), set()
        for pack in c["packages"]:
            for call in (pack.get("distribution") or {}).get("js", {}):
                js[call].add(c["token"])
                if not has_js(call):
                    scripts.add(call.rstrip("()"))
            brought = set()
            for part in pack["parts"]:
                form = (part.get("payload") or {}).get("form", "")
                packing = (part.get("payload") or {}).get("packing", "")
                if part.get("payload") and (not form.startswith("cpio") or packing not in ("gzip", "pbzx", "none")):
                    why.append(f"payload: {packing} {form}")
                brought |= {n for n in part.get("scripts", {})}
                for name, s in part.get("scripts", {}).items():
                    if not s.get("called"):
                        continue
                    for cmd in s.get("commands", {}):
                        short = cmd.rsplit("/", 1)[-1]
                        # a name with _ is a function of a file that the script reads in
                        if cmd.startswith("$") or short in brought or "_" in short or not re.match(r"(?:/(?:usr/|bin/|sbin/))?", cmd)[0] and "/" in cmd:
                            continue
                        want[short].add(c["token"])
                        if short not in known:
                            (lacks if s.get("strict") else notes).add(short)
        kinds = c.get("kinds", {})
        driver = sorted(k for k in kinds if k in ("kext", "systemextension", "dext"))

        def verdict(gone, gone_js):
            soft, hard, calls = notes - gone, lacks - gone, scripts - gone_js
            said = ["no " + ", ".join(sorted(soft | hard))] * bool(soft | hard) + ["JavaScript: " + ", ".join(sorted(calls))] * bool(calls)
            if not c["packages"]: return "by hand", c.get("verdict_note", "")
            if why or hard: return "stops", "; ".join(sorted(set(why)) + said)
            if driver: return "driver", "; ".join([", ".join(driver)] + said)
            return ("degraded" if said else "installs"), "; ".join(said)
        rows.append((c["token"], *verdict(set(), set()), *verdict(PATCHED, JS_PATCHED)))
    print(len(casks), "casks:", dict(collections.Counter(r[1] for r in rows)), "with the patches:", dict(collections.Counter(r[3] for r in rows)))
    lacking = sorted(((n, w) for n, w in want.items() if n not in known), key=lambda x: (-len(x[1]), x[0]))
    print(f"\nPrograms called by the scripts of the packages: {len(want)}, {len(lacking)} not in Darling")
    for n, w in lacking[:int(os.environ.get("TOP", "40"))]:
        print(f"{len(w):4}  {n:24} {' '.join(sorted(w)[:5])}")
    print("\nMost called of all:", ", ".join(f"{n} {len(w)}{'' if n in known else '!'}" for n, w in sorted(want.items(), key=lambda x: -len(x[1]))[:40]))
    print("\nJavaScript:", ", ".join(f"{k} {len(v)}{'' if has_js(k) else '!'}" for k, v in sorted(js.items(), key=lambda x: -len(x[1]))))
    if out:
        Path(out).write_text("cask\tverdict\treason\tafter\treason after\n" + "".join("\t".join(r) + "\n" for r in rows))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:4])
