"""The border to Linux: names of macOS's own headers that the code which translates them never mentions."""
import re
from kit import detector, lead, place, bare

FAMILY = re.compile(r"^(?:O_[A-Z]\w+|SO_\w+|F_[A-Z]\w+|MADV_\w+|MAP_[A-Z]\w+|MSG_\w+|NOTE_\w+|EVFILT_\w+|EV_\w+|TCP_\w+|IP_\w+|IPV6_\w+|PRIO_\w+|RLIMIT_\w+|POSIX_SPAWN_\w+|AT_[A-Z]\w+|ATTR_CMN_\w+|LOCK_\w+|LOCAL_PEER\w+|SA_\w+|VM_FLAGS_\w+|THREAD_\w+_POLICY|TASK_\w+_INFO|HOST_\w+_INFO\w*|KERN_PROC_\w+|PROC_PID\w+|UF_\w+|SF_\w+|RENAME_\w+)$")
DEFINE = re.compile(r"^[ \t]*#[ \t]*define[ \t]+(\w+)[ \t]+\(?\s*(?:0x[0-9A-Fa-f]+|\d+|\(-?\d+\))", re.M)
LAYER = re.compile(r"libsystem_kernel/emulation/|/libkqueue/src/|/darlingserver/(?:src|duct-tape)/")
REFUSED = re.compile(r"^(?:EVFILT_VM|NOTE_VM\w*|SO_PEERLABEL|SO_LABEL|O_ALERT|EVFILT_AIO|\w*_MAX\w*|\w*_PRIV\w*)$")  # macOS says no to these itself, or they are limits


def public(text):
    """The header as programs see it: without what only the kernel or Apple gets"""
    out, stack = [], []
    for line in text.splitlines():
        if m := re.match(r"\s*#\s*(ifdef|ifndef|if|else|elif|endif)\b(.*)", line):
            if m[1] == "endif": stack and stack.pop()
            elif m[1] in ("else", "elif"): stack and stack.append(None if stack.pop() == "private" else "private" if m[1] == "else" and False else None)
            else: stack.append("private" if m[1] != "ifndef" and re.search(r"KERNEL|PRIVATE|APPLE_API_OBSOLETE", m[2]) and not re.search(r"!\s*(?:defined\s*)?\(?\s*(?:KERNEL|PRIVATE)", m[2]) else None)
        elif "private" not in stack: out.append(line)
    return "\n".join(out)


@detector("flag-never-translated", "A flag or option of macOS that the code at the border to Linux never mentions although it knows its siblings: accepted and forgotten, or refused", learned="runtime-exlock-ignored")
def flags(c):
    known = {n.removeprefix("BSD_").removeprefix("DARWIN_") for n, files in c.src.named.items() if FAMILY.match(n.removeprefix("BSD_").removeprefix("DARWIN_")) and any(LAYER.search(f) for f in files)}; families = {n.rsplit("_", 1)[0] if n.count("_") > 1 else n.split("_")[0] for n in known} | {n.split("_")[0] for n in known}
    for path in c.headers():
        for n in DEFINE.findall(public(c.text(path))):
            if not FAMILY.match(n) or n in c.seen_flags or n in known or REFUSED.match(n) or re.search(r"(?:MASK|MAX|MIN|SIZE|COUNT|_OLD|DEFAULT|SHIFT|RESERVED)$", n): continue
            c.seen_flags.add(n)
            if n.split("_")[0] in families: yield lead(n, "programs can use it; the translating code knows others of its kind and never mentions this one", path)


@detector("call-missing", "A system call of macOS without an entry in the table", learned="runtime-sysv-shared-memory-missing")
def calls(c):
    kernel = "\n".join(c.text(str(p.relative_to(c.src.tree))) for p in (c.src.tree / "src/external/xnu/bsd").glob("*/*.c"))
    for name, number in c.syscalls():
        m = re.search(rf"^{re.escape(name)}\s*\(", kernel, re.M); body = kernel[m.start():m.start() + 6000].split("\n}\n")[0] if m else ""
        if name.startswith("__") or re.search(r"priv_check_cred|suser\s*\(|HasEntitlement|return\s*\(?ENOTSUP", body): continue  # refused to an ordinary app on macOS too
        yield lead(name, f"system call {number} of xnu's list has no entry in the table", c.table or "")
