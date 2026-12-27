#!/usr/bin/env python3
"""survey_open.py GEN > survey.tsv: the list that generate.py needs (classes and methods with their types), without a Mac and without Apple's headers: from GEN, a checkout of
github.com/madsmtm/objc2-generated (MIT, Apache 2.0 or Zlib; ../shape/get.sh fetches it), a translation of the public SDK by machine. Nothing of it is kept in our repository.

With the same list the calls have the same numbers as those that genuine macOS was asked (macos/*.tsv.xz); check.py says whether they do. Only the lines that generate.py reads: C and M."""
import re, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "shape"))
from facts import Facts

C = {"bool": "_Bool", "Bool": "_Bool", "Boolean": "unsigned char", "c_char": "char", "c_schar": "signed char", "c_uchar": "unsigned char", "i8": "signed char", "u8": "unsigned char", "c_short": "short", "i16": "short",
     "c_ushort": "unsigned short", "u16": "unsigned short", "unichar": "unsigned short", "c_int": "int", "i32": "int", "OSStatus": "int", "c_uint": "unsigned int", "u32": "unsigned int", "FourCharCode": "unsigned int", "OSType": "unsigned int", "ResType": "unsigned int", "UTF32Char": "unsigned int", "UTF16Char": "unsigned short", "pid_t": "int", "GLint": "int", "GLsizei": "int", "GLenum": "unsigned int", "GLbitfield": "unsigned int", "OSErr": "short", "mach_port_t": "unsigned int", "CStr": "const char",
     "NSRectEdge": "enum NSRectEdge", "CGRectEdge": "enum CGRectEdge", "NSComparisonResult": "enum NSComparisonResult", "NSCursorFrameResizePosition": "enum NSCursorFrameResizePosition", "gid_t": "unsigned int", "uid_t": "unsigned int",
     "c_long": "long", "isize": "long", "NSInteger": "long", "c_ulong": "unsigned long", "usize": "unsigned long", "NSUInteger": "unsigned long", "c_longlong": "long long", "i64": "long long", "c_ulonglong": "unsigned long long",
     "u64": "unsigned long long", "c_float": "float", "f32": "float", "c_double": "double", "f64": "double", "CGFloat": "double", "()": "void", "c_void": "void", "Sel": "SEL", "AnyClass": "Class", "AnyObject": "id", "Self": "id",
     "NSRange": "struct _NSRange", "NSPoint": "struct CGPoint", "NSSize": "struct CGSize", "NSRect": "struct CGRect"}
# What the C library's headers say about NSObject; that list starts at the frameworks.
NSOBJECT = """- copy id|- mutableCopy id|- forwardingTargetForSelector: id,SEL|- allowsWeakReference _Bool|- retainWeakReference _Bool|+ isSubclassOfClass: _Bool,Class|+ instancesRespondToSelector: _Bool,SEL|+ resolveClassMethod: _Bool,SEL
+ resolveInstanceMethod: _Bool,SEL|+ hash unsigned long|+ superclass Class|+ class Class|+ description NSString *|+ debugDescription NSString *""".replace("\n", "|").split("|")

# Methods with any number of arguments, as Apple's reference has them; Rust can't say them, so that list leaves them out. So it does with some whose types belong to other libraries.
VARIADIC = """NSArray + arrayWithObjects: id,id|NSSet + setWithObjects: id,id|NSOrderedSet + orderedSetWithObjects: id,id|NSDictionary + dictionaryWithObjectsAndKeys: id,id|NSString + stringWithFormat: id,NSString *
NSString + localizedStringWithFormat: id,NSString *|NSString + stringWithValidatedFormat:validFormatSpecifiers:error: id,NSString *,NSString *,NSError **|NSString + localizedStringWithValidatedFormat:validFormatSpecifiers:error: id,NSString *,NSString *,NSError **
NSString - stringByAppendingFormat: NSString *,NSString *|NSMutableString - appendFormat: void,NSString *|NSException + raise:format: void,NSString *,NSString *|NSExpression + expressionWithFormat: NSExpression *,NSString *
NSPredicate + predicateWithFormat: NSPredicate *,NSString *|NSAssertionHandler - handleFailureInMethod:object:file:lineNumber:description: void,SEL,id,NSString *,long,NSString *
NSAssertionHandler - handleFailureInFunction:file:lineNumber:description: void,NSString *,NSString *,long,NSString *|NSOperationQueue - underlyingQueue id|NSURLCredential - identity struct __SecIdentity *|NSURLProtectionSpace - serverTrust struct __SecTrust *|NSCoder - encodeValuesOfObjCTypes: void,const char *|NSCoder - decodeValuesOfObjCTypes: void,const char *
NSDocument - setDisplayName: void,NSString *|NSView - releaseGState void|NSWindow - canBeVisibleOnAllSpaces _Bool|NSWindow - setCanBeVisibleOnAllSpaces: void,_Bool|NSWorkspaceOpenConfiguration - architecture int
NSWorkspaceOpenConfiguration - setArchitecture: void,int|NSTextView - quickLookPreviewableItemsInRanges: NSArray *,NSArray *|NSGraphicsContext - CIContext CIContext *|NSImageView - removeAllSymbolEffects void""".replace("\n", "|").split("|")

APPKIT = {"NSDocument", "NSView", "NSWindow", "NSWorkspaceOpenConfiguration", "NSTextView", "NSGraphicsContext", "NSImageView"}
NOT = {"NSNibConnector", "NSNibControlConnector", "NSNibOutletConnector"}  # have headers of their own that AppKit.h doesn't include


class Spelled(Facts):
    enums, again, generic = set(), {}, set()

    def names(self, text):
        super().names(text)
        self.generic |= set(re.findall(r"[<,]\s*(\w+): (?:\?Sized \+ )?Message\b", text))
        self.enums |= {m[1] for m in re.finditer(r"^pub struct (\w+)\(pub (?!.*(?:str|String)).*?\);", text, re.M)}

    def kind(self, t, deep=0):
        t = t.strip().removeprefix("crate::")
        if deep > 12 or not t: return "?"
        if m := re.fullmatch(r"Option<(.*)>", t, re.S): return self.kind(m[1], deep + 1)
        if "Block<" in t: return "void (^)(void)"
        if t.startswith(("unsafe extern", "extern")): return "void (*)(void)"
        if t.startswith("["): return "? *"
        if m := re.fullmatch(r"(?:Retained|Allocated|CFRetained|DispatchRetained)<(.*)>", t, re.S): return self.kind("&" + m[1], deep + 1)
        if m := re.fullmatch(r"(&(?:'\w+ )?(?:mut )?|\*mut |\*const |NonNull<)(.*)", t, re.S):
            inside = m[2][:-1] if m[1] == "NonNull<" else m[2]
            to = self.kind(inside, deep + 1)
            if self.thing(inside): return to if to in ("id", "Class") else to + " *"
            return ("const " if "const" in m[1] and not to.startswith("const ") else "") + to + ("*" if to.endswith("*") else " *")
        name = t.split("<")[0].split("::")[-1]
        if name in C: return C[name]
        if name == "CGPath": return "const struct CGPath"
        if name in self.enums: return "enum " + name
        if name in self.alias: return self.kind(self.alias[name], deep + 1)
        if name in ("ProtocolObject", "Object") or name in self.generic: return "id"
        if name in self.classes: return self.classes[name][0]
        if name in self.structs: return "struct " + name
        return "struct " + name

    def read(self, text, framework):
        text = text.replace("NonNull<c_char>", "*const c_char").replace("NonNull<unichar>", "*const unichar").replace("NonNull<CGGlyph>", "*const CGGlyph")  # where a buffer is filled this is wrong, but then a number follows that says how much, and
        text = re.sub(r"(method\((?:get|showPacked)\w+:.*?;)", lambda m: m[1].replace("*const ", "*mut "), text, flags=re.S)  # all of these but one are called get...
        super().read(text, framework)
        for owner, body in re.findall(r"^impl(?:<[^{}\n]*?>)? (\w+)(?:<[^{}\n]*?>)? \{(.*?)\n\}", text, re.S | re.M):
            for name, setter in re.findall(r"#\[again\((\w+)\)\](?:\s*#\[(?:[^\[\]]|\[[^\]]*\])*\])*?\s*#\[unsafe\(method\((\w+:)\)\)\]", body): self.again[owner, setter] = name

    def thing(self, t, deep=0):
        """Is it an object, or a class, so that a reference to it is one star or none?"""
        t = t.strip().removeprefix("crate::")
        name = t.split("<")[0].split("::")[-1]
        if name in ("AnyObject", "AnyClass", "Self", "ProtocolObject", "Object") or name in self.generic or name in self.classes: return not t.startswith(("&", "*", "Option", "NonNull"))
        return name in self.alias and name not in self.enums and deep < 9 and self.thing(self.alias[name], deep + 1)


def main():
    gen, f = Path(sys.argv[1]), Spelled()
    texts = []
    for part in sorted(p.name for p in gen.iterdir() if p.is_dir() and p.name[0] != "." and p.name not in ("UIKit", "WatchKit", "TVUIKit", "ClockKit")):
        for p in sorted((gen / part).rglob("*.rs")):
            text = p.read_text()
            # what a class has from the one above it is repeated there for Rust's sake
            # a property that the class above has for reading only, and that is declared again: there only the setter is said to be new
            text = re.sub(r"/// Setter for \[`(\w+)`\]", r"#[again(\1)]\n///", text)
            text = re.sub(r"^\s*/// Methods declared on superclass.*?\n\}\n", "\n", text, flags=re.S | re.M)
            texts.append((part, re.sub(r"^\s*///[^\n]*\n", "", text, flags=re.M)))
    for part, text in texts: f.names(text)
    for part, text in texts:
        if part in ("Foundation", "AppKit", "QuartzCore", "UniformTypeIdentifiers"): f.read(text, part)
    out = ["C\tSystem\tNSObject\t\t;"] + [f"M\tSystem\tNSObject\t{x[0]}\t{x.split(' ', 2)[1]}\t{x.split(' ', 2)[2]}\t;" for x in NSOBJECT]
    for x in VARIADIC:
        name, sign, selector, types = x.split(" ", 3)
        out.append(f"M\t{'AppKit' if name in APPKIT else 'Foundation'}\t{name}\t{sign}\t{selector}\t{types}\t;")
    where = {}
    for part, text in texts:
        for m in re.finditer(r"extern_class!\((.*?)\n\);", text, re.S):
            if name := re.search(r"pub struct (\w+)", m[1]): where[name[1]] = part
    for name, (real, above) in f.classes.items():
        out.append(f"C\t{where.get(name, '?')}\t{real}\t{f.classes.get(above[0], [above[0]])[0] if above else ''}\t;")
    for (owner, sign, selector), (back, kinds, part, protocol, optional) in f.methods.items():
        name = f.categories.get(owner) or owner
        if (owner, selector) in f.again and (owner, sign, f.again[owner, selector]) not in f.methods and not protocol:
            out.append(f"M\t{part}\t{f.classes.get(name, [name])[0]}\t{sign}\t{f.again[owner, selector]}\t{kinds[0]}\t;")
        if name in NOT or protocol or name in f.protocols and name not in f.classes and name != "NSObject": continue
        if kinds and kinds[-1] == "ptr": kinds = kinds[:-1] + ["NSError **"]
        out.append(f"M\t{part}\t{f.classes.get(name, [name])[0]}\t{sign}\t{selector}\t{','.join([back] + kinds)}\t;")
    print("\n".join(dict.fromkeys(out)))


if __name__ == "__main__":
    main()
