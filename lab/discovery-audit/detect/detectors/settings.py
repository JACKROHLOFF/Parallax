"""Kept and never looked at: setting it and reading it back works, and nothing else is different."""
import collections, re
from kit import detector, lead, title, place, bare, names

OWN = re.compile(r"^set(?:Tag|RepresentedObject|Identifier|UserInfo|Delegate|DataSource|Name|Context|Accessibility\w*|Autosave\w*|UserData|Object|Label|Title|Comment\w*|\w*(?:Description|Metadata|Info|Private\w*)):$")
NOTHERE = re.compile(r"TouchBar|RestingTouch|^UI[A-Z]|^HK|^PK|^CLS|Haptic|Handwriting|ScrubberItem|PressureConfig")  # no Mac without extras shows a difference
PLUMBING = re.compile(r"^(?:init|dealloc|copy|mutableCopy|encode|_init|description|debugDescription|isEqual|hash|new|\.cxx|_copy|_encode|awakeFrom|replacementObject)")


@detector("setting-never-read", "What an app sets is stored and nothing ever looks at it", learned="ui-dock-badge-not-shown", least=2)
def find(c):
    inside = collections.defaultdict(list)
    for m in c.src.live: inside[m.cls].append(m)
    for m in c.src.live:
        s = m.name[1:]
        if not re.match(r"set[A-Z]\w*:$", s) or OWN.match(s) or len(m.params) != 1 or c.src.stands_for_others(m) or not c.src.ours(m.path) or NOTHERE.search(m.cls + s): continue
        kept = {a or b for a, b in re.findall(r"\b(_\w+)\s*=[^=]|objc_setAssociatedObject\(\s*self\s*,\s*([^,]+?)\s*,", bare(m.body))}
        if not kept or len(bare(m.body)) > 420: continue
        if re.search(r"\[(?:self|super|_\w+)\s+(?!retain|release|copy|autorelease|isEqual|willChange|didChange|class|mutableCopy)\w+", bare(m.body)): continue  # it does something with it, or tells somebody
        prop = s[3].lower() + s[4:-1]; getters = {prop, "is" + s[3:-1], "_" + prop, s[3:-1]}
        if getters & c.src.sent: continue  # somebody asks
        field = next((k for k in kept if re.search(rf"\b{re.escape(k)}\s*=[^;]*\b{re.escape(m.params[0][1])}\b|{re.escape(k)}\s*,[^;]*\b{re.escape(m.params[0][1])}\b", m.body)), None)
        if not field: continue
        word = re.compile(rf"(?<!\w){re.escape(field)}(?!\w)"); used = False
        for path in c.src.named.get(re.sub(r"\W", "", field), ()):  # anywhere but in the setter, the getter and the ways in and out
            for o in c.src_methods(path):
                if o.name == m.name or o.name[1:] in getters or PLUMBING.match(o.name[1:]): continue
                if word.search(o.body): used = True; break
            if used: break
        if used: continue
        if any(re.search(r"\b" + re.escape(field) + r"\b", f.body) for path in c.src.named.get(re.sub(r"\W", "", field), ()) for f in c.src_functions(path)): continue
        yield lead(title(m), f"`{field}` is read by nobody but its getter; no code asks the getter", place(m), c.use.method(m.cls, m.name))


@detector("constant-never-read", "A name that apps hand over (an attribute, an option) stands in the source only where it is defined", learned="ui-links-look-like-text", least=3)
def constants(c):
    for n, apps in c.use.links.items():
        if not re.match(r"(?:NS|kCA|kCG|kCT|kCI|kCV|kCM|AV|kSec|kCF|kIO|kUT|kMIDI|kVT|MTL|kAudio)[A-Z]\w{6,}$", n) or re.search(r"(?:Notification|Exception|ErrorDomain|VersionNumber|VersionString|Error)$", n): continue
        files = c.src.named.get(n)
        if not files or c.src.words[n] != 1: continue
        f = next(iter(files))
        if not c.src.ours(f): continue
        m = re.search(rf"\b{n}\b\s*=\s*(?:\([^)]*\)\s*)?(?:CFSTR\s*\(\s*|@)?\"([^\"]+)\"|\b{n}\b\s*(=)\s*[-\d.]", c.text(f))
        if not m or m[2]: continue  # a number says all there is to say, and a mere use isn't a definition
        text = re.sub(r"\W", " ", m[1]).split()
        if len(text) == 1 and text[0] != n and c.src.words[text[0]] or m[1] != n and (c.quoted[m[1]] > 1 or "/" in m[1] or m[1] in c.plists): continue  # read by its text
        yield lead(n, f"the only mention is its definition (\"{m[1][:50]}\")", f, apps)
