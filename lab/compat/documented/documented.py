#!/usr/bin/env python3
"""documented.py: how much of what Apple documents does Darling have? Apple's public documentation has one index file per framework, with every class, method, property, function and constant.
documented.py index FOLDER FRAMEWORK...      fetches the indexes that are not in FOLDER yet
documented.py list FOLDER FRAMEWORK... > documented.tsv      kind, framework, class, name: what documented.m asks the running system for
documented.py report FOLDER ANSWERS [NEEDS]  ANSWERS: what documented.m printed. NEEDS: the surveyed apps (demand/fetch.py), to rank what is missing by the apps that use it. TOP=100: one list over all frameworks
Nothing of the documentation's text is kept in the repository, only counts."""
import collections, concurrent.futures, http.client, json, os, re, sys, time, urllib.request
from pathlib import Path


def fetch(folder, name):
    file = folder / f"{name.lower()}.json"
    if not file.exists():
        address = f"https://developer.apple.com/tutorials/data/index/{name.lower()}"
        for attempt in range(5):  # some of these are cut off half way
            try:
                text = urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": "curl/8"}), timeout=50).read()
                json.loads(text)
                break
            except (OSError, http.client.HTTPException, ValueError) as e:
                if attempt == 4 or getattr(e, "code", 0) == 404:
                    return f"{name}: {e}"
                time.sleep(2 ** attempt)
        file.write_bytes(text)
    return f"{name}: {file.stat().st_size}"


def entries(folder, name, language="occ"):
    """(kind, class or protocol or "", name) of everything in a framework's index"""
    found, seen = [], set()

    def walk(node, owner, owner_kind):
        kind, title, path = node.get("type"), node.get("title", ""), node.get("path", "")
        if kind in ("class", "protocol"):
            owner, owner_kind = title.split()[0].split("<")[0], kind
        key = (kind, owner, title, path)
        if kind in ("class", "protocol", "method", "property", "init", "func", "var") and key not in seen:
            seen.add(key)
            found.append((kind, owner_kind, owner if kind in ("class", "protocol", "method", "property", "init") else "", title))
        for child in node.get("children", []):
            walk(child, owner, owner_kind)

    data = json.loads((folder / f"{name.lower()}.json").read_text())
    for node in data["interfaceLanguages"].get(language, []):
        walk(node, "", "")
    return found


def lines(folder, names):
    for name in names:
        for kind, owner_kind, owner, title in entries(folder, name):
            if kind == "class":
                yield "class", name, owner, owner
            elif kind in ("method", "init") and owner_kind == "class":
                m = re.match(r"([-+])\s*(\S+)$", title)
                if m:
                    yield "class method" if m[1] == "+" else "method", name, owner, m[2]
            elif kind == "property" and owner_kind == "class" and re.fullmatch(r"\w+", title):
                yield "property", name, owner, title
            elif kind == "func" and re.fullmatch(r"\w+", title):
                yield "function", name, "", title
            elif kind == "var" and re.fullmatch(r"\w+", title):
                yield "constant", name, "", title


def report(folder, answers, needs=None):
    users = collections.defaultdict(set)
    if needs:
        for file in Path(needs).glob("*.json"):
            app = json.loads(file.read_text())
            for name in set(app.get("sent", ())) - set(app.get("own", ())):
                users[name].add(file.stem)
            for part in ("hard", "weak"):
                for names in app.get(part, {}).values():
                    for name in names:
                        users[name.replace("_OBJC_CLASS_$_", "").removeprefix("_")].add(file.stem)
    total, lost = collections.Counter(), collections.defaultdict(list)
    for line in Path(answers).read_text(errors="replace").splitlines():
        part = line.split("\t")
        if len(part) != 5 or part[0] not in ("has", "lacks"):
            continue
        total[part[2]] += 1
        if part[0] == "lacks":
            lost[part[2]].append(part[1:])
    owners = collections.defaultdict(set)
    for line in Path(answers).read_text(errors="replace").splitlines():
        part = line.split("\t")
        if len(part) == 5 and part[3]:
            owners[part[4]].add(part[3])

    def apps(entry):
        """Apps that surely or probably mean this one. Many classes share short names, so those count only in apps that name the class too."""
        kind, _, owner, title = entry
        found = users.get(title, set()) | (users.get(f"set{title[:1].upper()}{title[1:]}:", set()) if kind == "property" else set())
        distinct = ":" in title and len(owners[title]) == 1 or len(owners[title]) == 1 and len(title) > 14
        return found if kind == "class" or not owner or distinct else found & users.get(owner, set())

    if os.environ.get("TOP"):
        everything = [(len(apps(m)), m) for part in lost.values() for m in part]
        for count, (kind, framework, owner, title) in sorted(everything, key=lambda x: (-x[0], x[1]))[: int(os.environ["TOP"])]:
            print(f"{count:4}  {framework:18} {kind:12} {owner + ' ' if owner and owner != title else ''}{title}")
        return
    for name in sorted(total, key=lambda n: -len(lost[n])):
        missing = lost[name]
        classes = {m[2] for m in missing if m[0] == "class"}
        print(f"{name}: has {100 * (total[name] - len(missing)) / total[name]:.0f}% of {total[name]} ({len(missing)} missing, {len(classes)} classes)")
        ranked = sorted(missing, key=lambda m: (-len(apps(m)), m[2], m[3]))
        for kind, _, owner, title in ranked[: int(os.environ.get("SHOW", "12"))]:
            print(f"   {len(apps((kind, name, owner, title))):3} apps  {kind:12} {owner + ' ' if owner else ''}{title}")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    where = Path(sys.argv[2])
    if sys.argv[1] == "index":
        where.mkdir(parents=True, exist_ok=True)
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            print("\n".join(pool.map(lambda n: fetch(where, n), sys.argv[3:])))
    elif sys.argv[1] == "list":
        for line in dict.fromkeys(lines(where, sys.argv[3:])):
            print("\t".join(line))
    elif sys.argv[1] == "report":
        report(where, sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
