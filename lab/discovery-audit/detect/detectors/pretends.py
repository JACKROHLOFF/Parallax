"""Says yes and has done nothing."""
import re
from kit import detector, lead, title, place, bare, names

STATUS = re.compile(r"\b(?:OSStatus|OSErr|CVReturn|kern_return_t|IOReturn|CGError|int|long|ssize_t|Boolean|BOOL|bool|SInt32|ACFErr|DAReturn|AXError|MTLError|CFStatus)\b")
GOOD = re.compile(r"^(?:return \(?(?:0|noErr|YES|true|TRUE|KERN_SUCCESS|kCVReturnSuccess|kIOReturnSuccess|kCGErrorSuccess|errSecSuccess|kAudioHardwareNoError|kDAReturnSuccess|kAXErrorSuccess)\)?;)$")
ONLY = re.compile(r"\breturn\s*\(?\s*([\w-]+)\s*\)?\s*;")
SUCCESS = {"0", "noErr", "YES", "true", "TRUE", "KERN_SUCCESS", "kCVReturnSuccess", "kIOReturnSuccess", "kCGErrorSuccess", "errSecSuccess"}
OUT = re.compile(r"^(?!.*\bconst\b)(?!.*\b(?:FILE|void|refcon|char|context)\b)\w[\w ]*\*+\s*(?:_Nonnull|_Nullable)?\s*(\w+)$|^\w[\w ]*(?:Ptr)\s+(\w+)$")
ASKS = re.compile(r"^(?:.*(?:Is|Has|Can|Supports|Should|Equal|Get\w*Count|TypeID|Priority|Version|isatty).*|is\w+|has\w+|can\w+)$")


@detector("success-without-work", "A function answers success although its body is empty: the app believes that it was done", learned="runtime-chown-always-succeeds")
def empty(c):
    for f in c.src.functions:
        if not c.src.ours(f.path) or not STATUS.search(f.ret) or not f.params or ASKS.match(f.name): continue
        if re.search(r"Dispose|Flush|Release|Destroy|Close|Free", f.name) or re.search(r"\b(?:Boolean|BOOL|bool)\b", f.ret) and re.search(r"return \(?0", bare(f.body)): continue
        if GOOD.match(bare(f.body)) and (c.use.symbol(f.name) or re.search(r"/(?:xnu_syscall|conversion)/", f.path)): yield lead(f.name, "the whole body: `" + bare(f.body)[:60] + "`", place(f), c.use.symbol(f.name))


@detector("answer-never-written", "A function answers success and leaves the place for its result as it was", learned="files-system-sounds-silent")
def untouched(c):
    for f in c.src.functions:
        if f.static or not c.src.ours(f.path) or not STATUS.search(f.ret): continue
        outs = [n for t, n in f.params if (m := OUT.match(t)) and re.match(r"(?:out|o[A-Z]|p[A-Z]|result|ret|io[A-Z]|\w*(?:Out|Ref|ID|Count|Size|Ptr|Result)$)", n)]
        lost = [n for n in outs if not names(n, bare(f.body))]; says = set(ONLY.findall(f.body))
        if lost and says and says <= SUCCESS and c.use.symbol(f.name): yield lead(f.name, "never writes " + ", ".join(f"`{n}`" for n in lost) + " and returns " + "/".join(sorted(says)), place(f), c.use.symbol(f.name))


@detector("failure-without-error", "A method takes an NSError ** and fails without one: the app can't say why, or takes it for success", learned="files-coordinated-moves-never-run")
def noerror(c):
    for m in c.src.live:
        err = next((n for t, n in m.params if re.search(r"NSError\s*(?:\*|\w+\s*\*)\s*(?:\w+\s*)?\*", t)), None)
        if not err or not c.src.ours(m.path) or c.src.stands_for_others(m) or names(err, bare(m.body)) or re.search(r"raise|@throw", m.body): continue
        fails = re.search(r"\breturn\s*\(?\s*(?:NO|nil|NULL|0)\s*\)?\s*;", m.body)
        if fails or m.ret == "void": yield lead(title(m), f"`{err}` is never named; " + ("returns " + re.sub(r"\s+", " ", fails[0]) if fails else "returns nothing"), place(m), c.use.method(m.cls, m.name))
