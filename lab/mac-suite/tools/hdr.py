"""hdr.py: every "//  ID:" line in our OpenSwiftUI must stand in the same file upstream (our base or branch upstream-all), as these lines state
where a file's knowledge came from. Prints the ones that don't; nothing when all is well."""
import os, re, subprocess
W = os.environ["O"]; P = W.replace("darling-work", "darling-patched"); LAB = os.environ["LAB"]
ID = re.compile(r"^//  ID: .*$", re.M)
known = {}
out = subprocess.run(["git", "-C", LAB + "/upstream-watch/osui", "grep", "-hE", "^//  ID: ", "upstream-all", "--", "Sources"], capture_output=True, text=True).stdout
upstream = {l.strip() for l in out.splitlines()}
for core in (W, W + "Core"):
    for d, _, fs in os.walk(core):
        for f in fs:
            if not f.endswith(".swift"): continue
            a = os.path.join(d, f); b = a.replace("darling-work", "darling-patched")
            ids = ID.findall(open(a).read()); old = ID.findall(open(b).read()) if os.path.exists(b) else []
            for i in ids:
                if i.strip() not in upstream and i not in old: print("NOT UPSTREAM", a[len(W):], i)
            for i in old:
                if i not in ids and i.strip() in upstream and os.path.exists(b): print("LOST", a[len(W):], i)
