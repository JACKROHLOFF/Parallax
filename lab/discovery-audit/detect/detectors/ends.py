"""Ends the app, or raises whatever it is given."""
import re
from kit import detector, lead, title, place, bare

TRAP = re.compile(r"^(?:DEBUG_BREAK\s*\(\s*\)|__builtin_trap\s*\(\s*\)|abort\s*\(\s*\)|__builtin_unreachable\s*\(\s*\)|HALT|assert\s*\(\s*(?:0|false|NO)\s*(?:&&[^)]*)?\))\s*;")
HONEST = re.compile(r"abstract|must be overrid|subclass|designated initializer|not a valid|use -|\bcannot be (?:sent|created)|NSRequestConcrete|instead|only be", re.I)


@detector("ends-the-program", "A function that apps call ends the program on purpose", learned="files-proxy-script-ends-app")
def trap(c):
    for x in c.src.functions + c.src.live:
        if c.src.ours(x.path) and TRAP.match(bare(x.body)):
            m = hasattr(x, "cls"); apps = c.use.method(x.cls, x.name) if m else c.use.symbol(x.name)
            if m or apps: yield lead(title(x) if m else x.name, "begins with `" + bare(x.body)[:50] + "`", place(x), apps)


@detector("always-raises", "A method raises on every call, whatever it is given", learned="files-generated-methods-always-raise")
def raises(c):
    for m in c.src.live:
        if c.src.stands_for_others(m) or m.name[1] == "_" or m.name[1:] in ("raise", "doesNotRecognizeSelector:", "dealloc", "init") or m.cls in ("NSProxy", "NSProtocolChecker"): continue  # made to raise, there and on macOS
        apps = c.use.method(m.cls, m.name)
        if not apps: continue
        b = bare(m.body)
        if re.match(r"-(?:add|remove)Observer:", m.name) or m.name == "+init" or "ncremental" in b: continue
        if re.match(r"^(?:\[NSException raise:|@throw\b|\[\[?NSException exceptionWithName)", b) and not HONEST.search(b + m.note) and not re.search(r";\s*(?!return (?:nil|NO|0|NULL)\s*;)\S", b): yield lead(title(m), "`" + b[:110] + "`", place(m), apps)
