"""values.py: something to give to an argument of any public type, in the words that probe.m understands. value(type, name, v) is another one for every v: even and odd ones differ in kind (yes and no, two things
and one), and a call's arguments have different numbers, so that it shows which of them ended up where: args(method, 0) and args(method, 1) are two whole calls without anything in common."""
import random, re
from interface import generics, getter, parts, plain, setter

def pick(some, v): return some[v % len(some)]
def texts(v): return [f"text {v + 100 * n + 1}" for n in range(2 - v % 2)]


MAKES = {  # classes of Foundation, AppKit and others that nobody has to ask how to make
    "NSString": lambda v: f"text {v + 1}", "NSMutableString": lambda v: f"text {v + 1}", "NSNumber": lambda v: {"n": 7 + v}, "NSURL": lambda v: {"url": f"https://example.com/{v + 1}"}, "NSDate": lambda v: {"date": 1000.5 + 86400 * v},
    "NSData": lambda v: {"data": f"bytes {v + 1}"}, "NSMutableData": lambda v: {"data": f"bytes {v + 1}"}, "NSUUID": lambda v: {"uuid": f"00000001-0000-0000-0000-{v + 1:012d}"}, "NSError": lambda v: {"error": ["lab.domain", 5 + v]},
    "NSAttributedString": lambda v: {"text": f"styled {v + 1}"}, "NSMutableAttributedString": lambda v: {"text": f"styled {v + 1}"}, "NSObject": lambda v: f"text {v + 1}", "NSNull": lambda v: {"null": 1},
    "NSDecimalNumber": lambda v: say("NSDecimalNumber", "decimalNumberWithString:", f"{v + 1}.25"), "NSLocale": lambda v: say("NSLocale", "localeWithLocaleIdentifier:", pick(["fr_FR", "de_DE"], v)), "NSTimeZone": lambda v: say("NSTimeZone", "timeZoneWithName:", pick(["Europe/Paris", "Asia/Tokyo"], v)),
    "NSCalendar": lambda v: say("NSCalendar", "calendarWithIdentifier:", {"const": pick(["NSCalendarIdentifierGregorian", "NSCalendarIdentifierISO8601"], v)}), "NSDateComponents": lambda v: new("NSDateComponents", then=[["setYear:", [2001 + v]], ["setMonth:", [3 + v]]]),
    "NSPersonNameComponents": lambda v: new("NSPersonNameComponents", then=[["setGivenName:", [pick(["Ada", "Alan"], v)]], ["setFamilyName:", [pick(["Lovelace", "Turing"], v)]]]), "NSPredicate": lambda v: say("NSPredicate", "predicateWithValue:", v % 2 == 0), "NSIndexSet": lambda v: say("NSIndexSet", "indexSetWithIndex:", 3 + v),
    "NSMeasurement": lambda v: new("NSMeasurement", "initWithDoubleValue:unit:", 1.5 + v, say("NSUnitLength", "meters")), "NSUnit": lambda v: say("NSUnitLength", pick(["meters", "kilometers"], v)), "NSURLRequest": lambda v: say("NSURLRequest", "requestWithURL:", {"url": f"https://example.com/{v + 1}"}),
    "NSUserActivity": lambda v: new("NSUserActivity", "initWithActivityType:", f"lab.activity{v + 1}"), "NSProgress": lambda v: say("NSProgress", "progressWithTotalUnitCount:", 10 + v), "NSOperationQueue": lambda v: say("NSOperationQueue", "mainQueue"), "NSBundle": lambda v: say("NSBundle", "mainBundle"),
    "NSIndexPath": lambda v: say("NSIndexPath", "indexPathWithIndex:", 2 + v), "NSValue": lambda v: say("NSValue", "valueWithSize:", [3 + v, 4 + v]), "NSRunLoop": lambda v: say("NSRunLoop", "mainRunLoop"), "NSDateInterval": lambda v: new("NSDateInterval", "initWithStartDate:duration:", {"date": 1000.5}, 60 + v),
    "NSColor": lambda v: say("NSColor", "colorWithSRGBRed:green:blue:alpha:", 0.25, 0.25 + v % 4 / 8, 0.75, 1), "NSFont": lambda v: say("NSFont", "systemFontOfSize:", 13 + v), "NSImage": lambda v: new("NSImage", "initWithSize:", [16 + v, 16 + v]), "NSView": lambda v: new("NSView", "initWithFrame:", [0, 0, 100 + v, 50]),
    "NSWindow": lambda v: new("NSWindow", "initWithContentRect:styleMask:backing:defer:", [50, 50, 200 + v, 100], 15, 2, True), "NSMenu": lambda v: new("NSMenu", "initWithTitle:", f"Menu {v + 1}"), "NSViewController": lambda v: new("NSViewController", then=[["setView:", [new("NSView", "initWithFrame:", [0, 0, 100, 50])]]]),
    "UTType": lambda v: say("UTType", "typeWithIdentifier:", pick(["public.png", "public.plain-text"], v)), "CLLocation": lambda v: new("CLLocation", "initWithLatitude:longitude:", 48.5 + v, 2.25), "NSExpression": lambda v: say("NSExpression", "expressionForConstantValue:", {"n": 3 + v}),
    "NSItemProvider": lambda v: new("NSItemProvider"), "NSURLSessionConfiguration": lambda v: say("NSURLSessionConfiguration", "ephemeralSessionConfiguration"), "NSURLSession": lambda v: say("NSURLSession", "sharedSession"), "NSFileHandle": lambda v: say("NSFileHandle", "fileHandleWithNullDevice"),
    "NSBezierPath": lambda v: say("NSBezierPath", "bezierPathWithRect:", [0, 0, 10 + v, 10]), "NSSortDescriptor": lambda v: say("NSSortDescriptor", "sortDescriptorWithKey:ascending:", f"key{v + 1}", True), "NSURLComponents": lambda v: say("NSURLComponents", "componentsWithString:", f"https://example.com/{v + 1}"),
    "NSDateFormatter": lambda v: new("NSDateFormatter"), "NSNumberFormatter": lambda v: new("NSNumberFormatter"), "NSFormatter": lambda v: new("NSDateFormatter"), "NSNotification": lambda v: say("NSNotification", "notificationWithName:object:", f"lab.note{v + 1}", None), "NSRegularExpression": lambda v: new("NSRegularExpression", "initWithPattern:options:error:", "a+", 0, None),
    "NSSet": lambda v: {"set": texts(v)}, "NSMutableSet": lambda v: {"set": texts(v)}, "NSOrderedSet": lambda v: {"ordered": texts(v)}, "NSArray": lambda v: texts(v), "NSMutableArray": lambda v: texts(v),
    "NSDictionary": lambda v: {"dict": [["key", f"text {v + 1}"]]}, "NSMutableDictionary": lambda v: {"dict": [["key", f"text {v + 1}"]]}, "NSCoder": None, "NSKeyedUnarchiver": None, "NSInvocation": None, "NSZone": None,
}
FREE = {"struct __CFString": "NSString", "struct __CFURL": "NSURL", "struct __CFArray": "NSArray", "struct __CFDictionary": "NSDictionary", "struct __CFNumber": "NSNumber", "struct __CFData": "NSData", "struct __CFDate": "NSDate", "struct __CFSet": "NSSet", "struct __CFError": "NSError", "struct __CFLocale": "NSLocale"}
DRAWN = {"struct CGColor": lambda v: {"on": MAKES["NSColor"](v), "sel": "CGColor", "args": []}, "struct CGImage": lambda v: {"on": MAKES["NSImage"](v), "sel": "CGImageForProposedRect:context:hints:", "args": [None, None, None]}}
ALONE = {"MTLDevice": {"made": "MTLCreateSystemDefaultDevice"}}


class Unknown(Exception): pass


def say(on, sel, *args): return {"on": on, "sel": sel, "args": list(args)}
def new(on, sel="init", *args, then=None): return {"on": on, "make": 1, "sel": sel, "args": list(args), **({"then": then} if then else {})}


class Values:
    def __init__(self, interface, works=None):
        self.i, self.works = interface, works or {}  # works: {class: [the ways of making it that gave one, the best first]}

    def value(self, t, name="", v=0, deep=0):
        i = self.i
        said, r = re.sub(r"\s*\bconst$", "", plain(t)), i.real(t)
        if said in i.typed and i.code(t) == "@" and said != "id":
            some = [n for n in i.typed[said] if i.vars[n].get("when", ";").endswith(";")] or i.typed[said]
            return {"const": some[v % len(some)]}
        c = i.code(t)
        if c == "B": return v % 2 == 0
        if m := re.match(r"enum (\w+)$", r): return self.case(m[1], v)
        if len(c) == 1 and c in "cCsSiIqQ": return 3 + 4 * v
        if c in ("d", "f"): return 1.5 + 0.75 * v
        if c == "@?":
            result, takes = parts(r)
            return {"block": i.code(result)[0] + "".join(k[0] if k != "@?" else "?" for k in map(i.code, takes))}
        if c.startswith("{"): return [600 if x == "timescale" else 1 if x in ("flags", "alpha") else 0 if x == "epoch" else 3 + 10 * v + n for n, x in enumerate(self.fields(r))]
        if c == ":": return {"sel": pick(["description", "hash"], v)}
        if c == "#": return {"class": pick(["NSString", "NSNumber"], v)}
        if c == "*": return f"text {v + 1}"
        if c == "^@": return 1
        if c.startswith("^"):
            to = r.removeprefix("const ").rstrip("* ").strip()
            if to in FREE: return MAKES[FREE[to]](v)
            if to in DRAWN: return DRAWN[to](v)
            raise Unknown(t)
        if c != "@": raise Unknown(t)
        if "OS_dispatch_queue" in r: return {"queue": pick(["main", "own"], v)}
        if m := re.match(r"(?:id|NSObject)<(.*)>(?: ?\*)?$", r): return self.follower([x.strip() for x in m[1].split(",")], v, deep)
        if r in ("id", "instancetype"): return f"text {v + 1}"
        cls, inner = generics(r)
        if cls not in i.classes: return f"text {v + 1}"  # a class's own parameter: ObjectType
        if inner and cls in ("NSArray", "NSMutableArray", "NSSet", "NSMutableSet", "NSOrderedSet", "NSMutableOrderedSet"):
            some = [self.value(inner[0], name, v + 100 * n, deep + 1) for n in range(2 - v % 2)]
            return some if "Array" in cls else {"ordered" if "Ordered" in cls else "set": some}
        if len(inner) == 2 and cls in ("NSDictionary", "NSMutableDictionary"): return {"dict": [[self.value(inner[0], name, v, deep + 1), self.value(inner[1], name, v, deep + 1)]]}
        if cls == "NSURL" and re.search(r"file|folder|director|path|destination|bundle", name, re.I): return {"file": f"/private/tmp/lab-{v + 1}"}
        if cls in MAKES:
            if MAKES[cls] is None: raise Unknown(t)
            return MAKES[cls](v)
        if cls.startswith("NSUnit") and (units := [m["n"] for m in i.classes[cls]["has"] if m["k"] == "p" and "class" in m["is"]]): return say(cls, units[v % len(units)])
        return self.maker(cls, v, deep)

    def fields(self, r):
        name = re.sub(r"^(const )?(struct )?", "", r)
        out = []
        for x in (self.i.structs.get(name) or {"has": []})["has"]: out += self.fields(self.i.real(x[0])) if self.i.code(x[0]).startswith("{") else [x[1]]
        return out

    def case(self, name, v):
        some = [int(x[1]) for x in (self.i.enums.get(name) or {"has": []})["has"] if x[2] != ""]
        some = list(dict.fromkeys(x for x in some if x)) or [1]
        return some[v % len(some)]

    def follower(self, protocols, v, deep):
        for p in protocols:
            if p in ALONE: return ALONE[p]
            if p in ("NSCopying", "NSSecureCoding", "NSCoding", "NSObject", "NSMutableCopying", "NSItemProviderWriting", "CKRecordValue"): return f"text {v + 1}"
        some = [c for c, x in self.i.classes.items() if protocols[0] in x["of"] and x["by"] == self.i.protocols.get(protocols[0], {}).get("by")]
        if some and not re.search(r"Delegate|DataSource|Observer|Handling$|Handler$", protocols[0]):
            for c in some[v % len(some):] + some[:v % len(some)]:
                try: return self.maker(c, v, deep + 1)
                except Unknown: pass
        told = {}
        for p in protocols: told.update(self.i.told(p))
        return {"methods": told}

    def makers(self, cls):
        """[(+ or -, method)] that give one of a class, as declared by it or, for initializers, by what it inherits from"""
        out, seen = [], set()
        adds = self.i.classes[cls].get("adds")
        for c in self.i.above(cls):
            for m in self.i.classes[c]["has"]:
                if m["k"] not in "+-" or m["n"] in seen or m.get("open"): continue
                gives = re.sub(r"<.*>", "", plain(m["t"])).rstrip("* ")
                if m["k"] == "-" and not re.match(r"init([A-Z]|$)", m["n"]): continue
                if m["k"] == "+" and (c != cls or gives not in ("instancetype", adds or cls) or m["n"] in ("new", "alloc", "allocWithZone:")): continue
                if m["n"] == "initWithCoder:": continue
                seen.add(m["n"])
                if not m.get("bad") and not (len(m["args"]) == 1 and re.sub(r"<.*>", "", plain(m["args"][0][0])).rstrip("* ") == cls): out.append((m["k"], m))
            if c != cls and out: break
        return out

    def args(self, m, v=0, deep=0): return [self.value(t, n, v + 2 * k, deep) for k, (t, n) in enumerate(m["args"])]

    def called(self, cls, sign, m, v=0, deep=0):
        a = self.args(m, v, deep + 1)
        return {"on": cls, **({"make": 1} if sign == "-" else {}), "sel": m["n"], "args": a}

    def maker(self, cls, v=0, deep=0):
        """One of this class, or of a class below it if it is only there to be inherited from"""
        if deep > 4: raise Unknown(cls)
        works = self.works.get(cls)
        if works: return works[v % len(works)] if len(works) > 1 and works[v % len(works)]["sel"] == works[0]["sel"] else works[0]
        some = sorted(self.makers(cls), key=lambda x: (not x[1]["args"], x[1].get("when", ";").split(";")[-1] != "", len(x[1]["args"])))
        for sign, m in some:
            try: return self.called(cls, sign, m, v, deep)
            except Unknown: pass
        if works is not None:
            for below in self.i.subs.get(cls, []):
                try: return self.maker(below, v, deep + 1)
                except Unknown: pass
        return new(cls)


class Wild(Values):
    """Values as programs have them and the first questions didn't: drawn at random, with the odd ones among them (nothing, nil, negative, huge, not a known case, texts with anything in them)"""
    TEXTS = ["", " ", "a", "42", "-3.5", "Ünïcødé ☃", "UPPER lower", "two\nlines", "a/b.c", "/private/tmp/lab-9", "com.example.App", "https://example.com/a?b=c", "x" * 300, "%@ 100%", "text 1"]
    WHOLE = [0, 1, 2, 5, 10, 12, 31, 64, 100, 127]
    BROKEN = [0, 0.25, 0.5, 1, 2.75, 10, 12, 100.125, 640]
    def __init__(self, interface, works, seed): super().__init__(interface, works); self.r = random.Random(seed)

    def value(self, t, name="", v=0, deep=0):
        r, i, x = self.r, self.i, self.r.random()
        c, v = i.code(t), r.randrange(2, 60)
        if c == "@" and x < 0.1: return None
        if c == "B": return x < 0.5
        if m := re.match(r"enum (\w+)$", i.real(t)):
            some = [int(y[1]) for y in (i.enums.get(m[1]) or {"has": []})["has"] if y[2] != ""] or [0, 1]
            return r.choice(some) if x > 0.05 else max(some) + 77
        if len(c) == 1 and c in "cCsSiIqQ": return r.choice(self.WHOLE + ([-1, -8] if c in "csiq" else []) + ([1000, 65536] if c in "iIqQ" else []))
        if c in ("d", "f"): return r.choice(self.BROKEN + ([-1, -12.5] if x < 0.2 else []))
        got = super().value(t, name, v, deep)
        if c.startswith("{") and all(isinstance(y, (int, float)) for y in got) and "flags" not in self.fields(i.real(t)): return [r.choice(self.BROKEN) for _ in got]
        if isinstance(got, str) and got.startswith("text ") and x < 0.6: return r.choice(self.TEXTS)
        if isinstance(got, list) and c == "@" and x < 0.5: return got[:0] if x < 0.2 else got[:1]
        return got
