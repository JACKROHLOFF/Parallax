#!/usr/bin/env python3
"""functions.py SURVEY > functions.tsv: how the recorder reads the values of C functions: NAME<TAB>TYPE CODES (the runtime's: what comes back, then each value). SURVEY is compat/survey.py's list of what the public
headers declare. Only functions of the frameworks that apps see results of; not the ones that are called a million times (reference counts, plain C)."""
import re, sys

FRAMEWORKS = set("CoreFoundation CoreGraphics CoreServices ApplicationServices Foundation AppKit CoreText ImageIO Security IOKit Carbon QuartzCore CoreVideo CoreAudio AudioToolbox Metal SystemConfiguration CFNetwork ColorSync "
                 "IOSurface DiskArbitration CoreMedia VideoToolbox JavaScriptCore QuickLook UniformTypeIdentifiers OpenDirectory IOBluetooth CoreWLAN Accessibility MediaAccessibility ServiceManagement UserNotifications".split())
LEAVE = re.compile(r"^(?:CFRetain|CFRelease|CFAutorelease|CFMakeCollectable|CFHash|CFEqual|CFGetTypeID|CFGetRetainCount|CF\w+GetTypeID|NS(?:Make|Equal|Width|Height|MaxX|MinX|Mid|Contains|Swap|Round)\w*|CG(?:Point|Rect|Size|Vector|AffineTransform)\w*|"
                   r"CFRangeMake|CFSwap\w*|CFConvert\w*|CFByteOrder\w*|CFStringGetCharacterFromInlineBuffer|\w+(?:Retain|Release)|OSAtomic\w*|OSSpin\w*|CMTime\w*|__\w+|NSLog\w*|CFAbsoluteTimeGetCurrent|CACurrentMediaTime|NSStringFrom(?:Class|Selector)|NSClassFromString|NSSelectorFromString|CFRunLoop\w*)$")
PLAIN = {"void": "v", "char": "c", "signed char": "c", "unsigned char": "C", "_Bool": "B", "short": "s", "unsigned short": "S", "int": "i", "unsigned int": "I", "long": "q", "unsigned long": "Q", "long long": "q",
         "unsigned long long": "Q", "float": "f", "double": "d", "id": "@", "Class": "#", "SEL": ":", "instancetype": "@"}
STRUCTS = {"CGPoint": "{CGPoint=dd}", "CGSize": "{CGSize=dd}", "CGVector": "{CGVector=dd}", "CGRect": "{CGRect={CGPoint=dd}{CGSize=dd}}", "CGAffineTransform": "{CGAffineTransform=dddddd}", "_NSRange": "{_NSRange=QQ}", "CFRange": "{CFRange=qq}",
           "NSEdgeInsets": "{NSEdgeInsets=dddd}", "NSDirectionalEdgeInsets": "{NSDirectionalEdgeInsets=dddd}", "Point": "{Point=ss}", "Rect": "{Rect=ssss}", "ProcessSerialNumber": "{ProcessSerialNumber=II}", "CATransform3D": "{CATransform3D=dddddddddddddddd}"}


def code(t):
    """The type code, None if the recorder couldn't read such a value."""
    t = re.sub(r"\b(?:const|volatile|restrict|_Nullable|_Nonnull|__strong|__unsafe_unretained|__autoreleasing|__kindof)\b", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    if "(^" in t:
        return "@?"
    if "(*" in t:
        return "^?"
    if t in PLAIN:
        return PLAIN[t]
    if t.startswith("enum "):
        return "i" if "*" not in t else "^i"
    if m := re.fullmatch(r"struct (\w+)", t):
        return STRUCTS.get(m[1])
    if m := re.fullmatch(r"(.*?) ?\*", t):
        inner = m[1].strip()
        if inner in ("char", "signed char"):
            return "*"
        if s := re.fullmatch(r"struct (\w+)", inner):
            return STRUCTS[s[1]].join(("^", "")) if s[1] in STRUCTS else f"^{{{s[1]}=}}"
        if inner == "void":
            return "^v"
        if "*" not in inner and "(" not in inner and "struct" not in inner and "union" not in inner and inner not in PLAIN and re.match(r"^[A-Z_]\w*(?:<.*>)?$", inner):
            return "@"  # a class
        got = code(inner)
        return "^" + got if got else "^v"
    if re.fullmatch(r"[A-Z]\w*<.*> \*?", t) or t.startswith("id<"):
        return "@"
    return None


def split(text):
    out, deep, at = [], 0, 0
    for i, c in enumerate(text):
        deep += c in "(<[" or -(c in ")>]")
        if c == "," and not deep:
            out.append(text[at:i])
            at = i + 1
    return out + [text[at:]]


seen = {}
for line in open(sys.argv[1], errors="replace"):
    p = line.rstrip("\n").split("\t")
    if p[0] != "F" or p[1] not in FRAMEWORKS or LEAVE.match(p[2]) or p[2] in seen:
        continue
    codes = [code(t) for t in split(p[3]) if t not in ("", "...")]
    if None in codes:
        codes = ["?"]
    if codes[1:] == ["v"]:
        codes = codes[:1]
    seen[p[2]] = "".join(codes)
for name, codes in sorted(seen.items()):
    print(f"{name}\t{codes}")
