"""The source says itself that something is missing."""
import re
from kit import detector, lead, title, place

SAYS = re.compile(r"(?:\b(?:not (?:yet |currently )?(?:implemented|supported|handled|available|honou?red|provided)|(?:does|do|is|are)(?: not|n't) (?:yet|implement|support|read|honou?r|draw|post|call|handle|used)\b|unimplemented|simulat\w+ |pretend|ignored\b(?! (?:by|on) macOS)|for now|Darling (?:has no|doesn't|does not|lacks|cannot|can't)|always (?:returns?|answers?|says?))\b)[^\n]{0,140}", re.I)
FINE = re.compile(r"(?:as|like|just as) (?:on )?(?:macOS|Apple|the Mac)|on macOS (?:too|as well)|macOS (?:does|has|returns|answers|ignores|gives)|documented|QUIRK", re.I)


@detector("says-so-itself", "A comment in the code admits that something is left out", learned="runtime-peer-is-always-root", least=8)
def find(c):
    for x in c.src.live + c.src.functions:
        if not x.note or x.path.startswith("written/") or not c.src.ours(x.path): continue
        m = SAYS.search(x.note)
        if not m or FINE.search(x.note[max(0, m.start() - 160):m.end() + 160]): continue
        meth = hasattr(x, "cls"); apps = c.use.method(x.cls, x.name) if meth else c.use.symbol(x.name)
        low = "/libsystem_kernel/emulation/" in x.path or "darlingserver" in x.path or "libkqueue" in x.path
        if apps or low: yield lead(title(x) if meth else x.name, "“" + re.sub(r"\s+", " ", m[0]).strip(" */") + "”", place(x), apps, low=low)
