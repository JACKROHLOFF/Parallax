#!/usr/bin/env python3
"""surface.py SOURCE [NEEDS]: what is behind the kernel boundary of this Darling, entry by entry. The name-based tools (compat/demand, compat/shape) stop at the C function: every function of
libsystem_kernel is there, so they call it present. What happens below is read here from the source itself:
  the BSD syscall table against XNU's syscalls.master, the mach trap table against syscall_sw.c, the MIG routines against darlingserver's duct-tape, and, one level deeper, the flags, commands, options and
  flavors that XNU's headers define against the ones that Darling's code mentions.
SOURCE is the Darling tree, NEEDS a folder of needs/*.json (compat/demand): then every entry gets the apps that import a function that leads there.
Writes surface.json beside itself (OUT=file), and a summary to stdout.   CLASS=silent (or another class), KIND=..., TOP=n: list entries; FAIL_ON=n: exit code 1 if more than n silent entries (for a watchman)

Classes, the worst first:
  silent       it answers "done" (or a made-up value) and did nothing, or drops what was asked for without a word
  partly       it does the main thing; the evidence says what is left out
  fails        there is code, and all it does is fail (whether it logs or not)
  missing      not in the table or not handled: ENOSYS, EINVAL, ENOTTY, KERN_INVALID_ARGUMENT ... an app can notice
  accepted     a hint, or a facility that is off here as it can be off on a Mac: doing nothing is a correct answer
  done         there is code that does it. That is no proof that it does it right: contract.c asks
"apps" is left out where it would be the same long list a thousand times (what is done, single sysctl names, ioctls, socket options, fcntl commands); FULL=1 writes it everywhere.
"app_count" of a flag or an option is that of the function that carries it: an upper bound, since imports don't say which flags an app passes."""
import collections, functools, json, os, re, sys
from pathlib import Path

if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
    sys.exit(__doc__)
SRC = Path(sys.argv[1])
XNU = SRC / "src/external/xnu"
EMU = XNU / "darling/src/libsystem_kernel/emulation"
SRV = SRC / "src/external/darlingserver/duct-tape"
KQ = SRC / "src/external/libkqueue/src"
rel = lambda p: str(Path(p).relative_to(SRC))


@functools.lru_cache(None)
def raw(path):
    try:
        return Path(path).read_text(errors="replace")
    except FileNotFoundError:
        return ""


@functools.lru_cache(None)
def code(path):
    """The text with comments and '#if 0' halves blanked out; the lines keep their numbers."""
    blank = lambda m: re.sub(r"[^\n]", " ", m[0])
    text = re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"', lambda m: m[0] if m[0][0] == '"' else blank(m), raw(path), flags=re.S)
    out, off = [], []  # off: one entry for every open #if, True while in a half that is never compiled
    for line in text.split("\n"):
        d = re.match(r"\s*#\s*(if|ifdef|ifndef|else|elif|endif)\b\s*(.*)", line)
        if d and d[1].startswith("if"):
            off.append(d[1] == "if" and d[2].strip() == "0")
        elif d and d[1] == "endif" and off:
            off.pop()
        elif d and d[1] == "else" and off and off[-1] is not None:
            off[-1] = not off[-1] if off[-1] else None  # None: the half of "#if 0" that counts, and every other #else
            off[-1] = False if off[-1] is None else off[-1]
        out.append("" if any(off) else line)
    return "\n".join(out)


def bodies(files):
    """{function: [(file, line, body)]}"""
    found = collections.defaultdict(list)
    head = re.compile(r"^(?![ \t#}/])(?:[\w\s\*]*?[\s\*])?\(?(\w+)\)?\s*\(((?:[^;{}()]|\([^()]*\))*)\)\s*(?:__attribute__\S*\s*)?\{", re.M)
    for path in files:
        text = code(path)
        for m in head.finditer(text):
            if m[1] in ("if", "for", "while", "switch", "return"):
                continue
            depth, at = 1, m.end()
            while depth and at < len(text):
                nxt = re.compile(r"[{}]").search(text, at)
                if not nxt:
                    break
                depth += 1 if nxt[0] == "{" else -1
                at = nxt.end()
            found[m[1]].append((path, text.count("\n", 0, m.start(1)) + 1, text[m.end():at - 1]))
    return found


NOISE = re.compile(r"\(void\)\s*\w+;|\bdtape_stub\w*\s*\([^;]*\);|\bUNIMPLEMENTED_TRAP\(\);|__simple_\w*printf\([^;]*\);|\bCANCELATION_POINT\(\);|\bdtape_log\w*\([^;]*\);")


def judge(body, good=r"0|KERN_SUCCESS"):
    """silent / fails / None (it does something), and what it is that says so"""
    text = " ".join(NOISE.sub("", body).split())
    returns = [r.strip() for r in re.findall(r"\breturn\b([^;]*);", text)]
    calls = set(re.findall(r"\b([A-Za-z_]\w*)\s*\(", text)) - {"if", "switch", "return", "sizeof", "while", "for", "memset", "invalid_policy", "invalid_pri"}
    writes = re.findall(r"(?:->\w+|\*\s*\w+|\w+\[[^\]]*\])\s*[|&]?=(?!=)", text)
    if calls or not returns:
        return (None, "") if calls or text else ("silent", "empty body")
    fine = [r for r in returns if re.fullmatch(good, r)]
    if not fine:
        if all(re.fullmatch(r"-E\w+|KERN_\w+|MACH_\w+|\w*NULL", r) for r in returns):
            return "fails", "only returns " + ", ".join(sorted(set(returns)))
        return None, ""
    if writes:
        return None, ""
    zero = "; hands out zeroes" if "memset" in text else ""
    return "silent", ("return " + fine[-1] + zero + ("" if len(returns) == 1 else " after checking the arguments"))


entries = []


def add(name, kind, cls, path, line, evidence, via=()):
    entries.append({"name": name, "kind": kind, "class": cls, "file": rel(path) if path else "", "line": line, "evidence": evidence, "libsystem_functions": sorted(set(via))})


def where(path, pattern):
    m = re.search(pattern, code(path), re.M)
    return code(path).count("\n", 0, m.start()) + 1 if m else 0


# ---- which functions of libSystem lead to an entry, beyond the one with the same name (from libsyscall/wrappers, libc, libpthread, libproc)
VIA = {
    "wait4": "wait4 wait wait3 waitpid system pclose", "kill": "kill killpg raise", "getpriority": "getpriority nice", "setpriority": "setpriority nice",
    "settid": "settid pthread_setugid_np", "getdirentries64": "readdir readdir_r scandir fts_read glob", "posix_spawn": "posix_spawn posix_spawnp",
    "bsdthread_create": "pthread_create", "ulock_wait": "__ulock_wait os_unfair_lock_lock dispatch_sync", "fork": "fork system popen forkpty daemon", "vfork": "vfork",
    "getsockopt": "getsockopt getpeereid", "statfs64": "statfs statvfs", "fstatfs64": "fstatfs fstatvfs", "chmod_extended": "chmodx_np acl_set_file acl_set_link_np", "fchmod_extended": "fchmodx_np acl_set_fd acl_set_fd_np copyfile fcopyfile",
    "stat64_extended": "statx_np acl_get_file", "lstat64_extended": "lstatx_np acl_get_link_np", "fstat64_extended": "fstatx_np acl_get_fd acl_get_fd_np", "getrlimit": "getrlimit getdtablesize", "proc_info": "proc_pidinfo proc_pidpath proc_name proc_listpids proc_listallpids proc_pidfdinfo proc_regionfilename proc_pid_rusage",
    "sigaction": "sigaction signal", "sigprocmask": "sigprocmask", "__pthread_sigmask": "pthread_sigmask", "__pthread_kill": "pthread_kill", "gettimeofday": "gettimeofday time", "shmsys": "", "semsys": "", "msgsys": "",
    "csrctl": "csr_get_active_config csr_check", "fsgetpath": "fsgetpath openbyid_np", "iopolicysys": "setiopolicy_np getiopolicy_np", "psynch_cvwait": "pthread_cond_wait pthread_cond_timedwait", "getaudit_addr": "getaudit_addr", "sem_wait": "sem_wait",
    "access_extended": "accessx_np", "open_extended": "openx_np", "mkdir_extended": "mkdirx_np", "getattrlistbulk": "getattrlistbulk", "memorystatus_available_memory": "os_proc_available_memory", "process_policy": "proc_get_wakemon_params proc_set_wakemon_params proc_disable_wakemon",
    "thread_policy_set": "thread_policy_set pthread_setschedparam", "task_policy_set": "task_policy_set", "mach_vm_purgable_control": "mach_vm_purgable_control vm_purgable_control", "clock_sleep": "clock_sleep", "getlogin": "getlogin getlogin_r", "fsctl": "fsctl", "copyfile": "", "delete": "", "sigreturn": "", "syscall": "syscall",
}
aliases = lambda n: VIA.get(n, n).split() or []

# ---- BSD syscalls
table_file = EMU / "src/xnu_syscall/bsd/bsd_syscall_table.c"
table = {int(n): f for n, f in re.findall(r"^\s*\[(\d+)\]\s*=\s*(\w+)", code(table_file), re.M)}
impl = bodies(sorted((EMU / "src").rglob("*.c")) + sorted((KQ / "common").glob("*.c")) + sorted((EMU / "include").rglob("*.c")))
OFF = {"kdebug_trace": "tracing is off, as on a Mac that nobody traces", "kdebug_trace64": "tracing is off, as on a Mac that nobody traces", "sigreturn": "Linux's own signal return is used", "workq_open": "XNU: creates the process's work queue; here it is made on demand",
       "shared_region_check_np": "'no shared region' is a legal answer", "swtch": "", "task_register_dyld_image_infos": "only traced by XNU too", "task_register_dyld_shared_cache_image_info": "only traced by XNU too", "mach_vm_behavior_set": "advice", "mach_zone_force_gc": "no zones"}
for line in raw(XNU / "bsd/kern/syscalls.master").split("\n"):
    m = re.match(r"(\d+)\s+(\S+)\s+(\S+)\s+\{([^}]*)\}", line)
    if not m or re.search(r"\b(e?nosys)\b", m[4]):
        continue
    number, name = int(m[1]), re.search(r"(\w+)\s*\(", m[4])[1]
    base = re.sub(r"_nocancel$", "", name)
    if base != name and int(m[1]) not in table:
        continue
    fn = table.get(number)
    if fn is None and name in ("setreuid", "setregid"):
        add(name, "bsd syscall", "partly", SRC / f"src/external/libc/compat-43/{name}.c", 39, f"no [{number}], and nobody gets there: libc's {name}() is sete{name[-3:]}(), the real id stays as it is", [name])
        continue
    if fn is None:
        add(name, "bsd syscall", "missing", table_file, where(table_file, r"__bsd_syscall_table\[BSD"), f"no [{number}]: __unknown_syscall prints 'Unimplemented syscall ({number})' and returns ENOSYS", aliases(base))
        continue
    if base != name:
        continue  # the same code without the cancellation point
    found = impl.get(fn)
    if not found:
        add(name, "bsd syscall", "done", table_file, where(table_file, rf"\[{number}\]"), f"{fn}: defined by a macro or elsewhere", aliases(base))
        continue
    path, at, body = found[0]
    thin = re.fullmatch(r"\s*(?:CANCELATION_POINT\(\);)?\s*return (sys_\w+)\([^;]*\);\s*", body)
    if thin and thin[1] in impl:  # chown() is fchownat()
        path, at, body = impl[thin[1]][0]
    cls, why = judge(body)
    if cls == "silent" and name in OFF:
        cls, why = "accepted", OFF[name]
    add(name, "bsd syscall", cls or "done", path, at, why or fn, aliases(base))

# ---- mach traps
trap_file = EMU / "src/xnu_syscall/mach/mach_syscall_table.c"
traps = {int(n): f for n, f in re.findall(r"\[(\d+)\]\s*=\s*(\w+)", code(trap_file))}
number = -1
for line in raw(XNU / "osfmk/kern/syscall_sw.c").split("\n"):
    m = re.match(r"/\*\s*(\d+)\s*\*/\s*MACH_TRAP\((\w+)", line)
    if not m or m[2].startswith(("kern_invalid", "iokit_user")):
        continue
    number, name = int(m[1]), re.sub(r"_trap$", "", m[2])
    public = re.sub(r"^_kernelrpc_", "", name)
    fn = traps.get(number)
    if fn is None:
        add(public, "mach trap", "missing", trap_file, where(trap_file, "__mach_syscall_table"), f"no [{number}]: __unknown_mach_syscall prints a line and returns KERN_FAILURE", aliases(public))
        continue
    path, at, body = (impl.get(fn) or [(trap_file, 0, "x();")])[0]
    cls, why = judge(body)
    if "UNIMPLEMENTED_TRAP" in body:
        cls, why = "fails", "UNIMPLEMENTED_TRAP(): writes a line to stderr, " + (why or "then fails")
    add(public, "mach trap", cls or "done", path, at, why or fn, aliases(public))

# ---- MIG routines: the .defs that the server is built with, each routine in Darling's own files first, then in XNU's that are compiled
listed = raw(SRV / "CMakeLists.txt")
own = bodies(sorted((SRV / "src").glob("*.c")))
theirs = bodies([SRV / f for f in sorted(set(re.findall(r"^\s*(xnu/\S+\.c)$", listed, re.M))) if (SRV / f).exists()])
for defs in sorted(set(re.findall(r"^mig\((xnu/osfmk/\S+\.defs)\)", listed, re.M))):
    if re.search(r"exc|notify|reply|upl|memory_object|default_pager|kextd|audit_triggers|task_access|alerts|UND|control\.defs", defs):
        continue  # messages that the kernel sends, or a pager's
    text, keep = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m[0]), raw(SRV / defs), flags=re.S), []
    lines, on = [], []
    for l in text.split("\n"):  # the half for the kernel
        d = re.match(r"\s*#\s*(if|ifdef|ifndef|else|endif)\b(.*)", l)
        if d and d[1].startswith("if"):
            on.append((not re.search(r"!\s*(defined\s*\(?\s*)?KERNEL(_SERVER)?\b", d[2]) and "PUBLISH_AS_LOCAL" not in d[2] and d[1] != "ifndef") if "KERNEL" in d[2] or "PUBLISH" in d[2] else True)
            if "!defined(_MACH_VM_PUBLISH" in d[2].replace(" ", "") or "!defined(_VM_MAP_PUBLISH" in d[2].replace(" ", ""):
                on[-1] = True
        elif d and d[1] == "else" and on:
            on[-1] = not on[-1]
        elif d and d[1] == "endif" and on:
            on.pop()
        lines.append(l if all(on) and not l.lstrip().startswith("#") else "")
    text = "\n".join(lines)
    for m in re.finditer(r"^(?:simple)?routine\s+([\w()]+?)\s*\(\s*\n?", text, re.M):
        name = re.sub(r".*\((\w+)\).*", r"\1", m[1]) if "(" in m[1] else m[1]
        public = re.sub(r"_(from_user|external|to_user)$", "", name)
        at = (own.get(name) or own.get(name + "_external") or own.get(public) or own.get(public + "_from_user") or own.get(public.replace("vm_", "mach_vm_", 1)))
        xnu = theirs.get(name) or theirs.get(name + "_external") or theirs.get(public) or theirs.get(public + "_from_user") or theirs.get(public.replace("vm_", "mach_vm_", 1))
        kind = f"MIG {Path(defs).stem}"
        line = text.count("\n", 0, m.start()) + 1
        if at:
            path, ln, body = at[0]
            cls, why = judge(body)
            if cls == "silent" and public in OFF:
                cls, why = "accepted", OFF[public]
            if cls is None and "dtape_stub" in body and "KERN_SUCCESS" in body:
                cls, why = "partly", "a stub for some of what it is asked: " + (re.search(r"dtape_stub\w*\(([^)]*)\)", body)[1] or "see the line")
            add(public, kind, cls or "done", path, ln, why or "duct-tape", aliases(public))
        elif xnu:
            add(public, kind, "done", xnu[0][0], xnu[0][1], "XNU's own code", aliases(public))
        else:
            add(public, kind, "done", SRV / defs, line, "no body found by name (a macro or a renamed function): not judged", aliases(public))

# ---- one level deeper: what XNU's headers define, against what Darling's files mention
cases = lambda path: set(re.findall(r"\bcase\s+\(?(\w+)", code(path)))
words = lambda *paths: set(w for p in paths for w in re.findall(r"\b[A-Za-z_]\w*", code(p)))
defines = lambda path, pattern: {m[1]: (m[2], code(path).count("\n", 0, m.start()) + 1) for m in re.finditer(rf"^[ \t]*#[ \t]*define[ \t]+({pattern})[ \t]+(\S+)", code(path), re.M)}


def deeper(kind, header, pattern, paths, via, cls, says, at=None, mean=lambda n: (n, "BSD_" + n, "XNU_" + n, "_" + n), hints=(), skip=r"$^", private=None):
    """names of a header that no file of paths knows"""
    known = words(*paths)
    for name, (value, line) in defines(XNU / header, pattern).items():
        if re.search(skip, name):
            continue
        ok = any(n in known for n in mean(name))
        c = "done" if ok else "accepted" if name in hints else cls
        path = paths[0]
        add(name, kind, c, path, where(path, at) if at else 0, f"{header}:{line} " + ("is handled" if ok else says), via)


S = EMU / "src/xnu_syscall/bsd"
OPEN = EMU / "src/conversion/fcntl/open.c"
deeper("open flag", "bsd/sys/fcntl.h", r"O_[A-Z_]+", [OPEN, S / "impl/fcntl/openat.c"], ["open", "openat", "open_dprotected_np", "creat", "fopen", "posix_spawn_file_actions_addopen"], "silent", "nothing looks at this bit: the file opens as if it had not been asked for",
       at=r"int oflags_bsd_to_linux", hints=("O_EVTONLY", "O_NOCTTY", "O_ALERT", "O_POPUP"), skip=r"O_(RDONLY|ACCMODE|FSYNC|NDELAY|DP_\w+|ALT_IO|CLOFORK)$")
FC = S / "impl/fcntl/fcntl.c"
deeper("fcntl command", "bsd/sys/fcntl.h", r"F_[A-Z0-9_]+", [FC], ["fcntl"], "missing", "EINVAL from the default case", at=r"TODO|default:\s*\n\s*if \(linux_cmd == -1\)", skip=r"F_(RDLCK|UNLCK|WRLCK|WAIT|FLOCK\w*|POSIX|PROV|WAKE1\w*|ABORT|OFD_LOCK|ALLOC\w+|PEOF\w+|VOL\w+|TRANSFER\w+|\w*_MASK|IOC_\w+|LOCK|TEST|TLOCK|ULOCK|CREATE_\w+)$")
MM = S / "impl/mman/mman.c"
deeper("mmap flag", "bsd/sys/mman.h", r"MAP_[A-Z0-9_]+", [MM], ["mmap"], "silent", "not looked at", at=r"^void\* sys_mmap", hints=("MAP_NOCACHE", "MAP_HASSEMAPHORE", "MAP_NOEXTEND", "MAP_FILE", "MAP_COPY", "MAP_NORESERVE", "MAP_RESERVED0080", "MAP_JIT", "MAP_TRANSLATED_ALLOW_EXECUTE", "MAP_RENAME", "MAP_UNIX03"), skip="FAILED|ANONYMOUS")
MA = S / "impl/mman/madvise.c"
deeper("madvise advice", "bsd/sys/mman.h", r"MADV_[A-Z_]+", [MA], ["madvise"], "accepted", "advice from 5 up that has no case: return 0", at=r"if \(advice >= 5\)", mean=lambda n: (n,), skip=r"DONTNEED")
text = code(MA)
if re.search(r"__NR_madvise, addr, len, advice\)", text) and "MADV_DONTNEED" not in text:
    add("MADV_DONTNEED", "madvise advice", "silent", MA, where(MA, r"__NR_madvise, addr, len, advice\)"), "4 is passed on as Linux's MADV_DONTNEED, which throws the pages of private memory away; XNU only moves them to the inactive queue (vm_map_behavior_set: VM_SYNC_DEACTIVATE) and keeps what is in them", ["madvise", "posix_madvise"])
if re.search(r"if \(advice >= 5\)\s*return 0", text):
    add("(any unknown advice)", "madvise advice", "silent", MA, where(MA, r"if \(advice >= 5\)"), "return 0; XNU: EINVAL (bsd/kern/kern_mman.c, madvise)", ["madvise"])
deeper("msync flag", "bsd/sys/mman.h", r"MS_[A-Z]+", [S / "impl/mman/msync.c"], ["msync"], "accepted", "left out: a hint about the page cache", at="msync_flags_bsd_to_linux")
SO = EMU / "src/conversion/network/getsockopt.c"
socket = [SO, S / "impl/network/getsockopt.c", S / "impl/network/setsockopt.c", S / "helper/network/sockopt_extra.c"]
for header, pattern, says in (("bsd/sys/socket.h", r"SO_[A-Z_]+", "EINVAL"), ("bsd/netinet/tcp.h", r"TCP_[A-Z_0-9]+", "ENOTSUP"), ("bsd/netinet/in.h", r"IP_[A-Z_0-9]+", "ENOTSUP"), ("bsd/netinet6/in6.h", r"IPV6_[A-Z_0-9]+", "ENOTSUP")):
    deeper("socket option", header, pattern, socket, ["setsockopt", "getsockopt"], "missing", f"{says} from the default case; XNU knows it", at=r"int sockopt_bsd_to_linux", skip=r"^(TCP_(MSS|MAX\w*|MIN\w*|INFINITE)|SO_(NKE|ACCEPTFILTER|LABEL|PEERLABEL)|IP_(\w*FW_\w+|DUMMYNET\w+|NAT\w+|FAITH|RSVP\w+|IPSEC\w+|TRAFFIC\w+|DEFAULT\w+|MAX\w+|MIN\w+|PORTRANGE_\w+)|IPV6_(FW_\w+|FAITH|BINDV6ONLY|IPSEC\w+|3542\w+|OPTIONS|RETOPTS|RECVOPTS|RECVRETOPTS|DEFAULT\w+|MAX\w+|MIN\w+|PORTRANGE_\w+|RTHDR_\w+|ADDR_\w+|SOCKOPT\w+|FLOW\w+|2292\w*))$",
           mean=lambda n: (n, "BSD_" + n, "BSD_" + n + "_TICKS", "BSD_" + n + "_OPT"))
for name, (value, line) in defines(XNU / "bsd/sys/un.h", r"LOCAL_[A-Z]+").items():
    seen = f"LOCAL_{name[6:]}" in words(*socket)
    add(name, "socket option", "silent" if name == "LOCAL_PEERCRED" and re.search(r"Simulate euid 0", raw(SO)) else "done" if seen else "missing", SO, where(SO, r"optname == LOCAL_PEERCRED") if name == "LOCAL_PEERCRED" else where(SO, r"level == XNU_IPPROTO_IP\)\s*\{?\s*\n\s*\{?\s*\n?\s*switch"),
        "answers uid 0, gid 0 for every peer without asking who it is ('Simulate euid 0')" if name == "LOCAL_PEERCRED" else f"bsd/sys/un.h:{line} level 0 is taken for IPPROTO_IP: Linux answers with an error", ["getsockopt"] + (["getpeereid"] if name == "LOCAL_PEERCRED" else []))
IO = [S / "helper/ioctl/filio.c", S / "helper/ioctl/socket.c", S / "helper/ioctl/termios.c", S / "impl/ioctl/ioctl.c", EMU / "src/xnu_syscall/bsd/helper/bpf/bpf_device.c"]
for header, pattern in (("bsd/sys/filio.h", r"FIO[A-Z]+"), ("bsd/sys/sockio.h", r"SIOC[A-Z0-9_]+"), ("bsd/sys/ttycom.h", r"TIOC[A-Z0-9_]+")):
    deeper("ioctl", header, pattern, IO, ["ioctl"], "missing", "the BSD number goes to Linux as it is: mostly ENOTTY", at=None, skip=r"^(TIOCM_\w+|TIOCPKT_\w+|\w+_?(32|64))$")
PI = S / "impl/misc/proc_info.c"
deeper("proc_info flavor", "bsd/sys/proc_info.h", r"PROC_PID[A-Z_0-9]+", [PI], ["proc_pidinfo"], "missing", "EINVAL", at=r"long _proc_pidinfo\(", skip=r"SIZE$")
deeper("posix_spawn flag", "bsd/sys/spawn.h", r"_?POSIX_SPAWN_[A-Z_0-9]+", [S / "impl/process/posix_spawn.c", S / "impl/process/execve.c"], ["posix_spawnattr_setflags"], "silent", "the flag is accepted and nobody looks at it", at=r"^long sys_posix_spawn\b", hints=("_POSIX_SPAWN_NANO_ALLOCATOR", "_POSIX_SPAWN_HIGH_BITS_ASLR", "_POSIX_SPAWN_RESLIDE", "_POSIX_SPAWN_FORCE_4K_PAGES"), skip="PCONTROL")
SPAWN = {"psa_qos_clamp": "posix_spawnattr_set_qos_clamp_np", "psa_darwin_role": "posix_spawnattr_set_darwin_role_np", "psa_apptype": "posix_spawnattr_setprocesstype_np", "psa_cpumonitor_percent": "posix_spawnattr_setcpumonitor", "psa_pcontrol": "posix_spawnattr_setpcontrol_np", "psa_max_addr": "posix_spawnattr_set_max_addr_np",
         "psa_ports": "posix_spawnattr_setexceptionports_np posix_spawnattr_setspecialport_np", "psa_binprefs": "posix_spawnattr_setbinpref_np", "psa_sec_flags": "posix_spawnattr_set_csm_np", "psa_persona_info": "posix_spawnattr_set_persona_np", "psa_posix_cred_info": "posix_spawnattr_set_uid_np posix_spawnattr_set_gid_np posix_spawnattr_set_groups_np", "psa_coalition_info": "posix_spawnattr_setcoalition_np",
         "psa_memlimit_active": "posix_spawnattr_setjetsam_ext", "psa_options": "", "psa_subcpuprefs": "posix_spawnattr_setarchpref_np", "psa_no_smt": "posix_spawnattr_setnosmt_np", "psa_thread_limit": "posix_spawnattr_set_threadlimit_ext", "psa_platform": "posix_spawnattr_set_platform_np", "psa_subsystem_root_path": "posix_spawnattr_set_subsystem_root_path"}
spawn = words(S / "impl/process/posix_spawn.c", S / "impl/process/execve.c")
for field in sorted(set(re.findall(r"\b(psa_\w+)\s*[;\[]", raw(XNU / "bsd/sys/spawn_internal.h")))):
    if field in SPAWN and field != "psa_options":
        kernel_side = {"psa_ports": "port_actions", "psa_sec_flags": "sec_flags", "psa_persona_info": "persona_info", "psa_posix_cred_info": "posix_cred_info", "psa_coalition_info": "coal_info", "psa_subsystem_root_path": "subsystem_root_path"}.get(field, field)
        seen = field in spawn or kernel_side in spawn
        add(field, "posix_spawn attribute", "done" if seen else "accepted" if field in ("psa_sec_flags", "psa_no_smt", "psa_cpumonitor_percent", "psa_memlimit_active", "psa_pcontrol", "psa_thread_limit") else "silent", S / "impl/process/posix_spawn.c", where(S / "impl/process/posix_spawn.c", r"^long sys_posix_spawn\b"), "is read" if seen else "set by the function on the left, never read by sys_posix_spawn", SPAWN[field].split())
LQ = [KQ / "linux/vnode.c", KQ / "linux/proc.c", KQ / "linux/timer.c", KQ / "linux/user.c", KQ / "linux/read.c", KQ / "linux/write.c", KQ / "linux/machport.c", KQ / "common/memorystatus.c", KQ / "common/filter.c", KQ / "common/kevent.c", SRC / "src/external/darlingserver/src/process.cpp"]
KQV = ["kevent", "kevent64", "kevent_qos"]
known = set(re.findall(r"filter_register\(kq, (\w+)", code(KQ / "common/filter.c")))
for name, (value, line) in defines(XNU / "bsd/sys/event.h", r"EVFILT_[A-Z]+").items():
    if name not in ("EVFILT_SYSCOUNT", "EVFILT_THREADMARKER", "EVFILT_UNUSED"):
        add(name, "kevent filter", "done" if name in known else "missing", KQ / "common/filter.c", where(KQ / "common/filter.c", r"filter_register_all"), f"bsd/sys/event.h:{line} " + ("is registered" if name in known else "is not registered: ENOSYS"), KQV)
deeper("kevent note", "bsd/sys/event.h", r"NOTE_[A-Z_]+", LQ, KQV, "silent", "no filter mentions it: the event is registered and never comes", skip=r"MASK|NOTE_(ADAPTIVE\w+|CONN\w+|DISCONNECTED|IFDENIED|KEEPALIVE|NOSRCADDR|NOTIFY_ACK|READCLOSED|WRITECLOSED|RESUME|SUSPEND|TIMEOUT|WL|FF|MEMORYSTATUS|PRESSURE|VM|WL_\w+|CHILD|REAP|EXIT_\w+|LEEWAY|CRITICAL|BACKGROUND|TRACKERR|OOB)", hints=("NOTE_NONE",))
D = SRV / "src"
for kind, header, pattern, path, fn, via, skip in (
        ("task_info flavor", "osfmk/mach/task_info.h", r"(?:MACH_)?TASK_[A-Z_0-9]+", D / "task.c", "task_info", ["task_info"], r"COUNT|DYLD_ALL|TASK_(INFO_MAX|EXC|POLICY|CORPSE|SUPP|DEBUG|INSPECT|FLAGS_INFO_\w|\w*UNSPEC|WAIT\w*|SCHED\w*|CATEGORY|CONTROL|DEFAULT|FORE|BACK|GRAPH|NONINT|THROTTLE|DARWIN|DAEMON|RENICED|MAX|\w*QOS\w*|LEGACY\w*|TRACE\w*|PURGABLE\w*)"),
        ("thread_info flavor", "osfmk/mach/thread_info.h", r"THREAD_[A-Z_0-9]+", D / "thread.c", "thread_info", ["thread_info"], r"COUNT|MAX|DEBUG"),
        ("host_info flavor", "osfmk/mach/host_info.h", r"HOST_[A-Z_0-9]+", D / "host.c", "host_info", ["host_info", "host_statistics", "host_statistics64"], r"COUNT|MAX|EXTMOD|EXPIRED")):
    known = words(path) | (set() if fn != "host_info" else words(SRV / "xnu/osfmk/kern/host.c"))
    for name, (value, line) in defines(XNU / header, pattern).items():
        if re.search(skip, name) or not re.fullmatch(r"\d+", value):
            continue
        add(name, kind, "done" if name in known else "missing", path, where(path, rf"^kern_return_t {fn}\("), f"{header}:{line} " + ("has a case" if name in known else "KERN_INVALID_ARGUMENT"), via)

# ---- the attributes of getattrlist(2) and setattrlist(2): the masks of the two files against XNU's own
XA = EMU / "include/xnu_syscall/bsd/helper/xattr"
attrs = {n: v[0] for n, v in defines(XNU / "bsd/sys/attr.h", r"(?:ATTR|FSOPT)_\w+").items()}


def mask(name, path):
    """The number behind a macro: its own file first, then attr.h"""
    m = re.search(rf"#define[ \t]+{name}[ \t]+((?:[^\n]*\\\n)*[^\n]*)", code(path))
    text = m[1].replace("\\\n", " ") if m else attrs.get(name, "0")
    text = re.sub(r"\b[A-Z]\w+", lambda w: str(mask(w[0], path)), re.sub(r"\b(0x[0-9a-fA-F]+|\d+)U?L*\b", r"\1", text))
    return eval(text, {"__builtins__": {}}) if re.fullmatch(r"[\s0-9a-fA-Fx|&~()<]+", text) else 0


whole = lambda name: int(attrs.get(name, "0"), 16)
for path, word, valid, via in ((XA / "getattrlist_generic.c", "getattrlist", "VALIDMASK", ["getattrlist", "fgetattrlist", "getattrlistbulk", "getattrlistat"]), (XA / "setattrlist_generic.c", "setattrlist", "SETMASK", ["setattrlist", "fsetattrlist"])):
    for group, macro in (("CMN", "COMMON_SUPPORTED"), ("VOL", "VOLUME_SUPPORTED"), ("DIR", "DIR_SUPPORTED_ALL" if word == "getattrlist" else "DIR_SUPPORTED"), ("FILE", "FILE_SUPPORTED_ALL" if word == "getattrlist" else "FILE_SUPPORTED")):
        done, can = mask(macro, path), whole(f"ATTR_{group}_{valid}")
        for name, (value, line) in defines(XNU / "bsd/sys/attr.h", rf"ATTR_{group}_\w+").items():
            if re.search("MASK|RETURNED|ERROR", name) or not re.fullmatch("0x[0-9a-fA-F]+", value) or not int(value, 16) & can:
                continue
            ok, empty = int(value, 16) & done, word == "getattrlist" and group == "CMN" and int(value, 16) & mask("COMMON_NO_VALUE", path)
            add(f"{name} ({word})", "attribute", "done" if ok else "partly" if empty else "missing", path, where(path, rf"#define {macro}\b"), f"bsd/sys/attr.h:{line} " + ("is in " if ok else "always zero, left out of RETURNED_ATTRS: in COMMON_NO_VALUE, not in " if empty else "is not in ") + macro + ("" if ok or empty else ": ENOTSUP" if word == "getattrlist" else ": EINVAL"), via)

# ---- sysctl names: the ones that XNU registers (and the old numbered ones that sysctl(3) documents)
arrays = {}
for path in [S / "impl/misc/sysctl.c", *sorted((S / "helper/misc").glob("sysctl_*.c"))]:
    for m in re.finditer(r"known_sysctl (\w+)\[\] = \{(.*?)^\};", code(path), re.S | re.M):
        at = code(path).count("\n", 0, m.start()) + 1
        items = [(n, sub, path, at) for n, sub in re.findall(r'\.name = "([^"]*)"[^}]*?\.(?:subctls = (\w+)|handler = \w+)', m[2])]
        items += [(n, "", path, at) for n in re.findall(r"^\s*\w+_entry\(\s*\d+\s*,\s*(\w+)", m[2], re.M)]
        arrays.setdefault(m[1], []).extend(items)


def tree(array, before=""):
    for name, sub, path, at in arrays.get(array, ()):
        if sub:
            yield from tree(sub, before + name + ".")
        else:
            yield before + name, path, at


have = {n: (p, a) for n, p, a in tree("sysctls_global")}
wanted, parent = {}, {}
for path in sorted((XNU / "bsd").rglob("*.c")) + sorted((XNU / "osfmk/kern").glob("*.c")) + sorted((XNU / "bsd/dev").rglob("*.c")):
    for m in re.finditer(r"\bSYSCTL_(NODE|\w+)\(\s*_([a-z][\w]*)\s*,\s*[^,]+,\s*(\w+)\s*,", raw(path)):
        at = f"{path.relative_to(XNU)}:{raw(path).count(chr(10), 0, m.start()) + 1}"
        (parent if m[1] == "NODE" else wanted)[(m[2], m[3])] = at
tops = ("kern", "hw", "vm", "net", "machdep", "debug", "vfs", "security")
names = {}
for (node, leaf), at in wanted.items():
    dotted = node
    for (p, n) in parent:  # _net_inet_tcp -> net.inet.tcp
        if node == f"{p}_{n}":
            dotted = f"{p.replace('_', '.')}.{n}"
    if node.split("_")[0] in tops:
        names[f"{dotted.replace('_', '.') if dotted == node else dotted}.{leaf}"] = at
PUBLIC = {f"hw.{n}" for n in "byteorder usermem busfrequency tbfrequency l2settings vectorunit epoch cpufrequency_max busfrequency_max nperflevels perflevel0.physicalcpu perflevel0.logicalcpu perflevel0.name perflevel1.logicalcpu targettype ephemeral_storage".split()} | \
         {f"kern.{n}" for n in "clockrate posix1version ngroups job_control saved_ids nisdomainname maxvnodes ipc.somaxconn ipc.maxsockbuf sleeptime waketime iossupportversion osproductversioncompat singleuser tty.ptmx_max sched aiomax aioprocmax aiothreads coredump corefile hostid securelevel delayterm willshutdown wakereason num_vnodes num_tasks num_threads num_taskthreads monotonicclock_usecs".split()} | \
         {"vm.page_free_count", "vm.memory_pressure", "vm.pages", "vm.compressor_mode", "vm.page_speculative_count", "vm.cs_system_enforcement", "net.inet.tcp.sendspace", "net.inet.tcp.recvspace", "net.inet.ip.portrange.first", "net.inet.ip.portrange.last", "net.inet.ip.forwarding", "net.inet.tcp.keepidle", "net.inet.tcp.mssdflt", "net.local.stream.sendspace", "machdep.tsc.frequency", "security.mac.proc_enforce"}
for name in sorted(set(names) | PUBLIC | set(have)):
    if name in have:
        add(name, "sysctl", "done", *have[name], "has a handler", ["sysctlbyname", "sysctl"])
    else:
        add(name, "sysctl", "missing", S / "impl/misc/sysctl.c", where(S / "impl/misc/sysctl.c", r"if \(next == NULL\)"), "ENOENT; " + (f"XNU registers it in {names[name]}" if name in names else "sysctl(3), or seen on every Mac") + ("; commonly asked for" if name in PUBLIC else ""), ["sysctlbyname", "sysctl"])

# ---- things that no table shows: each is a pattern in the code, and the finding disappears with it
MORE = [
    ("getpriority: the number", "bsd syscall", "silent", S / "impl/process/getpriority.c", r"return LINUX_SYSCALL\(__NR_getpriority", "Linux's raw call answers 20 - nice (1 to 40), libc's getpriority() -20 to 20: nice 0 reads as 20; errors are not translated", "getpriority nice"),
    ("setpriority(PRIO_DARWIN_*)", "bsd syscall", "missing", S / "impl/process/setpriority.c", r"return LINUX_SYSCALL\(__NR_setpriority", "which is passed on as it is: PRIO_DARWIN_THREAD (3) and PRIO_DARWIN_PROCESS (4) are EINVAL on Linux", "setpriority getpriority"),
    ("getrusage: ru_maxrss", "bsd syscall", "silent", S / "impl/misc/getrusage.c", r"LINUX_SYSCALL\(__NR_getrusage, who, rusage\)", "Linux counts ru_maxrss in kilobytes, macOS in bytes (getrusage(2)); wait4's rusage is the same", "getrusage"),
    ("wait4: ru_maxrss", "bsd syscall", "silent", S / "impl/process/wait4.c", r"__NR_wait4, pid, status, linux_options, rusage", "as getrusage", "wait4 wait3"),
    ("fchmod_extended: the mode and the ACL", "bsd syscall", "silent", S / "impl/unistd/fchmod_extended.c", r"mode == -1\)", "returns 0 before it changes anything when no owner is given, which is always the case for fchmodx_np() and acl_set_fd(); a mode that is given is lost too", "fchmodx_np acl_set_fd acl_set_fd_np"),
    ("chmod_extended: no mode given", "bsd syscall", "silent", S / "impl/unistd/chmod_extended.c", r"LINUX_SYSCALL\(__NR_chmod, vc\.path, mode\)", "mode -1 (nothing to change) goes to Linux's chmod(), which sets all of 07777; then chown() to KAUTH_UID_NONE. acl_set_file() comes here", "chmodx_np acl_set_file"),
    ("execve: text that is no script", "bsd syscall", "partly", S / "impl/process/execve.c", r'strcpy\(shebang, "#!/bin/sh\\n"\);', "the kernel's half runs any text with /bin/sh (XNU: ENOEXEC, and the shell or execvp() decides), and no x bit is asked for (XNU: EACCES)", "execve execv execvp posix_spawn posix_spawnp"),
    ("waitid: si_status of a signal", "bsd syscall", "silent", S / "impl/process/waitid.c", r"si->si_status = linux_si->linux_si_status;", "Linux's number of the signal is handed out: USR1 is 10 instead of 30, STOP 19 instead of 17", "waitid"),
    ("proc_pidinfo: pti_resident_size", "proc_info flavor", "silent", PI, r"ti->pti_resident_size = rss;", "a number of pages where bytes are meant: 4096 times too little (PROC_PIDTASKINFO, PROC_PIDTASKALLINFO)", "proc_pidinfo"),
    ("F_SETNOSIGPIPE on a pipe", "fcntl command", "silent", S / "impl/unistd/write.c", r"nosigpipe_close\(fd\);", "accepted, and forgotten by the first write(), which raises SIGPIPE after all", "fcntl"),
    ("sysctl: setting a value", "sysctl", "silent", EMU / "include/xnu_syscall/bsd/impl/misc/sysctl.h", r"\*oldlen = size;", "a new value is never looked at: 0 when an old one is asked for too, and the program dies (oldlen NULL) when not", "sysctlbyname sysctl"),
    ("EVFILT_USER: a trigger while disabled", "kevent filter", "silent", KQ / "linux/user.c", r"if \(\(!\(kn->kev\.flags & EV_DISABLE\)\) && kev->fflags & NOTE_TRIGGER\)", "is lost, and so is one that comes together with EV_ENABLE (common/kevent.c looks at EV_ENABLE alone)", "kevent kevent64"),
    ("getentropy: more than 256 bytes", "bsd syscall", "partly", S / "impl/misc/getentropy.c", r"__NR_getrandom", "no limit; XNU refuses more than 256", "getentropy"),
    ("getlogin: $USER", "bsd syscall", "silent", S / "impl/misc/getlogin.c", r'getenv\("USER"\)', "the name is whatever the environment says", "getlogin getlogin_r"),
    ("guarded descriptors", "bsd syscall", "silent", S / "impl/guarded/change_fdguard_np.c", r"long sys_change_fdguard_np", "no guard is kept: a wrong guard is accepted, and close() of a guarded descriptor goes through", "change_fdguard_np guarded_close_np guarded_open_np"),
    ("SO_SNDBUF, SO_RCVBUF: the size read back", "socket option", "partly", S / "impl/network/getsockopt.c", r"long sys_getsockopt", "Linux answers twice what was set (socket(7)), and nothing halves it", "getsockopt setsockopt") if "RCVBUF" not in words(S / "impl/network/getsockopt.c") and "BSD_SO_RCVBUF" not in words(S / "impl/network/getsockopt.c") else None,
    ("chflags: UF_IMMUTABLE, UF_APPEND", "bsd syscall", "silent", EMU / "include/xnu_syscall/bsd/helper/misc/bsdflags.h", r"", "the flags are kept and shown, 'Nothing acts on a flag' (the file's own words): a locked file can be changed, renamed and deleted", "chflags fchflags lchflags"),
    ("thread_info: cpu_usage", "thread_info flavor", "silent", D / "thread.c", r"info->cpu_usage = 0;", "THREAD_BASIC_INFO and THREAD_EXTENDED_INFO say 0 % for every thread", "thread_info"),
    ("thread_policy_set: every flavor", "MIG thread_act", "silent", D / "thread.c", r"^kern_return_t thread_policy_set\(", "nothing is stored or checked: thread_policy_get() reads the defaults afterwards, a real-time audio thread is an ordinary one, and an unknown flavor is a success", "thread_policy_set pthread_setschedparam"),
    ("task_info: resident_size_max", "task_info flavor", "silent", D / "task.c", r"struct mach_task_basic_info\* info", "MACH_TASK_BASIC_INFO never writes resident_size_max: the caller reads what was in its buffer or in the server's", "task_info") if "resident_size_max" not in words(D / "task.c") else None,
    ("task_info: min_address, max_address, region_count", "task_info flavor", "silent", D / "task.c", r"case TASK_VM_INFO:", "TASK_VM_INFO leaves them 0", "task_info") if "max_address" not in words(D / "task.c") else None,
    ("host_statistics: inactive, speculative, faults, pageins, compressor", "host_info flavor", "silent", D / "host.c", r"^static void linux_vm_page_counts", "0; everything that is not free, the page cache included, counts as active: 'used' memory is close to all of it", "host_statistics host_statistics64"),
    ("mach_vm_purgable_control: SET_STATE", "MIG mach_vm", "silent", D / "memory.c", r"^kern_return_t mach_vm_purgable_control\(", "the state is not kept: always NONVOLATILE; memory that is not purgeable is accepted too", "mach_vm_purgable_control vm_purgable_control malloc_default_purgeable_zone"),
    ("vm_protect: set_maximum", "mach trap", "partly", MM, r"^static struct dc_maxprot_table\* dc_maxprot_table", "not enforced unless DARLING_ENFORCE_MAX_PROTECTION is set", "mach_vm_protect vm_protect"),
    ("pthread_setname_np: 15 characters", "proc_info flavor", "partly", PI, r"LINUX_PR_SET_NAME", "Linux keeps 15 characters of a thread's name; proc_pidinfo(PROC_PIDTHREADINFO) and thread_info(THREAD_EXTENDED_INFO) hand the rest out as missing", "pthread_setname_np"),
    ("PROC_PIDTHREADINFO: all but the name", "proc_info flavor", "silent", PI, r"^static long _proc_pidinfo_pidthreadinfo\([^;]*\{", "times, state and priority stay 0", "proc_pidinfo"),
    ("audit sessions", "bsd syscall", "silent", S / "impl/audit/audit_session_join.c", r"return 0;", "join says it is session 0", "audit_session_join"),
]
for item in MORE:
    if item:
        name, kind, cls, path, pattern, says, via = item
        text = code(path) if "TODO" not in pattern else raw(path)
        m = re.search(pattern, text, re.M)
        if m:
            add(name, kind, cls, path, text.count("\n", 0, m.start()) + 1, says, via.split())

# ---- the apps
if len(sys.argv) > 2:
    who = collections.defaultdict(set)
    files = sorted(Path(sys.argv[2]).rglob("*.json"))
    for f in files:
        a = json.loads(f.read_text())
        for k in ("hard", "weak"):
            for lib, found in a.get(k, {}).items():
                if "libSystem" in lib or "/usr/lib/system/" in lib:
                    for n in found:
                        who[re.sub(r"\$.*", "", n[1:])].add(a.get("token") or f.stem)
    for e in entries:
        apps = set().union(*[who[f] for f in e["libsystem_functions"] if f in who] or [set()])
        e["app_count"] = len(apps)
        if os.environ.get("FULL") or e["class"] in ("silent", "partly", "fails") or e["class"] == "missing" and e["kind"] not in ("sysctl", "ioctl", "socket option", "fcntl command"):
            e["apps"] = sorted(apps)
    print(f"{len(files)} apps")
RANK = ["silent", "partly", "fails", "missing", "accepted", "done"]
seen, unique = set(), []
for e in entries:
    if (e["name"], e["kind"]) not in seen:
        seen.add((e["name"], e["kind"]))
        unique.append(e)
entries = sorted(unique, key=lambda e: (RANK.index(e["class"]), -e.get("app_count", 0), e["kind"], e["name"]))
out = Path(os.environ.get("OUT") or Path(__file__).resolve().parent / "surface.json")
out.write_text("[\n" + ",\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n]\n")
count = collections.Counter((re.sub(r"^MIG .*", "MIG routine", e["kind"]), e["class"]) for e in entries)
kinds = sorted({k for k, _ in count})
print(f"{len(entries)} entries -> {out}\n\n{'':24}" + "".join(f"{c:>9}" for c in RANK))
for k in kinds + ["all"]:
    print(f"{k:24}" + "".join(f"{(sum(v for (_, c2), v in count.items() if c2 == c) if k == 'all' else count[k, c]):>9}" for c in RANK))
want, kind = os.environ.get("CLASS"), os.environ.get("KIND")
top = int(os.environ.get("TOP", "40"))
for e in [e for e in entries if (e["class"] == want if want else e["class"] in ("silent", "partly")) and (not kind or kind in e["kind"])][:top]:
    print(f"{e.get('app_count', 0):4}  {e['class']:8} {e['name']} [{e['kind']}] {Path(e['file']).name}:{e['line']}  {e['evidence'][:150]}")
silent = sum(e["class"] == "silent" for e in entries)
sys.exit(1 if silent > int(os.environ.get("FAIL_ON", "1000000")) else 0)
