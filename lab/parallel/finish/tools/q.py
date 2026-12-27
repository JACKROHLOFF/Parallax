"""q.py GROUP REGEX: macOS's answers of the WORK part for methods that match, with receiver and arguments (nothing of the proof parts)."""
import sys, re, os
sys.path[:0] = ["/root/lead/lab/parallel/eval", "/srv/work/lead/lab/parallel/bare"]; import lib
hidden = 0
for n, c in lib.calls(sys.argv[1]).items():
    if re.search(sys.argv[2], f"{c.sign}[{c.cls} {c.selector}]"):
        if lib.part(c) != "work": hidden += 1; continue
        print(n, "odd" if c.odd else "", f"{c.sign}[{c.cls} {c.selector}]", f"#{c.receiver}", ", ".join(x[:70] for x in c.arguments), "=>", (c.mac or "-")[:int(os.environ.get("W", 200))])
print(hidden, "more in the proof parts")
