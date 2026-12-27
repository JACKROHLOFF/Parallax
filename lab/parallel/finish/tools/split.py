"""split.py PATCH: lists the hunks; split.py PATCH OUT 'file-suffix[:i,j]' ...: writes those hunks (numbered from 1 in each file) as a patch of their own."""
import re, sys
def read(p):
    files = []; cur = None
    for l in open(p, errors="surrogateescape"):
        if l.startswith("diff --git") : cur = None; pend = [l]; continue
        if l.startswith("--- ") and (cur is None or cur["done"]()):
            cur = {"head": [l], "hunks": [], "left": [0, 0]}; cur["done"] = lambda c=cur: c["left"] == [0, 0]; files.append(cur); continue
        if cur is None: continue
        if l.startswith("+++ ") and not cur["hunks"] and cur["left"] == [0, 0]: cur["head"].append(l); continue
        m = re.match(r"@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@", l)
        if m and cur["left"] == [0, 0]: cur["hunks"].append([l]); cur["left"] = [int(m[1] or 1), int(m[2] or 1)]; continue
        if cur["hunks"] and (cur["left"] != [0, 0] or l.startswith("\\")):
            cur["hunks"][-1].append(l)
            if l[0] in " -\n": cur["left"][0] -= 1
            if l[0] in " +\n": cur["left"][1] -= 1
    return files
name = lambda f: (f["head"][1] if "/dev/null" not in f["head"][1] else f["head"][0])[6:].split("\t")[0].strip()
if __name__ == "__main__":
    fs = read(sys.argv[1])
    if len(sys.argv) == 2:
        for f in fs:
            for i, h in enumerate(f["hunks"], 1): print(name(f), i, h[0].strip()[:110], sum(x[0] == "+" for x in h), sum(x[0] == "-" for x in h))
    else:
        out = open(sys.argv[2], "w", errors="surrogateescape")
        for want in sys.argv[3:]:
            suffix, _, which = want.partition(":"); got = [f for f in fs if name(f).endswith(suffix)]; assert len(got) == 1, (want, len(got)); f = got[0]
            ids = [int(x) for x in which.split(",")] if which else range(1, len(f["hunks"]) + 1)
            out.writelines(f["head"]); [out.writelines(f["hunks"][i - 1]) for i in ids]
