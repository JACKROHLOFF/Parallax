import sys,re; sys.path.insert(0,'/srv/lab/bugs'); from result import *
L={}
for f in ('stress1.log','stress2.log'):
    p=Path('/srv/lab/bugs')/f
    if p.exists():
        for l in p.read_text().splitlines():
            if m:=re.match(r'(\w+) +(\d+) of (\d+) failed',l): L[m[1]]=l.rstrip()[:230]
M={'kqueue-fork-deadlock':('kevent_beside_fork','spawn_storm'),'child-exit-lost':('exit_source_late',),'objc-cache-freed-in-use':('objc_race','thread_state_running'),'fork-waits-for-ever':('fork_group_signal','spawn_beside_fork'),'rwlock-freezes':('rwlock_signals',),'mach-reply-memory-signal':('task_threads_signals','signal_storm'),'thread-leaves-stack-and-port':('thread_churn','thread_leftovers','thread_names'),'perform-out-of-order':('queue_storm',),'remap-shares-with-child':('memory_storm',),'join-own-stack':('join_own_stack',)}
for s,ts in M.items():
    if 'status: new' not in (B/f'runtime-{s}.md').read_text() or not all(t in L for t in ts): continue
    result('runtime-'+s,'confirmed',f"Command: `python3 run.py stress {' '.join(ts)} -n 5` in `runtime/` (branch `claude/research-runtime`). What it printed, failed runs of all runs:\n\n```\n"+'\n'.join(L[t] for t in ts)+"\n```\n\nA run without the line `END` counts as failed: it crashed (\"no end\", code 138 or 139 is a crash) or stood still for 20 seconds."); print(s)
