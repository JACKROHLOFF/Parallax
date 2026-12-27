"""class_needs.py HEADERS...: writes a test program (to standard output) that asks the running system, class by class, for every method that the Objective-C categories in these headers declare.
For code that builds on private methods of the system's classes (OpenSwiftUI's Shims): a missing one stops an app only when it gets there. LOAD=library,... are loaded first."""
import os, re, sys
from pathlib import Path


def methods(body):
    """(is a class method, name) for each method and property"""
    for m in re.finditer(r"^\s*([-+])\s*\((.*?);", body, re.M | re.S):
        depth, bare = 0, ""
        for c in "(" + re.split(r"\b(?:OPENSWIFTUI_\w+|API_\w+|NS_\w+)\b", m[2])[0]:
            depth += (c == "(") - (c == ")")
            if not depth:
                bare += c if c != ")" else " "
        parts = re.findall(r"(\w*)\s*:", bare)
        name = "".join(x + ":" for x in parts) if parts else (re.findall(r"\w+", bare) or [""])[0]
        if name:
            yield m[1] == "+", name
    for m in re.finditer(r"@property\s*(\(([^)]*(?:\([^)]*\))?[^)]*)\))?\s*([^;]*);", body):
        how, what = m[2] or "", re.split(r"\b(?:OPENSWIFTUI_\w+|API_\w+|NS_\w+)\b", m[3])[0]
        block = re.search(r"\(\^\s*(?:\w+\s+)?(\w+)\)", what)
        name = block[1] if block else (re.findall(r"\w+", what) or [""])[-1]
        getter, setter = re.search(r"getter\s*=\s*(\w+)", how), re.search(r"setter\s*=\s*(\w+:)", how)
        own = bool(re.search(r"\bclass\b", how))
        yield own, getter[1] if getter else name
        if "readonly" not in how:
            yield own, setter[1] if setter else f"set{name[:1].upper()}{name[1:]}:"


rows = []
for h in sys.argv[1:]:
    text = re.sub(r"//[^\n]*|/\*.*?\*/", "", Path(h).read_text(errors="replace"), flags=re.S)
    text = re.sub(r"^#.*$", "", text, flags=re.M)
    for m in re.finditer(r"@interface\s+(\w+)\s*(\(\s*\w*\s*\)|:\s*\w+)?[^\n]*\n(.*?)@end", text, re.S):
        rows += [(m[1], own, name, Path(h).name) for own, name in methods(m[3])]
rows = sorted(set(rows))
print(f"""// CFLAGS: -framework Foundation -framework AppKit
// Written by class_needs.py: {len(rows)} methods that headers declare for the system's classes.
#import <Foundation/Foundation.h>
#include <dlfcn.h>
#include <objc/runtime.h>
#include <stdio.h>
static const struct {{ const char *class, *name, *header; int own; }} all[] = {{""")
for c, own, name, h in rows:
    print(f'    {{"{c}", "{name}", "{h}", {int(own)}}},')
print("};\nint main(void) {\n    int missing = 0;")
for l in filter(None, os.environ.get("LOAD", "").split(",")):
    print(f'    if (!dlopen("{l}", RTLD_NOW)) printf("%s\\n", dlerror());')
print("""    for (int i = 0; i < sizeof all / sizeof *all; i++) {
        Class c = objc_getClass(all[i].class);
        if (c && (all[i].own ? class_getClassMethod(c, sel_registerName(all[i].name)) : class_getInstanceMethod(c, sel_registerName(all[i].name))))
            continue;
        printf("%s%c[%s %s]  %s\\n", c ? "" : "NO CLASS ", all[i].own ? '+' : '-', all[i].class, all[i].name, all[i].header);
        missing++;
    }
    printf("%d of %d missing\\n", missing, (int) (sizeof all / sizeof *all));
    return 0;
}""")
