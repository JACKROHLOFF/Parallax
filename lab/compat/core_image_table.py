"""core_image_table.py MACOS OUT: writes Core Image's table of filters (CIFilterTable.m) from what macOS answered to asked/core-image-values.m:
names, categories and parameters with their classes, types, defaults and limits, as -[CIFilter attributes] gives them."""
import lzma
import math
import sys

COPYRIGHT = """/*
 This file is part of Darling.

 Copyright (C) 2026 Darling Developers

 Darling is free software: you can redistribute it and/or modify
 it under the terms of the GNU General Public License as published by
 the Free Software Foundation, either version 3 of the License, or
 (at your option) any later version.

 Darling is distributed in the hope that it will be useful,
 but WITHOUT ANY WARRANTY; without even the implied warranty of
 MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 GNU General Public License for more details.

 You should have received a copy of the GNU General Public License
 along with Darling.  If not, see <http://www.gnu.org/licenses/>.
*/
"""


def number(text):
    """Angles were printed with six digits: 3.14159 is pi"""
    try:
        value = float(text)
    except ValueError:
        return None
    if value and "." in text:
        for part in (1, 2, 3, 4, 6, 8):
            n = round(value / math.pi * part)
            if n and "%g" % (math.pi * n / part) == text:
                return repr(math.pi * n / part)
    return text


def value(text):
    if text == "nil" or text == "__NSCFType" or text == "36 bytes":
        return ""  # a colour space and a table of curves: whoever uses them has to give them for now
    if text == "NSAffineTransform":
        return "identity"
    if text == "128 bytes":
        return "cube"
    if text.startswith("rgba("):
        return text[5:-1]
    if text.startswith("["):
        return " ".join(number(part) or part for part in text[1:-1].split())
    return number(text) or text


def main(answers, out):
    filters, system = {}, ""
    for line in lzma.open(answers, "rt"):
        parts = [part.strip() for part in line.rstrip("\n").split("|")]
        if line.startswith("macOS"):
            system = line.split(",")[0].replace("Version ", "")
        elif line.startswith("filter "):
            filters[parts[0][7:]] = (parts[1], parts[2].replace("CICategory", ""), [])
        elif line.startswith("key "):
            _, name, key = parts[0].split()
            assert key.startswith("input"), key
            fields = [key[5:], parts[1], parts[2].replace("CIAttributeType", "").replace("nil", "")] + [value(p) for p in parts[3:9]]
            assert not any(":" in f or ";" in f for f in fields), fields
            filters[name][2].append(":".join(fields).rstrip(":"))
    order = {"Image": 0, "BackgroundImage": 1, "TargetImage": 2, "MaskImage": 3, "Mask": 3, "Center": 4}
    with open(out, "w") as f:
        f.write(COPYRIGHT + f"""
// The built-in filters: name, title, categories and parameters. Every parameter: its name without "input", the class of its value, its
// type, its default, the value that changes nothing, least, most, and the least and most of a slider; what is empty isn't given.
// Source: the attributes of all built-in filters, asked of {system} by a program of our own through -[CIFilter attributes].
// Which function works a filter out stands in the CIFilters...m files.

#import "CIEngine.h"

const CIFilterDescription CIFilterTable[] = {{
""")
        for name, (title, categories, keys) in sorted(filters.items()):
            keys.sort(key=lambda k: (order.get(k.split(":")[0], 9), k))
            f.write(f'    {{"{name}", "{title}", "{categories}",\n')
            f.write("".join(f'     "{k}{";" if k != keys[-1] else ""}"\n' for k in keys) or '     ""\n')
            f.write("    },\n")
        f.write("    {NULL}};\n")
    print(len(filters), "filters")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
