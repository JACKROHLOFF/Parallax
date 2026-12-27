#!/usr/bin/env python3
"""table.py FACTS > src/external/corefoundation/DarlingDocumentedMethods.inc: every method that macOS's public classes and protocols have, with the kinds of its values, 8 bytes each.
Darling's message forwarding looks here when nothing answers a message: if a Mac has the method, the program gets an empty answer of the right kind (a number 0, an empty rectangle, nil)
and the gap is reported, and it isn't ended by an exception that it would never see on a Mac. See facts.py for where the facts come from.

An entry is the upper 52 bits of a hash (64-bit FNV-1a) of "-Class selector" or "+Class selector", then 12 bits that number the types."""
import json, sys

CODE = {"v": "v", "b": "B", "i1": "c", "i2": "s", "i4": "i", "i8": "q", "f4": "f", "f8": "d", "id": "@", "cls": "#", "sel": ":", "ptr": "^v"}
SIZE = {"b": 1, "i1": 1, "i2": 2, "i4": 4, "i8": 8, "f4": 4, "f8": 8}


def code(kind):
    if not kind.startswith("{"):
        return CODE.get(kind, "")
    inside, out, at = kind[1:-1], "", 0
    while at < len(inside):
        k = next((k for k in ("ptr", "cls", "sel", "id", "i1", "i2", "i4", "i8", "f4", "f8", "b") if inside.startswith(k, at)), None)
        if not k:
            return ""
        out += CODE[k]
        at += len(k)
    return "{?=" + out + "}"


def fnv(text):
    h = 14695981039346656037
    for b in text.encode():
        h = (h ^ b) * 1099511628211 & 0xFFFFFFFFFFFFFFFF
    return h


facts = json.load(open(sys.argv[1]))
real = {k: v[0] for k, v in facts["classes"].items()}
protocol = {"NSObjectProtocol": "NSObject", "NSAccessibilityElementProtocol": "NSAccessibilityElement", "NSTextAttachmentCellProtocol": "NSTextAttachmentCell"}
table, numbers, types = {}, {}, []
for owner, sign, selector, back, args, _, is_protocol, optional in facts["methods"]:
    if optional or not code(back):
        continue
    t = code(back) + "@:" + "".join(code(a) or "^v" for a in args)
    if t not in numbers:
        numbers[t] = len(types)
        types.append(t)
    key = fnv(f"{sign}{real.get(owner, protocol.get(owner, owner))} {selector}") >> 12
    table.setdefault(key, numbers[t])
assert len(types) <= 4096, len(types)
print("// Made by lab/compat/shape/table.py from the generated bindings of objc2 (github.com/madsmtm/objc2, by Mads Marquart and contributors; MIT, Apache 2.0 or Zlib),")
print("// which describe the interfaces of Apple's public SDK. Facts only: which class has which method, and the kinds of its values. Don't edit.")
print(f"static const char *const DarlingDocumentedTypes[{len(types)}] = {{")
print("\n".join(f'"{t}",' for t in types))
print("};")
print(f"static const uint64_t DarlingDocumentedMethods[{len(table)}] = {{")
rows = [f"0x{k << 12 | n:016x}" for k, n in sorted(table.items())]
print("\n".join(",".join(rows[i:i + 8]) + "," for i in range(0, len(rows), 8)))
print("};")
print(f"{len(table)} methods, {len(types)} kinds of types", file=sys.stderr)
