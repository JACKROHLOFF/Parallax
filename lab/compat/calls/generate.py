"""generate.py SURVEY GROUP FOLDER: programs that call every public method of a group of frameworks with edge values.

SURVEY is the list that survey.py makes of the public headers (of macOS's SDK, on the Mac itself; it isn't kept in the repository).
FOLDER gets GROUP.m, the program (runtime.m with the values of pools.py), and GROUP.cases, one call per line. The same survey gives the same
cases in the same order. `generate.py --program GROUP CASE-LINE` prints a small program for one case, to look at and to keep."""
import hashlib, itertools, json, random, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pools import APPKIT_HELPERS, ARGUMENTS, HELPERS, RECEIVERS

GROUPS = {"foundation": ["Foundation", "System"], "appkit": ["AppKit", "QuartzCore", "UniformTypeIdentifiers"]}
# Calls that end the program, wait, change the computer, reach the network or belong to memory management.
NO_CALL = re.compile(r"""^(retain|release|autorelease|dealloc|finalize|zone|allocWithZone:|alloc|new|copyWithZone:|mutableCopyWithZone:|class|superclass|self|load|initialize|hash|isProxy|poseAsClass:|debugDescription
|run|run.*|.*[mM]odal.*|terminate.*|exit|abort.*|sleep.*|wait.*|lock.*|unlock.*|tryLock|.*Wait.*|broadcast|signal|_.*|stop:?|detach.*|launch.*|interrupt|suspend|resume|main|start.*|restart.*|cancel.*
|remove(Item|File).*|trashItem.*|move(Item|Path).*|recycle.*|replaceItem.*|open(File|URL|Panel|Document|Untitled|Application|TempFile).*|performDrag.*|drag(Image|File|PromisedFiles).*|beginDrag.*|beginSheet.*|begin.*Sheet.*|print:?|print.*|runPage.*
|hideOtherApplications.*|hide.*|unhide.*|activate.*|orderFront.*|makeKey.*|order.*|toggleFullScreen.*|enterFullScreen.*|zoom:|miniaturize.*|performMiniaturize.*|performZoom.*|performClose.*|close|deminiaturize.*|showHelp.*|presentError.*
|nextEvent.*|trackMouse.*|track.*|mouse(Down|Dragged).*|.*[Cc]onnection.*|sendSynchronous.*|dataWithContentsOfURL.*|.*[Ww]ithContentsOfURL.*|initWithContentsOf.*|.*ofURL.*|writeTo.*|.*toURL.*|.*toFile.*|create(Directory|File|SymbolicLink).*|copy(Item|Path).*|link(Item|Path).*
|performSelector.*|methodForSelector.*|instanceMethodFor.*|forwardInvocation.*|doesNotRecognize.*|methodSignatureForSelector.*|encodeWithCoder.*|initWithCoder.*|(encode|decode).*|observeValue.*|exec.*|setenv.*|.*[pP]rocessIdentifier.*|processInfo|globallyUniqueString|hostName
|beep|speak.*|play.*|record.*|requestAuthorization.*|requestUserAttention.*|registerFor.*|setActivationPolicy.*|setDefaultTimeZone:|resetSystemTimeZone|unmount.*|mount.*|synchronizeFile|fileHandle.*|URLForUbiquity.*|setUbiquitous.*|evictUbiquitous.*|startDownloading.*
|enableUserInteraction.*|setPresentationOptions.*|setProcessName.*|beginActivity.*|disableSuddenTermination|enableSuddenTermination|disableAutomaticTermination:|enableAutomaticTermination:|date|now|systemUptime|timeIntervalSinceNow|.*[tT]emporary.*|UUID|homeDirectory.*|.*username.*|userName|fullUserName
|physicalMemory|.*[Pp]rocessorCount|environment|arguments|activeProcessorCount|thermalState|operatingSystemVersion.*|pasteboardWithUniqueName|releaseGlobally|declareTypes.*|threadPriority|setThreadPriority:|callStack.*|numberOfThreads)$""".replace("\n", ""))
NO_CLASS = re.compile(r"^(NSThread|NSRunLoop|NSTask|NSConnection|NSPort.*|NSMachPort|NSSocketPort|NSMessagePort|NSLock|NSConditionLock|NSRecursiveLock|NSCondition|NSDistributedLock|NSDistributedNotificationCenter|NSHost|NSStream|NSInputStream|NSOutputStream|NSNetService.*|NSURLSession.*|NSURLConnection|NSURLDownload|NSProxy|NSDistantObject.*|NSAutoreleasePool|NSGarbageCollector|NSInvocation|NSMethodSignature|NSXPC.*|NSUserScriptTask|NSUserAppleScriptTask|NSUserAutomatorTask|NSUserUnixTask|NSSpeech.*|NSPrint.*|NSPageLayout|NSPDFPanel|NSOpenPanel|NSSavePanel|NSAlert|NSAppleScript|NSFileCoordinator|NSFileHandle|NSPipe|NSSharing.*|NSCoder|NSArchiver|NSUnarchiver|NSKeyed.*|NSPortCoder|NSScreen|NSStatusBar|NSHelpManager|NSSound|NSMovie.*|NSCollectionViewDiffable.*|NSDocumentController|NSWorkspace|NSUserNotification.*|NSClassDescription|NSMetadata.*|NSUbiquitous.*|NSBackgroundActivity.*|NSOpenGL.*|CAMetal.*|CAOpenGL.*|CARenderer|NSURLProtocol|NSURLCredentialStorage|NSHTTPCookieStorage|NSURLCache|NSObject|NSTextInputContext|NSBundleResourceRequest|NSPersistentDocument|NSInputServer|NSInputManager|NSDragging.*|NSFilePromise.*|NSSpellChecker|NSRulerView|NSTouchBar.*)$")
SKIP_GETTERS = re.compile(r"^(observationInfo|scriptingProperties|representedObject|.*Undo.*|undoManager|windowNumber|.*[iI]dentifier|contentView|superview|window|layer|cell|documentView|.*[dD]escription.*|delegate|dataSource|target|toolTip|gState|graphicsContext|deviceDescription|userActivity|touchBar|print.*|bitmapData|image|menu|.*Menu|accessibility.*|exposedBindings|enclosing.*|next.*|previous.*|currentEditor|inputContext|init|copy|mutableCopy|description|new|self|classFor.*|attributeKeys|to(One|Many).*|className|.*[rR]epresentation|.*Layer|visible.*|.*Responder|timeZone|calendar|locale|occlusionState|screen|deepestScreen)$")
SIMPLE = re.compile(r"^(_Bool|signed char|char|unsigned char|short|unsigned short|int|unsigned int|long|unsigned long|long long|unsigned long long|float|double|enum \w+|struct (_NSRange|CGPoint|CGSize|CGRect|NSEdgeInsets|CGAffineTransform)|NSString \*|NSColor \*|NSFont \*|NSNumber \*)$")


def plain(t):
    """A parameter's type as the pools name it."""
    t = t.strip()
    while re.search(r"<[^<>]*>", t):
        t = re.sub(r"<[^<>]*>", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    if "(^" in t or "(*" in t: return "a block"
    t = {"SEL *": "SEL", "Class": "Class", "instancetype": "id", "struct objc_selector *": "SEL"}.get(t, t)
    return "enum" if re.fullmatch(r"enum \w+", t) else t  # a pointer to an enum is a place for an answer, not a value


def split(types):
    out, deep, word = [], 0, ""
    for c in types:
        deep += (c in "<([{") - (c in ">)]}")
        if c == "," and not deep:
            out.append(word); word = ""
        else:
            word += c
    return out + [word]


def form(kind):
    if kind in ("double", "float"): return "d"
    if kind.startswith("struct ") and not kind.endswith("*"): return "s"
    if kind == "NSError **": return "e"
    if kind in ("SEL",): return "S"
    if kind.endswith("*") and kind.startswith(("struct ", "const ")): return "p"
    if kind == "Class" or kind == "id" or kind.endswith("*"): return "o"
    return "i"


FIELDS = {"d": "d", "i": "i", "o": "o", "e": "p", "S": "s", "p": "p"}
STRUCTS = {"struct _NSRange": "range", "struct CGPoint": "point", "struct CGSize": "size", "struct CGRect": "rect", "struct CGAffineTransform": "affine", "struct CATransform3D": "transform", "struct NSEdgeInsets": "insets"}
APPKIT_ONLY = re.compile(r"NSColor|NSFont|NSImage|NSView|NSCell|NSTextFieldCell|NSWindow|NSScreen|NSMenu|NSBezier|NSParagraph|NSLayout|NSTextC|CALayer|CAAnim|CABasic|CAMedia|CATransform|CGColor|CGPath|styled\(|picture\(|shape\(|NSEvent|NSEdge|curve\(|menu\(|window\(|layer\(|constraint\(|transform\(|bitmap\(|NSTextTab|CGAffine|NSUnderline|NSApp\b")


class Table:
    def __init__(self, survey, group):
        rows = [l.rstrip("\n").split("\t") for l in open(survey, encoding="utf-8")]
        self.group, self.frameworks = group, GROUPS[group]
        self.parent = {r[2]: r[3] for r in rows if r[0] == "C" and r[3]}
        self.classes = {r[2] for r in rows if r[0] == "C" and r[1] in self.frameworks}
        self.all_classes = {r[2] for r in rows if r[0] == "C" and r[1] in {"Foundation", "System", "AppKit", "QuartzCore", "UniformTypeIdentifiers", "CoreData", "CoreImage"}}
        self.methods = {}
        for r in rows:
            if r[0] == "M" and r[1] in self.frameworks and r[2] in self.classes:
                self.methods[r[2], r[3], r[4]] = split(r[5])
        self.kinds = [k for k in ARGUMENTS if group != "foundation" or not APPKIT_ONLY.search(k + " " + " ".join(ARGUMENTS[k][:1]))]  # the same places on both sides

    def values(self, kind):
        return [v for v in ARGUMENTS[kind] if self.group != "foundation" or not APPKIT_ONLY.search(v)]

    def receivers(self, name):
        some = [v for v in RECEIVERS.get(name, []) if self.group != "foundation" or not APPKIT_ONLY.search(v)]
        if some: return some
        chain = [name]
        while chain[-1] in self.parent: chain.append(self.parent[chain[-1]])
        if "NSView" in chain: return [f"[[[CLASS_({name}) alloc] initWithFrame:NSMakeRect(10, 20, 200, 100)] autorelease]"]
        if "NSImageCell" == name: return ["[[[NSImageCell alloc] initImageCell:nil] autorelease]"]
        if "NSCell" in chain: return [f'[[[CLASS_({name}) alloc] initTextCell:@"cell"] autorelease]']
        return [f"[[[NSClassFromString(@\"{name}\") alloc] init] autorelease]"]

    def cases(self):
        n = 0
        for (name, sign, selector), types in sorted(self.methods.items()):
            if NO_CLASS.match(name) or NO_CALL.match(selector): continue
            if sign == "-" and selector.startswith("init"): continue  # an object is made once; its init methods are the receivers' business
            kinds = [plain(t) for t in types[1:]]
            usable = [k if k in self.kinds else (k if False else None) for k in kinds]
            if None in usable: continue
            rng = random.Random(hashlib.sha256(f"{name}{sign}{selector}".encode()).digest())
            receivers = range(len(self.receivers(name))) if sign == "-" else [0]
            room = [list(range(len(self.values(k)))) for k in kinds]
            every = 1
            for r in room: every *= len(r)
            wanted = {"foundation": 6, "appkit": 4}[self.group] + 2 * max(0, len(kinds) - 1)
            for which in receivers:
                if not kinds: picks = [()]
                elif every <= wanted: picks = list(itertools.product(*room))
                else:
                    picks = []
                    # each value of each parameter once, then chance
                    for i in range(wanted):
                        p = tuple(r[(i + 7 * j * i) % len(r)] if i < len(r) else rng.choice(r) for j, r in enumerate(room))
                        if p not in picks: picks.append(p)
                for p in picks:
                    yield n, name, sign, selector, which, [f"{self.kinds.index(k)}:{v}" for k, v in zip(kinds, p)]
                    n += 1

    def getters(self):
        for (name, sign, selector), types in sorted(self.methods.items()):
            if sign == "-" and len(types) == 1 and SIMPLE.match(plain(types[0]) if not types[0].startswith("enum") else types[0]) and not NO_CALL.match(selector) and not SKIP_GETTERS.match(selector) and not NO_CLASS.match(name):
                yield name, selector

    def headers(self):
        extra = "" if self.group == "foundation" else "#define LAB_APPKIT 1\n#import <AppKit/AppKit.h>\n#import <QuartzCore/QuartzCore.h>\n#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>\n"
        return "#import <Foundation/Foundation.h>\n#import <objc/runtime.h>\n#include <ctype.h>\n#include <math.h>\n#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n#include <time.h>\n#include <unistd.h>\n#include <pthread.h>\n#include <mach/mach.h>\n#define CLASS_(name) ((Class)objc_getClass(#name))  // a class that isn't there is a finding, not a program that can't be built\n" + extra

    def helpers(self):
        return HELPERS + ("" if self.group == "foundation" else APPKIT_HELPERS)

    def program(self):
        used = sorted({n for n, _, _ in self.methods if not NO_CLASS.match(n)})
        out = [self.headers(), "// Made by generate.py from pools.py and runtime.m; not to be changed by hand.\n", self.helpers()]
        out.append("static const char *PUBLIC_[] = {" + ", ".join(f'"{c}"' for c in sorted(self.all_classes)) + ", NULL};\n")
        out.append("static const struct { const char *class, *name; } GETTERS_[] = {\n" + "".join(f'  {{"{a}", "{b}"}},\n' for a, b in self.getters()) + "  {NULL, NULL}};\n")
        out.append("static id RECEIVER_(const char *c, int i) {\n")
        for c in used:
            out.append(f'  if (!strcmp(c, "{c}")) switch (i) {{ ' + " ".join(f"case {i}: return {r};" for i, r in enumerate(self.receivers(c))) + " }\n")
        out.append("  return nil;\n}\n")
        runtime = (Path(__file__).resolve().parent / "runtime.m").read_text()
        union, rest = runtime.split("static void put(", 1)
        out.append(union)
        out.append("static int VALUE_(int kind, int i, Value *v) {\n  switch (kind) {\n")
        for n, kind in enumerate(self.kinds):
            f = form(kind); field = STRUCTS[kind] if f == "s" else FIELDS[f]
            body = " ".join(f"case {i}: v->{field} = {'NULL' if f == 'e' else ('(id)' if f == 'o' else '') + v}; break;" for i, v in enumerate(self.values(kind)))
            out.append(f"    case {n}: switch (i) {{ {body} }} return '{f}';  // {kind}\n")
        out.append("  }\n  return 0;\n}\n")
        out.append("static void put(" + rest)
        return "".join(out)

    def small(self, line):
        """One case as a program of its own, with the values written out."""
        _, name, sign, selector, which, *args = line.rstrip("\n").split("\t")
        receiver = self.receivers(name)[int(which)] if sign == "-" else name
        values = []
        for a in args:
            kind, i = map(int, a.split(":")); v = self.values(self.kinds[kind])[i]
            values.append("&error" if v == "ERROR" else v)
        words = selector.split(":")
        call = selector if not values else " ".join(f"{w}:{v}" for w, v in zip(words, values))
        what = receiver if sign == "-" else f"(id)[{name} class]"
        returned = plain(self.methods[name, sign, selector][0])
        call = f"[receiver {call}]" if sign == "-" else f"[{name} {call}]"
        kind = form(returned) if returned != "void" else ""
        shown = {"d": 'printf("%.17g\\n", (double)CALL);', "i": 'printf("%lld\\n", (long long)CALL);', "o": 'NSLog(@"%@", CALL);', "": "CALL;"}.get(kind, "CALL;")
        return "".join([self.headers(), self.helpers(), f"// {sign}[{name} {selector}], from the compatibility lab's generated calls\nint main(void) {{\n  @autoreleasepool {{\n",
                        "    NSError *error = nil; (void)error;\n", f"    id receiver = {what}; (void)receiver;\n" if sign == "-" else "",
                        "    @try {\n      " + shown.replace("CALL", call) + '\n    } @catch (NSException *e) {\n      printf("raises %s\\n", [[e name] UTF8String]);\n    }\n  }\n  return 0;\n}\n'])


if __name__ == "__main__":
    if sys.argv[1] == "--program":
        _, _, survey, group, line = sys.argv
        print(Table(survey, group).small(line)); sys.exit()
    survey, group, folder = sys.argv[1:]
    table = Table(survey, group); folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{group}.m").write_text(table.program())
    count = 0
    with open(folder / f"{group}.cases", "w") as f:
        for n, name, sign, selector, which, args in table.cases():
            f.write("\t".join([str(n), name, sign, selector, str(which), *args]) + "\n"); count += 1
    tried = {(a, b, c) for _, a, b, c, _, _ in table.cases()}
    print(f"{group}: {count} calls of {len(tried)} methods in {len({t[0] for t in tried})} classes ({len(table.methods)} public methods)")
