#!/usr/bin/env python3
"""empty.py HOLLOW OUT: which methods that do nothing in Darling (hollow.py's list) are meant to do nothing?
Asks Apple's public documentation (developer.apple.com, the pages' own data), which says "The default implementation does nothing" or "returns nil" where that is so.
OUT gets a line for each method that is documented: METHOD, empty | wanted | undescribed, and the words that say so. farm.py doesn't count what is meant to be empty as missing, and the
wanted ones are the work that is left. Pages are kept in LAB/docs-cache; nothing of them but the few words of the verdict goes into the repository."""
import collections, concurrent.futures, json, os, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

CACHE, SITE = Path(os.environ["LAB"]) / "docs-cache", "https://developer.apple.com/tutorials/data"
FRAMEWORKS = os.environ.get("FRAMEWORKS", "appkit foundation quartzcore coredata avfoundation avfaudio avkit corelocation coreimage webkit pdfkit scenekit spritekit gamecontroller mapkit usernotifications "
                            "contacts eventkit multipeerconnectivity storekit mediaplayer cloudkit coreml vision quartz imagekit authenticationservices safariservices gameplaykit metalkit "
                            "corebluetooth cryptotokenkit localauthentication networkextension passkit photokit screensaver applicationservices intents coreaudiokit iobluetooth coretext osakit preferencepanes").split()
# "The default implementation does nothing", "NSResponder's implementation returns nil", "The default value of this property is NO": an empty body answers just that.
NOTHING = r"(?:does (?:nothing|not do anything)|(?:simply |just )?returns (?:nil|NULL|NO|false|0|zero)\b|is empty|has no effect)"
EMPTY = re.compile(rf"(?:default|base|own|superclass|NS\w+(?:’s|'s)) (?:implementation|version|method|behavior)[^.]{{0,60}}? {NOTHING}|(?:default|initial) value (?:of|for) this property is (?:nil|NO|false|0)\b|"
                   rf"this method (?:does nothing|has no effect)\s*\.|should never be called|no longer (?:needed|necessary|used|supported|does anything|has any effect)", re.I)


def get(path, name):
    file = CACHE / name
    if not file.exists():
        try:
            with urllib.request.urlopen(f"{SITE}/{urllib.parse.quote(path, safe='/():,_-')}.json", timeout=40) as r:
                data = r.read()
        except urllib.error.HTTPError as e:
            data = json.dumps({"gone": e.code}).encode()
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
    return json.loads(file.read_bytes())


def words(x):
    if isinstance(x, list):
        return "".join(map(words, x))
    if not isinstance(x, dict):
        return ""
    if x.get("type") in ("text", "codeVoice"):
        return x.get("text") or x.get("code") or ""
    if x.get("type") == "reference":
        return x["identifier"].split("/")[-1]
    return words([x[k] for k in ("inlineContent", "content", "items", "abstract") if k in x]) + (" " if x.get("type") in ("paragraph", "heading", "aside") else "")


def methods(framework):
    """{'-[Class name:]': path}, from the index that the site's own list of contents is made of."""
    index, out = get(f"index/{framework}", f"index-{framework}.json"), {}

    def walk(nodes, owner):
        for n in nodes:
            path, title, kind = n.get("path") or "", n.get("title") or "", n.get("type")
            if owner and path and kind in ("method", "property", "init"):
                name = title.lstrip("+- ")
                more = name[:1].upper() + name[1:]
                names = [name] if ":" in name or kind != "property" else [name, f"set{more}:", f"is{more}"]
                for sign in title[0] if title[:1] in "+-" else "-+":
                    for one in names:
                        out.setdefault(f"{sign}[{owner} {one}]", path)
            walk(n.get("children", []), title if kind in ("class", "protocol") else owner)

    walk(index.get("interfaceLanguages", {}).get("occ") or [], None)
    return out


def main():
    hollow = [l.strip() for l in Path(sys.argv[1]).read_text().splitlines() if l and l[0] in "+-"]
    known = {}
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        for found in pool.map(methods, FRAMEWORKS):
            for k, v in found.items():
                known.setdefault(k, v)
        todo = [(m, known[m]) for m in hollow if m in known]
        pages = list(pool.map(lambda t: get(t[1].lstrip("/"), "pages/" + re.sub(r"[^\w.-]", "_", t[1]) + ".json"), todo))
    lines, count = [], collections.Counter()
    for (m, _), page in zip(todo, pages):
        text = words(page.get("abstract", [])) + " " + " ".join(words(s.get("content", [])) for s in page.get("primaryContentSections", []) if s.get("kind") == "content")
        old = any(p.get("deprecated") for p in (page.get("metadata") or {}).get("platforms", []) if p.get("name") == "macOS")
        text += " " + words(page.get("deprecationSummary", []))
        hit = EMPTY.search(text)
        if hit and "value" in hit[0] and re.match(r"-\[\w+ set", m):
            hit = None  # that something is NO at first is no reason to forget what it is set to
        verdict = "empty" if hit else "wanted" if len(text) > 30 else "undescribed"
        count[verdict] += 1
        lines.append(f"{m}\t{verdict}{' old' if old else ''}\t{re.sub(r'\s+', ' ', hit[0]).strip()[-70:] if hit else ''}")
    Path(sys.argv[2]).write_text("\n".join(sorted(lines)) + "\n")
    print(f"{len(hollow)} hollow methods, {len(todo)} documented by name: {dict(count)}")


main()
