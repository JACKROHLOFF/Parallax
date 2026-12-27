# for crash.sh: the address of the fault, what is mapped there, the registers, and the names of the classes the registers' objects have.
import gdb, os
m = gdb.selected_inferior(); maps = [l.split(None, 5) for l in open(f"/proc/{m.pid}/maps")]
def place(a):
    for l in maps:
        lo, hi = (int(x, 16) for x in l[0].split("-"))
        if lo <= a < hi: return f"{l[1]} {l[5].strip().split('/')[-1] if len(l) > 5 else 'memory'}+{a - lo + int(l[2], 16):#x}"
    return "nothing"
def reg(n):
    for _ in range(2):  # the first look at the registers can fail over SVE, which these processors lack
        try: return int(gdb.parse_and_eval(f"(unsigned long)${n}"))
        except gdb.error: pass
    return 0
reg("pc")
try: a = int(gdb.parse_and_eval("$_siginfo._sifields._sigfault.si_addr")); print(f"FAULT at {a:#x}: {place(a)}; signal {int(gdb.parse_and_eval('$_siginfo.si_signo'))} code {int(gdb.parse_and_eval('$_siginfo.si_code'))}")
except gdb.error as e: print("FAULT somewhere:", e)
for i in range(29): v = reg(f"x{i}"); print(f"  x{i} {v:#x} {place(v)}")
print(gdb.execute("x/6i $pc-12", to_string=True))
