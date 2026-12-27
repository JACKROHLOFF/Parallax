"""What macOS calls back inside a call and Darling doesn't: the list of parallel/laws, kept where a missing call can matter to a person"""
import os, re
from pathlib import Path
from kit import detector, lead

LINE = re.compile(r"\s*(\d+) apps\s+(\d+) %\s+\[(\w+) (\S+)\] doesn't call (\S+) \((self|other)\)")
ASKS = re.compile(r"^(?:is[A-Z]|has[A-Z]|can[A-Z]|accepts|wants|layerContents|backgroundColor$|inputContext$|effectiveAppearance$|mouseDownCan|accessibility|title$|identifier$|observeValue|supplemental|resignFirst|becomeFirst|window$)")


@detector("law-not-kept", "macOS makes this callback inside the call for most apps, Darling's own AppKit in a small program doesn't. LAWS=file with what `parallel/laws/laws.py world` says; without it nothing is found", learned="")
def find(c):
    f = os.environ.get("LAWS")
    if not f: return
    for m in LINE.finditer(Path(f).read_text()):
        apps, always, cls, call, back, who = int(m[1]), int(m[2]), *m.groups()[2:]
        if always < 60 or ASKS.match(back): continue  # a rule with many exceptions, or a question whose answer Darling may take another way
        yield lead(f"[{cls} {call}] {back} {who}", f"macOS calls `{back}` on {'the object itself' if who == 'self' else 'another object'} in {always} of 100 such calls, in {apps} recorded apps; Darling doesn't", "", c.use.method(cls, "-" + call))
