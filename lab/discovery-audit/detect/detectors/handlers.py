"""The app hands over a block and waits; the body never names it, or only throws it away."""
import re
from kit import detector, lead, title, place, bare, names

BLOCK = re.compile(r"\(\s*\^|\bdispatch_block_t\b|Handler\b|\w*Completion\w*(?:Block|Handler)?\b|\w+Block\b(?!s)|\w*Callback\b")
WORDS = re.compile(r"(?:[hH]andler|[cC]ompletion|[bB]lock|[cC]allback|[rR]eply|[pP]roc)$")


@detector("handler-dropped", "A completion handler or callback is accepted and never called or kept", learned="files-handlers-never-called")
def find(c):
    for m in c.src.live:
        if c.src.stands_for_others(m) or not c.src.ours(m.path): continue
        for type_, name in m.params:
            if BLOCK.search(type_) and ("^" in type_ or "*" not in type_) and WORDS.search(name) and not names(name, bare(m.body)):
                if re.search(r"\[NSException\s+raise|NSInvalidAbstractInvocation|doesNotRecognizeSelector|objc_exception_throw|@throw", m.body): continue
                if "updateHandler" in name or re.search(r"\bself\b[^;]*\b" + re.escape(m.name.split(":")[0][1:]), m.body) and names(name, m.body): continue
                if any(re.search(r"[aA]vailable|[sS]upported$", n) and re.match(r"return (?:NO|false|0);$", bare(o.body)) for o in c.of.get(m.cls, ()) for n in (o.name,)): continue  # the app was told that there is none
                yield lead(title(m), f"`{name}` ({type_}) is never named in the body", place(m), c.use.method(m.cls, m.name)); break
    for f in c.src.functions:
        if f.static or not c.src.ours(f.path): continue
        for type_, name in f.params:
            if (BLOCK.search(type_) or re.search(r"(?:Proc|CallBack|Callback)\b", type_)) and WORDS.search(name) and not names(name, bare(f.body)):
                yield lead(f.name, f"`{name}` ({type_}) is never named in the body", place(f), c.use.symbol(f.name)); break
