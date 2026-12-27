import sys; sys.path.insert(0,'/srv/lab/bugs'); from result import *
T=Path('/srv/lab/bugs'); soak={l.split()[0]:l for l in (T/'soak.log').read_text().splitlines()}
def so(s,names,extra=''):
    result('runtime-'+s,'confirmed',f"Command: `python3 soak/soak.py run OUT.json {' '.join(names)}` in `runtime/` (branch `claude/research-runtime`). Each operation runs in two or three lengths (from 1,000 or 2,000 rounds up); what stays must grow with them. What is left for each 1,000 rounds:\n\n```\n"+'\n'.join(soak[n].rstrip() for n in names)+"\n```\n"+extra)
so('file-handles-never-closed',['file-handle','pipe','nstask']); so('json-never-freed',['json']); so('nsthread-attributes',['nsthread'],"\n1,000 stacks and port names stay, 4 KB each. That `setStackSize:` does nothing was read in the source, not run; that apps crash by it is a hypothesis."); so('exception-text-leaks',['exception'])
sp={l[:33].strip():l.rstrip() for l in (T/'speedshow.txt').read_text().splitlines()}
def pr(s,names,extra=''):
    result('runtime-'+s,'confirmed',f"Command: `python3 speed/speed.py run OUT.json`, then `show` (5 rounds, the same program on Linux beside it). Microseconds: median, lowest, highest, Linux, times as long:\n\n```\n"+'\n'.join(sp[n] for n in names)+"\n```\n"+extra)
pr('munmap-asks-server',['mmap touch munmap','spawn true and wait'],"\nThe count of questions to the server (170 of 283 at a start) is from `strace` earlier the same day and wasn't repeated."); pr('signal-price',['signal to itself']); pr('missing-file-price',['stat, no such file','stat'],"\nThe number of system calls (nine) is from `strace` earlier the same day.")
n=(T/'nsport.log').read_text().split('END')[0].strip().splitlines()
result('runtime-ended-port-stays','confirmed',"Command: `bash guest.sh build soak/nsport.m` and `guest.sh run`, 3 runs, 200 rounds of each line. After `invalidate` 200 to 208 of 200 ports are left in every run (the few more belong to the program itself):\n\n```\n"+'\n'.join(n[:2])+"\n```")
