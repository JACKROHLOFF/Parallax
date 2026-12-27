"""Worked out and never used: the line that would have done something with it is missing."""
import re
from kit import detector, lead, title, place

SET = re.compile(r"(?:^|[;{}])\s*(?!return\b|else\b|goto\b|static\b|extern\b|typedef\b|case\b)(?:const\s+|__block\s+)?([A-Za-z]\w*(?:\s*<[^<>;=]*>)?(?:\s*\*+\s*|\s+))(\w+)\s*=\s*([^;=][^;]*);", re.S)
QUIET = re.compile(r"__unused|__attribute__|\(void\)|__strong|__autoreleasing|NS_VALID|objc_precise|MARK_UNUSED|UNUSED")


@detector("looked-up-and-dropped", "A method asks for a value, keeps it in a variable and never uses it", learned="ui-document-window-has-no-file")
def find(c):
    for x in c.src.live + c.src.functions:
        if not c.src.ours(x.path) or x.path.startswith("written/"): continue
        for m in SET.finditer(x.body):
            v, made = m[2], re.sub(r"\s+", " ", m[3])
            if re.search(rf"\b{re.escape(v)}\b", x.body[:m.start(2)] + x.body[m.end(2):]) or not re.search(r"\[|\w\s*\(", made) or QUIET.search(m[0] + x.note): continue
            if re.search(r"\b(?:alloc|retain|copy|new)\b|Create|lock|Lock|decode_|nextUnsigned|nextInt|\bread\b|recv|write|\bstat\b", made): continue  # called for what it does
            line = x.line + x.body[:m.start(2)].count("\n"); meth = hasattr(x, "cls")
            yield lead(title(x) if meth else x.name, f"`{v}` = `{made[:80]}` is never used", f"{x.path}:{line}", c.use.method(x.cls, x.name) if meth else c.use.symbol(x.name))
