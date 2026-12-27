# for gdb -p: what the Intel half of an Intel program does: each thread's callers at its next HITS (6) system calls. The sources say
# where the translator keeps the Intel registers (struct emu_x86_64_state in src/startup/mldr/emu/emu_bridge.h).
import collections
text = open("/suite/stacks.gdb.py").read()
exec(text[:text.index("m = gdb.selected_inferior(); groups")].replace('INTEL = platform.machine() == "x86_64"', 'INTEL = True'))  # the names of the Intel half, on whatever computer
m = gdb.selected_inferior(); seen = collections.Counter(); hits = int(os.environ.get("HITS", "24"))
gdb.execute("set pagination off"); gdb.execute("set confirm off"); gdb.execute("handle all nostop noprint pass")
gdb.execute("break emu_linux_syscall_dispatch")
for _ in range(hits):
    try: gdb.execute("continue", to_string=True)
    except gdb.error as e: print("ended", e); break
    state = int(gdb.parse_and_eval("(unsigned long)$x0")); words = struct.unpack("<18Q", bytes(m.read_memory(state, 144)))
    names = os.environ.get("STATE", "rax rcx rdx rbx rsp rbp rsi rdi r8 r9 r10 r11 r12 r13 r14 r15 rip").split(); g = dict(zip(names, words))
    out = [f"call {g['rax']} ({g['rdi']:#x}, {g['rsi']:#x}, {g['rdx']:#x})", where(g["rip"])]
    try: out.append("top " + where(struct.unpack("<Q", bytes(m.read_memory(g["rsp"], 8)))[0]))
    except gdb.error: pass
    fp = g["rbp"]
    for _ in range(40):
        try: nxt, ra = struct.unpack("<QQ", bytes(m.read_memory(fp, 16)))
        except gdb.error: break
        out.append(where(ra))
        if "_sig_restorer" in out[-1]:  # behind it lies what the signal interrupted, as on Linux: ucontext, then siginfo
            uc = struct.unpack("<23Q", bytes(m.read_memory(fp + 16 + 40, 184))); r = dict(zip("r8 r9 r10 r11 r12 r13 r14 r15 rdi rsi rbp rbx rdx rax rcx rsp rip flags cs err trap mask cr2".split(), uc))
            out.append(f"INTERRUPTED at {where(r['rip'])} = {r['rip']:#x} trap {r['trap']} error {r['err']:#x} address {r['cr2']:#x} rsp {r['rsp']:#x} rax {r['rax']:#x} rdi {r['rdi']:#x}")
            for at in range(fp + 16 + 296, fp + 16 + 1100, 8):
                a, b = struct.unpack("<ii", bytes(m.read_memory(at, 8)))
                if a in (4, 5, 7, 8, 11) and b == 0 and 0 <= struct.unpack("<i", bytes(m.read_memory(at + 8, 4)))[0] < 0x90:
                    out.append(f"signal {a} code {struct.unpack('<i', bytes(m.read_memory(at + 8, 4)))[0]} address {(a := struct.unpack('<Q', bytes(m.read_memory(at + 16, 8)))[0]):#x} {where(a)} bytes {bytes(m.read_memory(a, 16)).hex(' ')}"); break
        if nxt <= fp: break
        fp = nxt
    seen[(gdb.selected_thread().ptid[1], tuple(out))] += 1
for (tid, stack), n in seen.most_common():
    print(f"THREAD {tid}: {n} times")
    for line in stack: print("   ", line)
