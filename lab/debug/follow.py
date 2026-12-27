"""For gdb (see "follow"): stops where a function of the app starts, then lists every call it makes, what came back and which way it
went, until it returns. Goes from "something fails" to the one call that fails without the app's source. Intel programs on an Intel
PC only.   FOLLOW=hex address in the program file   SKIP=times to let it pass first   IN=/MacOS/XUL   SHOW=*(int*)($rdx+0xc),..."""
import gdb,os
gdb.execute("set pagination off"); gdb.execute("set confirm off"); gdb.execute("set auto-solib-add off")
for s in "SIGSEGV SIGBUS SIGUSR1 SIGUSR2 SIGRTMIN SIG33 SIG34 SIG35 SIG36 SIG37".split():
    try: gdb.execute(f"handle {s} nostop noprint pass")
    except Exception: pass
pid=gdb.selected_inferior().pid
base=min(int(l.split("-")[0],16) for l in open(f"/proc/{pid}/maps") if l.rstrip().endswith(os.environ.get("IN","/MacOS/XUL")))
R=lambda r:int(gdb.parse_and_eval("$"+r))&(2**64-1)
name=lambda a: hex(a-base) if base<=a<base+0xc000000 else hex(a)
gdb.execute(f"hbreak *{base+int(os.environ['FOLLOW'],16):#x}")
for _ in range(int(os.environ.get("SKIP","0"))+1): gdb.execute("continue")
gdb.execute("delete"); gdb.execute("set scheduler-locking step"); sp=R("rsp"); print("FOLLOW in",name(R("pc")),"rdi",hex(R("rdi")),"rsi",hex(R("rsi")),"rdx",hex(R("rdx")),"rcx",hex(R("rcx")),"r8",hex(R("r8")))
for x in filter(None,os.environ.get("SHOW","").split(",")): print("FOLLOW value",x,int(gdb.parse_and_eval(x)))
for _ in range(4000):
    pc=R("pc"); i=gdb.selected_frame().architecture().disassemble(pc)[0]["asm"]
    if i.startswith("ret") and R("rsp")==sp: print("FOLLOW out rax",hex(R("rax"))); break
    if i.startswith("call"):
        a=[hex(R(r)) for r in ("rdi","rsi","rdx","rcx")]; gdb.execute("stepi",to_string=True); t=R("pc"); b=gdb.selected_inferior().read_memory(R("rsp"),8).tobytes(); ra=int.from_bytes(b,"little"); gdb.execute(f"tbreak *{ra:#x}",to_string=True); gdb.execute("continue",to_string=True)
        print("FOLLOW",name(pc),"calls",name(t),*a,"->",hex(R("rax")))
    else:
        gdb.execute("stepi",to_string=True)
        if i.startswith("j") and not i.startswith("jmp"): print("FOLLOW",name(pc),i.split()[0],"taken" if R("pc")!=pc+gdb.selected_frame().architecture().disassemble(pc)[0]["length"] else "not taken")
gdb.execute("detach"); gdb.execute("quit")
