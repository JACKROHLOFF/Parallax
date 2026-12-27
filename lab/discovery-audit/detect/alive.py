"""Asks Darling's own compiled classes, running in parallel/bare, whether they answer a message. No reading of macros and inheritance can be wrong then. Needs BARE, TREE and WORK, the tree compiled; else None."""
import os, subprocess
from pathlib import Path

ASK = r"""#import <Cocoa/Cocoa.h>
#import <objc/runtime.h>
int main(int c, char **v) { @autoreleasepool { char l[2000]; FILE *f = fopen(v[1], "r"); while (f && fgets(l, sizeof l, f)) { char *k = strtok(l, "\t\n"), *s = strtok(NULL, "\t\n"); if (!k || !s) continue; Class x = objc_getClass(k); if (!x) { printf("%s\t%s\tno class\n", k, s); continue; }
  printf("%s\t%s\t%s\n", k, s, (*s == '+' ? class_getClassMethod(x, sel_registerName(s + 1)) : class_getInstanceMethod(x, sel_registerName(s + 1))) ? "has" : "lacks"); } fflush(stdout); _exit(0); } }
"""


def answers(pairs):
    """{(class, "-selector:"): "has", "lacks" or "no class"}"""
    if not all(os.environ.get(k) for k in ("BARE", "TREE", "WORK")): return None
    d = Path(os.environ["WORK"]) / "t"; d.mkdir(exist_ok=True); (d / "alive.m").write_text(ASK); home = Path(os.environ["WORK"]) / "root/tmp"; home.mkdir(parents=True, exist_ok=True); ask = home / "alive.txt"; ask.write_text("".join(f"{c}\t{s}\n" for c, s in pairs))
    for name in ("/tmp/alive.txt", str(ask)):
        r = subprocess.run([str(Path(os.environ["BARE"]) / "run.sh"), str(d / "alive.m"), name], capture_output=True, text=True, timeout=60).stdout
        if r.strip(): return {(c, s): a for c, s, a in (l.split("\t") for l in r.splitlines() if l.count("\t") == 2)}
    return None
