# for crash.sh on an Intel computer: the address of the fault, the registers with what they point to, and the callers with their names.
import os, struct
text = open("/suite/stacks.gdb.py").read()
exec(text[:text.index("m = gdb.selected_inferior(); groups")])
m = gdb.selected_inferior(); rows = [l.split(None, 5) for l in open(f"/proc/{m.pid}/maps")]
gdb.execute("set pagination off"); gdb.execute("set confirm off")
def place(a):
    for l in rows:
        lo, hi = (int(x, 16) for x in l[0].split("-"))
        if lo <= a < hi: return f"{l[1]} {l[5].strip().split('/')[-1] if len(l) > 5 else 'memory'}+{a - lo + int(l[2], 16):#x}"
    return "nothing"
def reg(n): return int(gdb.parse_and_eval(f"(unsigned long)${n}"))
def words(a, n):
    try: return struct.unpack(f"<{n}Q", bytes(m.read_memory(a, 8 * n)))
    except gdb.error: return ()
try: a = int(gdb.parse_and_eval("$_siginfo._sifields._sigfault.si_addr")); print(f"FAULT at {a:#x}: {place(a)}; signal {int(gdb.parse_and_eval('$_siginfo.si_signo'))} code {int(gdb.parse_and_eval('$_siginfo.si_code'))}")
except gdb.error as e: print("FAULT somewhere:", e)
for n in "rax rbx rcx rdx rsi rdi r8 r9 r10 r11 r12 r13 r14 r15".split():
    v = reg(n); there = words(v, 4)
    print(f"  {n} {v:#x} {place(v)}" + (f": {' '.join(hex(w) for w in there)}" if there else ""))
    if n in ("rsi", "rdi"):  # a selector or a C string says its name
        try: s = bytes(m.read_memory(v, 60)).split(b"\0")[0]; s and s.isascii() and print("     ", s.decode())
        except gdb.error: pass
try: print(gdb.execute("x/6i $rip", to_string=True))
except gdb.error: print("there is no code at", hex(reg("rip")), "(a call of a function that isn't there)")
print("at", where(reg("rip")))
top = words(reg("rsp"), 1)
if top: print("top of the stack", where(top[0]))
fp = reg("rbp")
for _ in range(60):
    pair = words(fp, 2)
    if not pair: break
    print("  ", where(pair[1]))
    if pair[0] <= fp: break
    fp = pair[0]
if os.environ.get("FRAME"):  # FRAME=1: the words of the frame that died and of its caller's start
    lo, hi = reg("rsp"), reg("rbp") + 0x80
    for a in range(lo, min(hi, lo + 0x600), 32): print(f"  {a:#x} (rbp{a - reg('rbp'):+#x}):", " ".join(f"{w:#x}" for w in words(a, 4)))
