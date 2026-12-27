# for gdb -p: every thread's callers, also inside Mac libraries, on ARM and Intel. Shows threads with the same stack once, the first thread first.
# (Until 26 December 2026 it knew only ARM's registers: 71 times an app without a window was asked what it waits for, and the answer was a Python error.)
import bisect, collections, gdb, os, platform, re, struct, subprocess
INTEL = platform.machine() == "x86_64"
CPU, ARCH = (0x1000007, "x86_64") if INTEL else (0x100000c, "arm64")
pid = gdb.selected_inferior().pid
maps = [l.split(None, 5) for l in open(f"/proc/{pid}/maps")]
maps = [([int(x, 16) for x in m[0].split("-")], int(m[2], 16), m[5].strip() if len(m) > 5 else "?") for m in maps]
known = {}
def symbols(name):
    if name not in known:
        # Darling's own files are seen under another name inside its Mac folder
        path = next((p for p in (name, os.environ.get("REAL_DARLING", "") + "/opt/libexec/darling" + name, os.environ.get("DPREFIX", "") + name, f"/proc/{pid}/root{name}") if os.path.isfile(p)), name)
        base, found = 0, []
        try:
            d = open(path, "rb").read(4096)
            if d[:4] == b"\xca\xfe\xba\xbe":
                for i in range(struct.unpack(">I", d[4:8])[0]):
                    c, _, o, s, _ = struct.unpack(">5I", d[8 + 20 * i:28 + 20 * i])
                    if c == CPU: base = o
            for args in (["llvm-nm", "-arch", ARCH, "-n", path], ["nm", "-n", path], ["nm", "-Dn", path]):
                for l in subprocess.run(args, capture_output=True, text=True).stdout.splitlines():
                    q = l.split(None, 2)
                    if len(q) == 3 and q[1] in "tTwW": found.append((int(q[0], 16), q[2]))
                if found: break
        except OSError: pass
        found.sort(); low = found[0][0] & ~0xffffffff if found else 0
        known[name] = (base, low, [f[0] for f in found], [f[1] for f in found])
    return known[name]
def where(a):
    for (lo, hi), off, path in maps:
        if lo <= a < hi:
            base, low, at, names = symbols(path) if path.startswith("/") else (0, 0, [], [])
            o = a - lo + off; i = bisect.bisect_right(at, o - base + low) - 1
            return f"{path.split('/')[-1][:34]:34} " + (f"{names[i]}+{o - base + low - at[i]:#x}" if i >= 0 else hex(o))
    return hex(a)
m = gdb.selected_inferior(); groups = collections.defaultdict(list)
for t in m.threads():
    t.switch(); r = lambda n: int(gdb.parse_and_eval(f"(unsigned long)${n}"))
    if INTEL:  # a system call or a small function may have no frame of its own: then who called stands on top of the stack
        out, fp, top = [where(r("rip"))], r("rbp"), r("rsp")
        try: above = struct.unpack("<Q", bytes(m.read_memory(top, 8)))[0]
        except gdb.error: above = 0
        if "+" in where(above) and any(lo <= above < hi for (lo, hi), _, path in maps if path.startswith("/")): out.append(where(above) + "  (top of the stack)")
    else: out, fp = [where(r("pc")), where(r("x30"))], r("x29")
    signal = False
    for _ in range(int(os.environ.get("DEEP", "26"))):
        try: nxt, ra = struct.unpack("<QQ", bytes(m.read_memory(fp, 16)))
        except gdb.error: break
        if ra: out.append(where(ra & 0xffffffffffff))
        if not INTEL and len(out) > 1 and "_sig_restorer" in out[-1]: signal = True
        elif signal:  # fp is the record the kernel put behind the registers it saved: where was the thread, and with what?
            signal = False; low = bytes(m.read_memory(fp - 0x1800, 0x1800)); at = low.rfind(struct.pack("<QQ", nxt, ra))
            if at > 240:
                regs = struct.unpack("<34Q", low[at - 240:at - 240 + 34 * 8]); out.append(f"INTERRUPTED at {where(regs[33])} address {struct.unpack('<Q', low[at - 240:at - 232])[0]:#x} " + " ".join(f"x{i}={v:#x}" for i, v in enumerate(regs[1:32])))
        if nxt <= fp: break
        fp = nxt
    groups[tuple(out)].append(t.ptid[1])
for stack, ids in sorted(groups.items(), key=lambda g: (pid not in g[1], g[1])):
    print("THREAD", ids)
    for line in stack: print("   ", line)
