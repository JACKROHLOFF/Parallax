#!/usr/bin/env python3
"""everymethod.py HEADS OUT: every public method a public class should have, its own and those of the protocols it adopts, one "class ±method where" a line.

HEADS is the folder of what the public headers declare (factory/objc/heads.py). compat/asked/by-protocol.m then says which of them a system really has: run it on macOS
with DARLING_LIST=OUT to find the ones macOS itself doesn't answer to, take those away, and run it in Darling with what is left."""
import collections
import glob
import json
import sys

own, up, of, methods = collections.defaultdict(set), {}, collections.defaultdict(set), collections.defaultdict(set)
classes, protocols = set(), collections.defaultdict(set)


def names(entry):
    if entry["k"] in "+-":
        yield entry["k"] + entry["n"]
    elif entry["k"] == "p":
        sign, getter, setter = "-", entry["n"], "set" + entry["n"][:1].upper() + entry["n"][1:] + ":"
        for word in entry.get("is", []):
            if word == "class":
                sign = "+"
            elif word.startswith("getter="):
                getter = word[7:]
            elif word.startswith("setter="):
                setter = word[7:]
        yield sign + getter
        if "readonly" not in entry.get("is", []):
            yield sign + setter


for path in glob.glob(sys.argv[1] + "/*.json"):
    for d in json.load(open(path)).get("decls", []):
        if d["k"] in ("class", "category"):
            classes.add(d["n"])
            of[d["n"]].update(d.get("of", []))
            for entry in d.get("has", []):
                own[d["n"]].update((name, "own") for name in names(entry))
        elif d["k"] == "protocol":
            protocols[d["n"]].update(d.get("of", []))
            for entry in d.get("has", []):
                methods[d["n"]].update(names(entry))


def everything(protocol, seen):
    if protocol in seen:
        return
    seen.add(protocol)
    for name in methods[protocol]:
        yield name, protocol
    for more in protocols[protocol]:
        yield from everything(more, seen)


count = 0
with open(sys.argv[2], "w") as out:
    for name in sorted(classes):
        found = dict(own[name])
        for protocol in of[name]:
            for method, where in everything(protocol, set()):
                found.setdefault(method, where)
        for method, where in sorted(found.items()):
            count += 1
            print(name, method, where, file=out)
print(f"{count} methods of {len(classes)} classes")
