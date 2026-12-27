"""methods.py NEEDS ROOT [OVER...]: the Objective-C messages that the surveyed Mac apps (fetch.py's NEEDS/*.json) send and that no class of this Darling answers.
A missing method doesn't keep an app from starting, so demand.py can't see it; the app ends, or a part of it does nothing, when it gets there.
ROOT is libexec/darling of a build; files in an OVER folder count before it. ARCH=arm64|x86_64 picks the half. FILE=path (several with ':'): ask for these Mac programs instead of the survey, for example a framework.
HEADERS=folder: Darling's own headers (framework-include of a source tree); what a protocol there declares is left out, because a program names its delegate's methods only to ask for them.
Apps built on Electron or Chromium carry the same code, so they count as one. MIN=3: only what so many apps send. FACTS=facts.json (compat/shape/facts.py): a documented method that is missing gets an empty answer from Darling's forwarding
(DarlingDocumentedMethods); with FACTS only the others are listed, each of which is an exception, and most often the end of the app. A name in the list isn't always a gap: an app may answer it itself (older apps keep their method lists where the survey didn't look), make it at run time, or ask first."""
import collections, concurrent.futures, json, os, re, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import needs

CPU = needs.ARM if os.environ.get("ARCH", "x86_64") == "arm64" else needs.INTEL


def answers(s):
    """Every method name that a class or a category in this image has code for, whatever kind of list it is in."""
    _, own = s.selectors()
    names, types = s.sections.get("__objc_methname"), s.sections.get("__objc_methtype")
    if not names:
        return own
    text = bytes(s.d[s.o + names[2]:s.o + names[2] + names[1]])
    low = 0xFFFFFFFF
    for section in ("__objc_const", "__data"):
        if section not in s.sections or not types:
            continue
        _, size, off = s.sections[section]
        words = memoryview(bytes(s.d[s.o + off:s.o + off + size // 8 * 8])).cast("Q")
        first, last, tfirst, tlast = names[0] & low, (names[0] + names[1]) & low, types[0] & low, (types[0] + types[1]) & low
        for i in range(len(words) - 2):
            if first <= words[i] & low < last and tfirst <= words[i + 1] & low < tlast and words[i + 2]:
                at = (words[i] & low) - first
                own.add(text[at:text.find(b"\0", at)].decode("utf-8", "replace"))
    return own


def image(path):
    try:
        s = needs.slices(path).get(CPU)
        return (sorted(answers(s)), sorted(s.selectors()[0])) if s else ([], [])
    except (OSError, struct.error, ValueError):
        return [], []


def asked():
    """The method names that protocols in Darling's headers declare."""
    found = set()
    for h in (Path(d) / f for d, _, names in os.walk(os.environ.get("HEADERS", "/nonexistent"), followlinks=True) for f in names if f.endswith(".h")):
        try:
            text = re.sub(r"//[^\n]*|/\*.*?\*/", "", h.read_text(errors="replace"), flags=re.S)
        except OSError:
            continue
        inside, method = False, ""
        for line in text.split("\n"):
            line = line.strip()
            if line.startswith("@protocol"):
                inside = ";" not in line
            elif line.startswith("@end"):
                inside, method = False, ""
            elif inside and (method or line[:1] in ("-", "+")):
                method += " " + line
                if ";" in line:
                    depth, bare = 0, ""
                    for c in method.split(";")[0]:
                        depth += (c == "(") - (c == ")")
                        if not depth:
                            bare += c if c != ")" else " "
                    parts = re.findall(r"(\w*)\s*:", bare)
                    found.add("".join(x + ":" for x in parts) if parts else (re.findall(r"\w+", bare) or [""])[0])
                    method = ""
    return found


def main():
    roots, seen, files = [Path(p) for p in (*sys.argv[3:], sys.argv[2])], set(), []
    for r in roots:
        for top in ("System", "usr/lib"):
            for p in (r / top).rglob("*"):
                rel = str(p.relative_to(r))
                if rel not in seen and p.is_file() and not p.is_symlink():
                    seen.add(rel)
                    if p.suffix in ("", ".dylib", ".bundle"):
                        files.append(p)
    known = set()
    with concurrent.futures.ProcessPoolExecutor(int(os.environ.get("JOBS", "3"))) as pool:
        for own, _ in pool.map(image, files, chunksize=16):
            known.update(own)
        if os.environ.get("FILE"):
            for f in os.environ["FILE"].split(":"):
                own, sent = image(f)
                for n in sorted(set(sent) - known - set(own)):
                    print(f"{Path(f).name}\t{n}")
            return
    known |= asked()
    if os.environ.get("FACTS"):
        known |= {m[2] for m in json.loads(Path(os.environ["FACTS"]).read_text())["methods"]}
    apps = [json.loads(p.read_text()) for p in sorted(Path(sys.argv[1]).glob("*.json"))]
    wants = collections.defaultdict(list)
    for a in apps:
        family = "Chromium" if {"createCredentialRegistrationRequestWithChallenge:name:userID:", "sharedWiFiClient"} <= set(a["sent"]) else a["token"]
        for n in set(a["sent"]) - known - set(a["own"]):
            # a property that Core Data or the app declares is made at run time, and names with a dot or a leading "_TtC" are the app's own
            if re.fullmatch(r"[A-Za-z_][\w:]*", n):
                wants[n].append(family)
    wants = {n: sorted(set(a)) for n, a in wants.items()}
    least = int(os.environ.get("MIN", "3"))
    print(f"{len(files)} files, {len(known)} method names known; {sum(len(v) >= least for v in wants.values())} names that {least} apps or more send and nothing answers")
    for n, a in sorted(wants.items(), key=lambda i: (-len(i[1]), i[0])):
        if len(a) >= least:
            print(f"{len(a):3} {n:70} {' '.join(a[:8])}")


if __name__ == "__main__":
    main()
