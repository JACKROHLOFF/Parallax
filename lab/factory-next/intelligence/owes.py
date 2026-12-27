#!/usr/bin/env python3
"""owes.py: what did the system owe the app? The app itself is the witness: where its code tests an answer of the system and ends when it is nothing, its author has written down what macOS gives.
No Mac, no recording and no trial is needed for that, so it also works for an app that nobody has ever seen, and for functions that no recorder watches (C, Swift).

  owes.py death APP.app RESULT.json     why an app ended, from the farm's result: the chain of questions to the system, with their values, up to the answer that ended it
  owes.py run RESULTS APPS OUT.json     the same for every app of a run that ended (APPS holds APP/.../Some.app), and what they have in common
  owes.py at BINARY OFFSET              the same for a place in a binary (hexadecimal offset, as the witness writes it)
  owes.py debts APP.app                 every place in the app's code that ends the app when an answer of the system is nothing: known before it ever runs

Only the app's own code is read, and only from the system's answer to the end. Apple's code is refused: whatever carries Apple's name, the Swift libraries that apps bring along, and everything outside the app.
Intel only so far. The path is the shortest one through the function, so a value that depends on a longer way is shown as "?"."""
import bisect, collections, functools, json, os, plistlib, re, struct, sys
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); sys.path.append(str(LAB / "tools/reader"))
import capstone
from capstone import x86

QUIET = re.compile(r"^_?(swift_(retain|release|bridgeObject|unknownObject|beginAccess|endAccess|once|isUniquely|initStack|setDealloc)|objc_(retain|release|autorelease|storeStrong|destroyWeak|opt_self|enumerationMutation|alloc$|sync)|__stack_chk|_Block)")
KEEPS = re.compile(r"^_?(swift_retain|swift_bridgeObjectRetain|objc_retain|objc_autorelease|swift_unknownObjectRetain|objc_claimAutoreleased|swift_bridgeObjectRetain_n|swift_retain_n)")
NEVER = re.compile(r"(assertionFailure|fatalError|swift_unexpectedError|_objc_exception_throw|___cxa_throw|_abort$|__Unwind_Resume|_objc_terminate|___assert_rtn|_exit$|swift_deletedMethodError|_objc_exception_rethrow|unwrapFailed|panic)")
WHOLE = {}
for full, parts in {"rax": "eax ax al ah", "rbx": "ebx bx bl bh", "rcx": "ecx cx cl ch", "rdx": "edx dx dl dh", "rsi": "esi si sil", "rdi": "edi di dil", "rbp": "ebp", "rsp": "esp", **{f"r{i}": f"r{i}d r{i}w r{i}b" for i in range(8, 16)}}.items():
    for p in [full, *parts.split()]: WHOLE[p] = full
ARGS = ["rdi", "rsi", "rdx", "rcx", "r8", "r9"]


def apples(path):
    """Apple's code stays closed"""
    path = Path(path).resolve()
    if re.match(r"libswift|libclang_rt|libobjc|libc\+\+", path.name): return True
    for up in path.parents:
        if up.suffix in (".framework", ".app", ".bundle", ".xpc", ".appex"):
            for p in (up / "Contents/Info.plist", up / "Resources/Info.plist", up / "Versions/Current/Resources/Info.plist"):
                try: return plistlib.loads(p.read_bytes()).get("CFBundleIdentifier", "").startswith("com.apple.")
                except Exception: continue
            return False
    return not any(u.suffix == ".app" for u in path.parents)


class Image:
    def __init__(self, path):
        if apples(path): raise PermissionError(f"{path}: Apple's code, or not a part of an app; it stays closed")
        self.path = Path(path); d = self.path.read_bytes(); magic = struct.unpack(">I", d[:4])[0]
        if magic in (0xCAFEBABE, 0xCAFEBABF):
            wide = magic == 0xCAFEBABF; n = struct.unpack(">I", d[4:8])[0]; size = 32 if wide else 20
            for i in range(n):
                f = struct.unpack(">IIQQII" if wide else ">IIIII", d[8 + i * size:8 + (i + 1) * size])
                if f[0] == 0x01000007: d = d[f[2]:f[2] + f[3]]; break
            else: raise ValueError("no Intel half")
        if struct.unpack("<I", d[:4])[0] != 0xFEEDFACF or struct.unpack("<I", d[4:8])[0] != 0x01000007: raise ValueError("no Intel program")
        self.d, at, self.sections, self.segments, self.libs = d, 32, [], [], []; self.base = None; sym = ind = starts = None
        for _ in range(struct.unpack("<I", d[16:20])[0]):
            cmd, size = struct.unpack("<II", d[at:at + 8])
            if cmd == 0x19:
                name = d[at + 8:at + 24].rstrip(b"\0").decode(); vm, vs, off, fs = struct.unpack("<QQQQ", d[at + 24:at + 56]); self.segments.append((vm, vs, off, fs, name))
                if name == "__TEXT": self.base = vm
                for i in range(struct.unpack("<I", d[at + 64:at + 68])[0]):
                    s = at + 72 + i * 80; f = struct.unpack("<QQIIIIIIII", d[s + 32:s + 80]); self.sections.append((d[s:s + 16].rstrip(b"\0").decode(), f[0], f[1], f[2], f[6], f[7], f[8]))
            elif cmd == 2: sym = struct.unpack("<IIII", d[at + 8:at + 24])
            elif cmd == 0xB: ind = struct.unpack("<II", d[at + 56:at + 64])
            elif cmd == 0x26: starts = struct.unpack("<II", d[at + 8:at + 16])
            at += size
        self.names, table = {}, []
        for i in range(sym[1] if sym else 0):
            x, t, s, desc, v = struct.unpack("<IBBHQ", d[sym[0] + i * 16:sym[0] + i * 16 + 16]); e = d.find(b"\0", sym[2] + x); n = d[sym[2] + x:e].decode("utf-8", "replace"); table.append(n)
            if not t & 0xE0 and t & 0xE == 0xE and n: self.names.setdefault(v, n)
        self.doors = {}  # address of a stub or a pointer -> the name of what the system has there
        for name, addr, size, off, flags, r1, r2 in self.sections:
            kind = flags & 0xFF
            if kind in (6, 7, 8) and ind:
                step = r2 if kind == 8 else 8
                for i in range(size // step):
                    k = struct.unpack("<I", d[ind[0] + (r1 + i) * 4:ind[0] + (r1 + i) * 4 + 4])[0]
                    if k < len(table): self.doors[addr + i * step] = table[k]
        self.code = [(a, s, o) for n, a, s, o, f, _, _ in self.sections if f & 0x80000400 and n not in ("__stubs", "__stub_helper", "__objc_stubs")]
        self.starts, a = [], self.base
        if starts:
            p, end = starts[0], starts[0] + starts[1]
            while p < end:
                v = shift = 0
                while True:
                    b = d[p]; p += 1; v |= (b & 0x7F) << shift; shift += 7
                    if not b & 0x80: break
                if not v: break
                a += v; self.starts.append(a)
        self.bind(); self.cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); self.cs.detail = True

    def bind(self):
        """Pointers that chained fixups bind (newer apps have no table of them)"""
        for vm, vs, off, fs, name in self.segments: pass

    def section(self, a): return next((s for s in self.sections if s[1] <= a < s[1] + s[2]), None)

    def raw(self, a, n):
        s = self.section(a); return self.d[s[3] + a - s[1]:s[3] + a - s[1] + n] if s and s[3] else b""

    def pointer(self, a):
        """What a pointer in the data points to. Newer apps keep them chained: the low 36 bits are the target"""
        r = self.raw(a, 8)
        if len(r) < 8: return 0
        v = struct.unpack("<Q", r)[0]; ok = lambda x: any(s[1] <= x < s[1] + s[2] for s in self.sections)
        return v if ok(v) else (v & 0xFFFFFFFFF) + (0 if ok(v & 0xFFFFFFFFF) else self.base)

    def text(self, a, most=200):
        b = self.raw(a, most); e = b.find(b"\0"); return b[:e if e >= 0 else most].decode("utf-8", "replace")

    def says(self, a, read):
        """What lies at an address, as far as it means something: read=True if the code takes the value there, False if it takes the address"""
        if a in self.doors: return self.doors[a] if read else "&" + self.doors[a]
        s = self.section(a); n = s[0] if s else ""
        if n in ("__cstring", "__const") and not read:
            t = self.text(a); return json.dumps(t) if len(t) > 1 and t.isprintable() else None
        if n == "__objc_selrefs" and read: return "@selector(" + self.text(self.pointer(a)) + ")"
        if n == "__objc_methname": return "@selector(" + self.text(a) + ")"
        if n == "__cfstring" and not read: return "@" + json.dumps(self.text(self.pointer(a + 16)))
        if n in ("__objc_classrefs", "__got") and read:
            t = self.pointer(a); return self.names.get(t) or None
        return self.names.get(a)

    def function(self, a):
        i = bisect.bisect_right(self.starts, a) - 1
        if i < 0: return None
        end = self.starts[i + 1] if i + 1 < len(self.starts) else min(s + n for s, n, _ in self.code if s <= a < s + n)
        return self.starts[i], end

    @functools.lru_cache(512)
    def read(self, start, end): return list(self.cs.disasm(self.raw(start, end - start), start))


class Way:
    """One way through a function, with what is known of every register: expressions of the system's answers"""

    def __init__(self, im): self.im, self.reg, self.slot, self.flags, self.calls = im, {}, {}, None, []

    def value(self, i, o):
        if o.type == x86.X86_OP_REG: return self.reg.get(WHOLE.get(i.reg_name(o.reg)))
        if o.type == x86.X86_OP_IMM: return o.imm
        if o.mem.base == x86.X86_REG_RIP: return self.im.says(i.address + i.size + o.mem.disp, True)
        b = i.reg_name(o.mem.base) if o.mem.base else ""
        if b in ("rbp", "rsp") and not o.mem.index: return self.slot.get((b, o.mem.disp))
        v = self.reg.get(WHOLE.get(b))
        if isinstance(v, str) and v.startswith("&_") and not o.mem.disp and not o.mem.index: return v[1:]
        if isinstance(v, str) and v.startswith("_") and "(" not in v and not o.mem.disp and not o.mem.index: return v
        return f"{v}→{o.mem.disp:#x}" if isinstance(v, tuple) or isinstance(v, str) and "(" in v else None

    def called(self, i):
        o = i.operands[0]
        if o.type == x86.X86_OP_IMM: return self.im.doors.get(o.imm) or self.im.names.get(o.imm) or f"sub_{o.imm - self.im.base:x}"
        if o.type == x86.X86_OP_MEM and o.mem.base == x86.X86_REG_RIP: return self.im.doors.get(i.address + i.size + o.mem.disp) or "?"
        v = self.value(i, o); return v if isinstance(v, str) and "(" not in v else "?"

    def step(self, i):
        m, ops = i.mnemonic, i.operands
        if m == "call":
            name = self.called(i)
            if KEEPS.match(name): self.reg["rax"] = self.reg.get("rdi"); keep = self.reg["rax"]
            elif QUIET.match(name): keep = None; self.reg["rax"] = None
            else:
                args = [self.reg.get(r) for r in ARGS]
                call = Call(name, args, i.address, len(self.calls), self.reg.get("r13")); self.calls.append(call); keep = call
            for r in ("rcx", "rdx", "rsi", "rdi", "r8", "r9", "r10", "r11"): self.reg[r] = None
            if isinstance(keep, Call): self.reg["rdx"] = Second(keep)
            self.reg["rax"] = keep; return
        if m in ("test", "cmp"): self.flags = (m, [self.value(i, o) for o in ops], i.address); return
        if m.startswith("mov") and len(ops) == 2:
            v = self.value(i, ops[1]); self.put(i, ops[0], v); return
        if m == "lea":
            o = ops[1]; a = i.address + i.size + o.mem.disp if o.mem.base == x86.X86_REG_RIP else None; b = i.reg_name(o.mem.base) if o.mem.base else ""
            v = self.im.says(a, False) if a else ("slot", b, o.mem.disp) if b in ("rbp", "rsp") else None; self.put(i, ops[0], v if v is not None or not a else ("address", a)); return
        if m == "xor" and len(ops) == 2 and ops[0].type == ops[1].type == x86.X86_OP_REG and ops[0].reg == ops[1].reg: self.put(i, ops[0], 0); return
        if m in ("and", "or", "shr", "shl", "sar", "add", "sub") and ops and ops[0].type == x86.X86_OP_REG:
            old = self.value(i, ops[0]); self.flags = (m, [old], i.address); self.put(i, ops[0], old if m in ("and", "or", "shl", "shr") and not isinstance(old, int) else None); return
        if m.startswith("set"): self.put(i, ops[0], Cond(m[3:], self.flags)); return
        if m in ("push", "nop", "ret", "pop") or m.startswith("j"): return
        for r in i.regs_access()[1] if ops else []:
            w = WHOLE.get(i.reg_name(r))
            if w: self.reg[w] = None

    def put(self, i, o, v):
        if o.type == x86.X86_OP_REG:
            w = WHOLE.get(i.reg_name(o.reg))
            if w: self.reg[w] = v
        elif o.type == x86.X86_OP_MEM and o.mem.base and i.reg_name(o.mem.base) in ("rbp", "rsp") and not o.mem.index: self.slot[i.reg_name(o.mem.base), o.mem.disp] = v


class Second:
    def __init__(self, call): self.call = call


class Cond:
    def __init__(self, how, flags): self.how, self.flags = how, flags


class Call:
    def __init__(self, name, args, at, n, swift_self): self.name, self.args, self.at, self.n, self.me = name, args, at, n, swift_self


def small(lo, hi):
    """Swift keeps a text of up to 15 letters in the value itself"""
    if isinstance(lo, int) and isinstance(hi, int):
        b = struct.pack("<QQ", lo & (1 << 64) - 1, hi & (1 << 64) - 1); n = b[15] & 0xF
        if b[15] >> 4 == 0xE and b[:n].decode("latin-1").isprintable() and n: return json.dumps(b[:n].decode("latin-1"))
    return None


_told = {}


def plain(name):
    if name.startswith(("_$s", "$s", "_$S")):
        if name not in _told:
            import subprocess
            for tool in ("swift-demangle", *sorted(Path("/nix/store").glob("*-swift-toolchain-*/usr/bin/swift-demangle"))):
                try: _told[name] = subprocess.run([str(tool), "-compact", "-simplified", name.lstrip("_")], capture_output=True, text=True).stdout.strip() or name; break
                except OSError: continue
            else: _told[name] = name
        return _told[name]
    return name.lstrip("_") if not name.startswith("sub_") else "the app's own " + name


def show(v, deep=3):
    if v is None: return "?"
    if isinstance(v, int): return hex(v) if abs(v) > 4096 else str(v)
    if isinstance(v, str): return re.sub(r"_OBJC_CLASS_\$_", "", v)
    if isinstance(v, tuple): return "&place" if v[0] == "slot" else "…"
    if isinstance(v, Second): return "2nd of " + show(v.call, 0)
    if isinstance(v, Cond): return f"({v.how} {', '.join(show(x, deep) for x in (v.flags or ('', []))[1])})"
    if not deep: return plain(v.name) + "(…)"
    a = v.args
    if v.name.startswith("_objc_msgSend") or v.name.startswith("_objc_msgSend$"):
        sel = v.name.split("$", 1)[1] if "$" in v.name else show(a[1], 0).removeprefix("@selector(").rstrip(")"); n = sel.count(":"); return f"[{show(a[0], deep - 1)} {sel}" + ("" if not n else " with " + ", ".join(show(x, deep - 1) for x in a[2:2 + n])) + "]"
    if v.name.startswith("_objc_alloc"): return f"{plain(v.name)}({show(a[0], deep - 1)})"
    out, k = [], 0
    while k < 6:
        t = small(a[k], a[k + 1]) if k < 5 else None
        if t: out.append(t); k += 2; continue
        out.append("?" if isinstance(a[k], Second) and k and isinstance(a[k - 1], Call) else show(a[k], deep - 1)); k += 1
    while out and out[-1] in ("?",): out.pop()
    return f"{plain(v.name)}({', '.join(out)})"


def shortest(ins, target):
    """The shortest way through the function to an address, as a list of instructions, and the block starts"""
    at = {i.address: k for k, i in enumerate(ins)}; todo = collections.deque([0]); came = {0: None}; goal = at.get(target)
    while todo:
        k = todo.popleft()
        if k == goal: break
        i = ins[k]; nxt = []
        if i.mnemonic.startswith("j") and i.operands and i.operands[0].type == x86.X86_OP_IMM and i.operands[0].imm in at: nxt.append(at[i.operands[0].imm])
        if i.mnemonic not in ("jmp", "ret", "ud2") and k + 1 < len(ins): nxt.append(k + 1)
        for n in nxt:
            if n not in came: came[n] = k; todo.append(n)
    if goal not in came: return None
    way = []; k = goal
    while k is not None: way.append(k); k = came[k]
    return [ins[k] for k in reversed(way)]


SAYS = {"je": "is nothing", "jne": "is something", "js": "is negative", "jns": "is not negative", "jb": "is too small", "jae": "is too large", "jl": "is too small", "jg": "is too large", "jge": "is too large", "jle": "is too small", "ja": "is too large", "jbe": "is too small", "jo": "overflows"}


def verdict(im, address):
    """(the last question to the system on which the way to this address depends, its words, the way)"""
    f = im.function(address)
    if not f: return None
    way = shortest(im.read(*f), address)
    if not way: return None
    w = Way(im); last = None
    for k, i in enumerate(way):
        if i.mnemonic.startswith("j") and i.mnemonic != "jmp" and w.flags and k + 1 < len(way):
            taken = way[k + 1].address != i.address + i.size; last = (i, taken, w.flags, list(w.calls))
        w.step(i)
    return {"function": f[0] - im.base, "last branch": last, "calls": w.calls, "way": way}


def asked(v):
    """The call inside a value"""
    if isinstance(v, Call): return v
    if isinstance(v, Second): return v.call
    if isinstance(v, Cond) and v.flags: return next((asked(x) for x in v.flags[1] if asked(x)), None)
    return None


def reason(im, address):
    """The sentence for a place where the app ends itself, or None"""
    r = verdict(im, address)
    if not r or not r["last branch"]: return None, r
    i, taken, (how, values, where), calls = r["last branch"]; call = next((asked(v) for v in values if asked(v)), None)
    if not call: return None, r
    other = [v for v in values if not asked(v)]; m = i.mnemonic if taken else {"je": "jne", "jne": "je", "js": "jns", "jns": "js", "jb": "jae", "jae": "jb", "jl": "jge", "jge": "jl", "jg": "jle", "jle": "jg", "ja": "jbe", "jbe": "ja"}.get(i.mnemonic, i.mnemonic)
    if how == "cmp" and m in ("je", "jne") and other: says = ("is " if m == "je" else "isn't ") + show(other[0])
    elif how == "test" and other and isinstance(other[0], int): says = ("doesn't have " if m == "je" else "has ") + f"bit {other[0]:#x}"
    else: says = SAYS.get(m, m)
    return {"question": show(call), "function": plain(call.name), "raw": call.name, "ends the app when it": says, "at": address - im.base}, r


def binary(app, image):
    """The file of an image that the witness named, inside the app"""
    found = [p for p in Path(app).rglob(image) if p.is_file() and not p.is_symlink()]
    return next((p for p in found if p.parent.name == "MacOS"), found[0] if found else None)


def death(app, result):
    r = json.loads(Path(result).read_text()); log = r.get("log", ""); i = log.find("WITNESS fault signal")
    if i < 0: return None
    part = log[i:].split("WITNESS fault told")[0].split("[started again]")[0]; signal = re.search(r"signal (\d+)", part)[1]; frames = []
    for l in part.split("\n")[1:]:
        m = re.match(r"\s*(?:at |top of the stack )?(\S.*?)  (\S.*)$", l)
        if m and not l.startswith("registers"): frames.append((m[1], m[2]))
    out = {"app": Path(app).stem, "signal": signal, "stack": [f"{a} {b}" for a, b in frames[:12]], "stack all": frames, "words": []}; own = []
    out["words"] = re.findall(r"(?:Fatal error|Swift/\S+: [^\n]*|panicked at[^\n]*|\S+: Fatal error[^\n]*|terminating[^\n]*|isn't written[^\n]*)", log[:i])[-2:] + re.findall(r"WITNESS exception ([^\n]{0,200})", log[:i])[-1:]
    for n, (image, offset) in enumerate(frames):
        f = binary(app, image)
        if not f: continue
        try: im = Image(f)
        except (PermissionError, ValueError) as e: own.append({"frame": n, "image": image, "closed": str(e)[-70:]}); continue
        if re.fullmatch(r"0x[0-9a-f]+", offset): a = im.base + int(offset, 16)
        else:
            m = re.fullmatch(r"(.+)\+0x([0-9a-f]+)", offset); a = next((v for v, s in im.names.items() if s.lstrip("_") == m[1].lstrip("_")), None) if m else None
            if a is None: continue
            a += int(m[2], 16)
        if n == 0:
            why, _ = reason(im, a); own.append({"frame": 0, "image": image, "at": a - im.base, "why": why}); out["verdict"] = why
            if why: break
            continue
        f = im.function(a)  # a frame above: which call it was in
        ins = im.read(*f) if f else []; k = next((k for k, x in enumerate(ins) if x.address + x.size == a), None)
        if k is None: own.append({"frame": n, "image": image, "at": a - im.base}); continue
        way = shortest(ins, ins[k].address); w = Way(im)
        for x in way or [ins[k]]: w.step(x)
        call = w.calls[-1] if w.calls and w.calls[-1].at == ins[k].address else None; own.append({"frame": n, "image": image, "at": a - im.base, "was asking": show(call) if call else None})
        if "verdict" not in out and call and NEVER.search(call.name): out["verdict"], _ = reason(im, ins[k].address)
        if len([o for o in own if "was asking" in o]) >= 4: break
    out["the app's own places"] = own; out["between"] = [f"{a} {b}" for a, b in frames[:next((o["frame"] for o in own if "at" in o), 6)]]
    return out


PLUMBING = re.compile(r"^(linux_syscall|dserver_rpc|sys_pthread|_darling_bsd|abort|perror|__stack|abort_message|_ZL28demangling|_ZL15_objc_term|_ZSt11__term|_ZN10__cxxabiv1|__cxa_|_objc_exception|objc_exception|-\[NSException|\+\[NSException|0x|0$|\$ss17_assertionFailure|swift_unexpectedError|swift_reportError|\$s7SwiftUI8_(missing|neutral)|__CFRUNLOOP|_dispatch_|__block_literal|_ZSt9terminate|_ZSt11__term|objc_(release|retain|msgSend|autorelease)|object_getClass|_ZN19AutoreleasePool|CFRelease|__CFArrayReleaseValues|_malloc_|__NSThread__main|thread_start|_pthread_start|seam_|teach\+)")


def kind(d):
    """What sort of end it was, in words that say what to do about it, without knowing any class: (kind, who, sentence)"""
    v, frames, words = d.get("verdict"), d["stack all"], d["words"]
    names = [re.sub(r"\+0x[0-9a-f]+$", "", b) for a, b in frames]
    for size in range(2, len(names) // 2):  # the same stretch over and over: a circle
        for at in range(0, min(30, len(names) - 2 * size)):
            ring = names[at:at + size]
            if all(n == ring[k % size] for k, n in enumerate(names[at:-1])) and len({n for n in ring if not PLUMBING.match(n)}) > 1:
                shift = min(range(size), key=lambda k: ring[k]); ring = [n for n in ring[shift:] + ring[:shift] if not PLUMBING.match(n)]
                return "circle", " < ".join(ring), "runs in a circle until the stack is full"
    if v: return "answer", v["function"] if "[" not in v["question"][:1] else v["question"], v["ends the app when it"]
    raised = next((w for w in words if re.match(r"\w+(Exception|Error)\w*: ", w)), None); mine = next((o["was asking"] for o in d["the app's own places"] if o.get("was asking")), None)
    system = next((f"{a} {b}" for (a, b), n in zip(frames, names) if not PLUMBING.match(n)), "")
    if any("NSException" in f"{b}" or "exception_throw" in b for a, b in frames[:14]) or raised: return "refused", system, f"raised {raised or 'an exception'}; the app was asking {mine}"
    if d["signal"] in ("4", "5", "6") and frames and any(re.search("abort|assertionFailure", b) for a, b in frames[:7]): return "given up", system, "ended itself; " + (words[-1] if words else "no words")
    return "damaged", system, "a bad address: something was freed too early, or never was what it seemed"


def run(results, apps, out):
    from concurrent.futures import ProcessPoolExecutor
    todo = []
    for f in sorted(Path(results).glob("*.json")):
        if "WITNESS fault signal" in f.read_text():
            app = next((p for p in sorted(Path(apps, f.stem).glob("**/*.app")) if ".app/" not in str(p.relative_to(apps))), None); todo.append((f.stem, app, f))
    got = {}
    with ProcessPoolExecutor(3) as pool:
        for (name, app, f), d in zip(todo, pool.map(_one, todo)): got[name] = d
    Path(out).write_text(json.dumps(got, indent=1, ensure_ascii=False)); by = collections.defaultdict(list)
    for name, d in got.items():
        if "trouble" in d: print(f"{name}: {d['trouble']}"); continue
        by[d["kind"], d["who"]].append(name)
    print(f"{len(got)} apps ended; {sum('verdict' in d and bool(d['verdict']) for d in got.values())} of them say which answer of the system ended them")
    for (k, who), names in sorted(by.items(), key=lambda x: (-len(x[1]), x[0])):
        d = got[names[0]]; print(f"\n{k:9} {', '.join(names)}\n    {who[:420]}\n    {d['sentence'][:300]}")


def _one(x):
    name, app, f = x
    if app is None: return {"trouble": "the app isn't there"}
    try: d = death(app, f); d["kind"], d["who"], d["sentence"] = kind(d); d.pop("stack all"); return d
    except Exception as e: return {"trouble": repr(e)[:200]}


def debts(app):
    """Every place at which the app ends because an answer of the system is nothing"""
    found = collections.defaultdict(list); app = Path(app)
    files = [p for p in app.rglob("*") if p.is_file() and not p.is_symlink() and (p.parent.name == "MacOS" or p.suffix == ".dylib" or ".framework/" in str(p) and p.name == p.parts[[k for k, x in enumerate(p.parts) if x.endswith(".framework")][-1]][:-10])]
    for p in files:
        try: im = Image(p)
        except (PermissionError, ValueError, struct.error, IndexError): continue
        for a, end in zip(im.starts, im.starts[1:] + [0]):
            f = im.function(a)
            if not f or f[1] - f[0] > 60000 or b"\x0f\x0b" not in im.raw(f[0], f[1] - f[0]): continue
            ins = im.read(*f); seen = set()
            for i in ins:
                if i.mnemonic == "ud2":
                    try: why, _ = reason(im, i.address)
                    except Exception: continue
                    if why and why["raw"] not in seen and not why["raw"].startswith("sub_") and why["raw"] != "?": found[why["raw"]].append((p.name, why)); seen.add(why["raw"])
    return found


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["death"] and len(a) == 3: print(json.dumps(_one(("", Path(a[1]), Path(a[2]))), indent=1, ensure_ascii=False))
    elif a[:1] == ["run"] and len(a) == 4: run(*a[1:])
    elif a[:1] == ["at"] and len(a) == 3:
        im = Image(a[1]); why, r = reason(im, im.base + int(a[2], 16)); print(json.dumps(why, indent=1, ensure_ascii=False))
        if r: print("the way there:", *[f"  {c.at - im.base:#x} {show(c)}" for c in r["calls"][-8:]], sep="\n")
    elif a[:1] == ["debts"] and len(a) == 2:
        d = debts(a[1])
        for name, some in sorted(d.items(), key=lambda x: -len(x[1])): print(f"{len(some):4} {plain(name)[:150]}   e.g. {some[0][1]['question'][:160]} {some[0][1]['ends the app when it']}")
    else: sys.exit(__doc__)
