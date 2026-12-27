"""For gdb (see "crash"): waits for a crash, then names the place, the registers and the callers, also inside Mac libraries, which gdb
doesn't know. Intel and ARM; tried on Intel only."""
import gdb,re,os,subprocess
HERE=os.path.dirname(os.path.abspath(__file__)); ARM=os.uname().machine=="aarch64"
def name(path,off):
    try: return subprocess.run(["python3",HERE+"/where.py",path,hex(off)],env={**os.environ,"ARCH":"arm64" if ARM else "x86_64"},capture_output=True,text=True,timeout=60).stdout.strip().split(" ",2)[-1]
    except Exception as e: return str(e)
def frames():
    pid=gdb.selected_inferior().pid
    maps=[l.split(None,5) for l in open(f"/proc/{pid}/maps")]
    def where(a):
        for m in maps:
            lo,hi=[int(x,16) for x in m[0].split('-')]
            if lo<=a<hi:
                p=m[5].strip() if len(m)>5 else '?'; o=a-lo+int(m[2],16)
                return f"{p.split('/')[-1]} {o:#x} [{m[1]}] "+(name(p,o) if p.startswith(os.environ.get('DEVDIR','/home')) or 'libexec/darling' in p else '')
        return '?'
    r=lambda n:int(gdb.parse_and_eval(f"(unsigned long)${n}"))
    pc,sp,fp=("pc","sp","x29") if ARM else ("rip","rsp","rbp"); print("INFERIOR",pid,pc,hex(r(pc)),where(r(pc)))
    for n in ("x0 x1 x2 x3 x4 x5 x8 x19 x20 x21 x30 sp" if ARM else "rax rbx rcx rdx rsi rdi r8 r9 r12 r14 r15 rsp").split(): print(n,hex(r(n)),end=' ')
    print()
    bp=r(fp); m=gdb.selected_inferior()
    try:
        for t in re.findall(rb"[ -~]{16,}", bytes(m.read_memory(r(sp),2048)))[:4]: print("SAYS",t.decode()[:300])
    except Exception as e: print(e)
    top=r('x30') if ARM else int.from_bytes(bytes(m.read_memory(r('rsp'),8)),'little'); print("returns to",hex(top),where(top))
    for i in range(40):
        try: d=bytes(m.read_memory(bp,16))
        except Exception as e: print(e); break
        nb,ra=int.from_bytes(d[:8],'little'),int.from_bytes(d[8:],'little')
        print("#%d"%i,hex(ra),where(ra))
        if nb<=bp: break
        bp=nb
got=[]
def stop(e):
    if isinstance(e,gdb.SignalEvent) and e.stop_signal in ("SIGSEGV","SIGILL","SIGTRAP","SIGABRT","SIGBUS"): got.append(1)
gdb.events.stop.connect(stop)
for n in range(200):
    gdb.execute("continue")
    if got: break
    live=[i for i in gdb.inferiors() if i.pid]
    if not live: break
    gdb.execute(f"inferior {live[0].num}")
if got:
    frames(); gdb.execute("x/10i $pc"); gdb.execute("x/8gx $sp")
for i in gdb.inferiors():
    if i.pid: gdb.execute(f"kill inferiors {i.num}")
