"""names.py NM ROOT < lines with LIBRARY+0xOFFSET: adds the function's name (arm64 part)."""
import bisect, re, subprocess, sys
nm, root, seen = sys.argv[1], sys.argv[2], {}
for line in sys.stdin:
    m = re.match(r"\s+(/\S+)\+0x([0-9a-f]+)$", line)
    if m:
        lib, off = m[1], int(m[2], 16)
        if lib not in seen:
            rows = [l.split(None, 2) for l in subprocess.run([nm, "-arch", "arm64", "-n", root + lib], capture_output=True, text=True).stdout.splitlines()]
            rows = [(int(r[0], 16), r[2]) for r in rows if len(r) == 3 and r[1] in "tT"]; seen[lib] = rows
        rows = seen[lib]; i = bisect.bisect_right(rows, (off, "~")) - 1
        line = f"   {lib.split('/')[-1]} {rows[i][1]}+{off - rows[i][0]:#x}\n" if i >= 0 else line
    print(line, end="")
