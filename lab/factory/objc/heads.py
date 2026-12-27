"""heads.py FOLDER [FRAMEWORK...]: macOS's public Objective-C interface as data, one FOLDER/FRAMEWORK.json each: every class, protocol, category, enumeration, structure, type name, function and
variable with its types as written, the argument names, the properties' attributes and the macOS version that brought it. Only names and types, no text of a header and no comment.
Runs on genuine macOS with Xcode (python of LAB_MAC/truth/venv, which has clang's reader). The output is made from Apple's headers, so it stays out of the repository like survey.tsv.

  {"framework", "canon": {type as written: what it stands for}, "files": {header: [the headers it imports]}, "decls": [
     {"k": "class", "in": header, "n": name, "up", "of": [protocols], "params": [...], "when": "introduced;deprecated", "at": [attributes], "has": [
         {"k": "-" or "+", "n": selector, "t": result, "args": [[type, name]...], "opt": 1 if optional, "bad": 1 if a program must not call it, "at": [...], "when"},
         {"k": "p", "n": name, "t": type, "is": ["readonly", "copy", "class", "getter=isOn"...], ...}]},
     {"k": "category", "n": class, "cat": name, ...} {"k": "protocol", ...} {"k": "enum", "n", "t": underlying type, "has": [[name, value, when]...]} {"k": "typedef", "n", "t"}
     {"k": "struct", "n", "has": [[type, name]...]} {"k": "function", "n", "t": result, "args", "open": 1 if variadic} {"k": "var", "n", "t"}]}"""
import json, os, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent.parent.parent / "compat")]
import clang.cindex as ci
from survey import SDK, SYSTEM, spelled, tool, when
import ctypes

K, lib = ci.CursorKind, ci.conf.lib
for name, result, takes in (("clang_getCursorPrintingPolicy", ctypes.c_void_p, [ci.Cursor]), ("clang_getCursorPrettyPrinted", ci._CXString, [ci.Cursor, ctypes.c_void_p]),
                            ("clang_PrintingPolicy_dispose", None, [ctypes.c_void_p]), ("clang_Cursor_getObjCPropertyAttributes", ctypes.c_uint, [ci.Cursor, ctypes.c_uint]),
                            ("clang_Cursor_getObjCPropertyGetterName", ci._CXString, [ci.Cursor]), ("clang_Cursor_getObjCPropertySetterName", ci._CXString, [ci.Cursor]),
                            ("clang_Cursor_isObjCOptional", ctypes.c_uint, [ci.Cursor])):
    f = getattr(lib, name)
    f.restype, f.argtypes = result, takes
IS = {0x01: "readonly", 0x04: "assign", 0x08: "readwrite", 0x10: "retain", 0x20: "copy", 0x40: "nonatomic", 0x100: "atomic", 0x200: "weak", 0x400: "strong", 0x800: "unsafe_unretained", 0x1000: "class"}
# what a Swift program or a caller of the header can see; availability is kept in "when", visibility and the like say nothing about the interface
KEEP = re.compile(r"swift_\w+|ns_error_domain|flag_enum|enum_extensibility|objc_designated_initializer|objc_requires_super|ns_returns_\w+|cf_returns_\w+|ns_consumed|noescape|format|sentinel|objc_exception|noreturn|objc_subclassing_restricted")

INSIDE = """hid/IOHIDLib.h hid/IOHIDManager.h hid/IOHIDDevice.h hid/IOHIDUsageTables.h usb/IOUSBLib.h pwr_mgt/IOPMLib.h ps/IOPowerSources.h ps/IOPSKeys.h storage/IOMedia.h storage/IOBlockStorageDevice.h
network/IOEthernetInterface.h network/IONetworkInterface.h graphics/IOGraphicsLib.h serial/IOSerialKeys.h serial/ioss.h audio/IOAudioTypes.h i2c/IOI2CInterface.h""".split()


# API_AVAILABLE and the like: a type that a macro stands in front of is printed with the macro's name. A macro that says who owns the result stays out as well: nobody of ours reads it there
MACRO = re.compile(r"\b_{0,2}[A-Z][A-Z0-9]*_[A-Z0-9_]+(?:\([^()]*\))? (?=[A-Za-z_(])")


def text(x):
    x = x if isinstance(x, (str, bytes, type(None))) else lib.clang_getCString(x)
    x = getattr(x, "value", x)
    return x.decode() if isinstance(x, bytes) else str(x or "")


def attributes(cursor):
    policy = lib.clang_getCursorPrintingPolicy(cursor)
    said = text(lib.clang_getCursorPrettyPrinted(cursor, policy))
    lib.clang_PrintingPolicy_dispose(policy)
    if cursor.kind in (K.OBJC_INTERFACE_DECL, K.OBJC_PROTOCOL_DECL, K.OBJC_CATEGORY_DECL, K.ENUM_DECL, K.STRUCT_DECL):  # its own only, not those of what is inside
        head = re.split(r"\n@interface|\n@protocol|^@interface|^@protocol|\{", said, maxsplit=1)
        said = head[0] + (said[said.rfind("}"):] if cursor.kind in (K.ENUM_DECL, K.STRUCT_DECL) else "")
    out, at = [], 0
    while (at := said.find("__attribute__((", at)) >= 0:
        depth, end, quoted = 2, at + 15, False
        while end < len(said) and depth:
            c = said[end]
            if c == '"' and said[end - 1] != "\\": quoted = not quoted
            elif not quoted: depth += (c == "(") - (c == ")")
            end += 1
        one, at = said[at + 15:end - 2].strip(), end
        if KEEP.match(one) and one not in out: out.append(one)
    return out


class Reader:
    def __init__(self, framework):
        self.canon, self.framework = {}, framework

    def type(self, t):
        said = re.sub(r"\s+", " ", t.spelling).strip()
        if "(unnamed " in said or "(anonymous " in said: said = self.nameless(t, said)
        while (plain := MACRO.sub("", said)) != said: said = plain
        self.canon.setdefault(said, said if "{" in said else spelled(t))
        return said

    def nameless(self, t, said):
        """A structure or union without a name, written out where it is used: "union { int a; float b; }\""""
        d = t.get_declaration()
        while d.kind == K.NO_DECL_FOUND and t.kind in (ci.TypeKind.CONSTANTARRAY, ci.TypeKind.INCOMPLETEARRAY, ci.TypeKind.POINTER, ci.TypeKind.ELABORATED):
            t = t.element_type if t.kind in (ci.TypeKind.CONSTANTARRAY, ci.TypeKind.INCOMPLETEARRAY) else t.get_pointee() if t.kind == ci.TypeKind.POINTER else t.get_named_type()
            d = t.get_declaration()
        if d.kind == K.ENUM_DECL: return re.sub(r"(?:enum )?\((?:unnamed|anonymous) [^)]*\)", self.type(d.enum_type), said)
        if d.kind not in (K.STRUCT_DECL, K.UNION_DECL): return said
        inside = " ".join(f"{self.declared(f[0], f[1])}{f': {f[2]}' if len(f) > 2 else ''};" for f in self.fields(d))
        return re.sub(r"(?:struct |union )?(?:\w+::)*\((?:unnamed|anonymous) [^)]*\)", lambda m: f"{'struct' if d.kind == K.STRUCT_DECL else 'union'} {{ {inside} }}", said)

    def fields(self, d):
        """[[type, name, bits]...] of a structure or union, with those inside it that have no name"""
        return [[self.type(m.type), m.spelling if m.kind == K.FIELD_DECL else "", *([m.get_bitfield_width()] if m.is_bitfield() else [])] for m in d.get_children() if m.kind == K.FIELD_DECL or m.kind in (K.STRUCT_DECL, K.UNION_DECL) and m.is_anonymous_record_decl()]

    @staticmethod
    def declared(t, name):
        if not name: return t
        if m := re.match(r"(.*?)\s*((?:\[\d*\])+)$", t): return f"{m[1]} {name}{m[2]}"
        if m := re.match(r"(.*?\([\^*](?: ?_\w+)*)(\).*)$", t): return f"{m[1]}{name}{m[2]}"
        return f"{t}{'' if t.endswith('*') else ' '}{name}"

    def more(self, cursor, d, up=";"):
        at = attributes(cursor)
        if at: d["at"] = at
        w = when(cursor)
        if w is None: d["bad"] = 1
        elif w != ";": d["when"] = w
        return d

    def members(self, cursor):
        out, children = [], list(cursor.get_children())
        places = {m.location.offset for m in children if m.kind == K.OBJC_PROPERTY_DECL}  # the reader also lists a property's own methods, at the property's place
        for m in children:
            if m.kind != K.OBJC_PROPERTY_DECL and m.location.offset in places: continue
            if m.kind in (K.OBJC_INSTANCE_METHOD_DECL, K.OBJC_CLASS_METHOD_DECL):
                d = {"k": "-" if m.kind == K.OBJC_INSTANCE_METHOD_DECL else "+", "n": m.spelling, "t": self.type(m.result_type), "args": [[self.type(a.type), a.spelling] for a in m.get_arguments()]}
                if m.type.kind == ci.TypeKind.FUNCTIONPROTO and m.type.is_function_variadic(): d["open"] = 1
            elif m.kind == K.OBJC_PROPERTY_DECL:
                bits = lib.clang_Cursor_getObjCPropertyAttributes(m, 0)
                d = {"k": "p", "n": m.spelling, "t": self.type(m.type), "is": [v for k, v in IS.items() if bits & k]}
                getter, setter = text(lib.clang_Cursor_getObjCPropertyGetterName(m)), text(lib.clang_Cursor_getObjCPropertySetterName(m))
                if getter != m.spelling: d["is"].append("getter=" + getter)
                if not bits & 1 and setter != f"set{m.spelling[:1].upper()}{m.spelling[1:]}:": d["is"].append("setter=" + setter)
            else:
                continue
            if lib.clang_Cursor_isObjCOptional(m): d["opt"] = 1
            out.append(self.more(m, d))
        return out

    @staticmethod
    def param(x):
        said = re.sub(r" ?([<>]+) ?", r"\1", " ".join(t.spelling for t in x.get_tokens()))
        while said.count(">") > said.count("<"): said = said[:said.rindex(">")] + said[said.rindex(">") + 1:]  # ">>" is one word for the reader
        return said if re.search(rf"\b{x.spelling}\b", said) else f"{said} {x.spelling}".strip()

    def one(self, c):
        name = c.spelling
        if c.kind in (K.OBJC_INTERFACE_DECL, K.OBJC_CATEGORY_DECL, K.OBJC_PROTOCOL_DECL):
            children = list(c.get_children())
            d = {"k": {K.OBJC_INTERFACE_DECL: "class", K.OBJC_CATEGORY_DECL: "category", K.OBJC_PROTOCOL_DECL: "protocol"}[c.kind], "n": name}
            if c.kind == K.OBJC_CATEGORY_DECL: d.update(n=next((x.spelling for x in children if x.kind == K.OBJC_CLASS_REF), name), cat=name)
            if c.kind == K.OBJC_INTERFACE_DECL: d["up"] = next((x.spelling for x in children if x.kind == K.OBJC_SUPER_CLASS_REF), "")
            d["of"] = [x.spelling for x in children if x.kind == K.OBJC_PROTOCOL_REF]
            if params := [self.param(x) for x in children if x.kind == K.TEMPLATE_TYPE_PARAMETER]: d["params"] = params  # with what they have to be: "UnitType : __kindof NSUnit *"
            d["has"] = self.members(c)
        elif c.kind == K.ENUM_DECL:
            d = {"k": "enum", "n": "" if "(" in name else name, "t": self.type(c.enum_type), "has": []}
            for m in c.get_children():
                if m.kind == K.ENUM_CONSTANT_DECL: d["has"].append([m.spelling, str(m.enum_value), when(m) or "", *attributes(m)[:1]])
        elif c.kind == K.TYPEDEF_DECL:
            d = {"k": "typedef", "n": name, "t": self.type(c.underlying_typedef_type)}
        elif c.kind in (K.STRUCT_DECL, K.UNION_DECL):
            d = {"k": "struct" if c.kind == K.STRUCT_DECL else "union", "n": "" if "(" in name else name, "has": self.fields(c)}
            if not c.is_definition(): d["only"] = "name"
        elif c.kind == K.FUNCTION_DECL:
            d = {"k": "function", "n": name, "t": self.type(c.result_type), "args": [[self.type(a.type), a.spelling] for a in c.get_arguments()]}
            if c.type.kind == ci.TypeKind.FUNCTIONPROTO and c.type.is_function_variadic(): d["open"] = 1
            if c.is_definition(): d["inline"] = 1
        elif c.kind == K.VAR_DECL:
            d = {"k": "var", "n": name, "t": self.type(c.type)}
        else:
            return None
        return self.more(c, d)


def read(framework):
    system = framework == "System"
    if system: source, place = "".join(f"#include <{h}>\n" for h in SYSTEM if Path(SDK, "usr/include", h).exists()), "/usr/include/"
    else:
        folder, place = Path(SDK, "System/Library/Frameworks", f"{framework}.framework/Headers"), f"/System/Library/Frameworks/{framework}.framework/"
        if (folder / f"{framework}.h").exists(): heads = [f"{framework}.h"]
        elif framework in ("Kernel", "DriverKit") or not folder.exists(): return framework, None, None
        else: heads = [h.name for h in sorted(folder.glob("*.h"))] + (INSIDE if framework == "IOKit" else [])  # no header of its own name: all it has
        source = "#import <Foundation/Foundation.h>\n" + "".join(f"#import <{framework}/{h}>\n" for h in heads)
    unit = ci.Index.create().parse("heads.m", args=["-x", "objective-c", "--target=arm64-apple-macos27", "-isysroot", SDK, "-fblocks", "-resource-dir", tool("clang", "-print-resource-dir")], unsaved_files=[("heads.m", source)],
                                   options=ci.TranslationUnit.PARSE_SKIP_FUNCTION_BODIES | ci.TranslationUnit.PARSE_INCOMPLETE | ci.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD | 0x1000)  # 0x1000: with nullable and nonnull
    r, files, decls = Reader(framework), {}, []
    for c in unit.cursor.get_children():
        at = c.location.file.name if c.location.file else ""
        if place not in at: continue
        inner = re.findall(r"/(\w+)\.framework/(?:Versions/\w+/)?Headers/(.+)$", at)
        header = f"{inner[-1][0]}/{inner[-1][1]}" if inner else at.split("/usr/include/", 1)[1]
        files.setdefault(header, [])
        if c.kind == K.INCLUSION_DIRECTIVE:
            if c.spelling not in files[header]: files[header].append(c.spelling)
        elif c.kind not in (K.MACRO_DEFINITION, K.MACRO_INSTANTIATION) and (d := r.one(c)):
            decls.append({"k": d.pop("k"), "in": header, **d})
    errors = [d.spelling for d in unit.diagnostics if d.severity >= 3][:3]
    every = [] if system else sorted(f"{inner[-1]}/{p.relative_to(top)}" for top in {folder, *Path(SDK, "System/Library/Frameworks", f"{framework}.framework").glob("**/Headers")} for inner in [re.findall(r"/(\w+)\.framework/", str(top) + "/")] for p in top.rglob("*.h"))
    return framework, errors, {"framework": framework, "canon": r.canon, "files": files, "all": list(dict.fromkeys(every)), "decls": decls}  # all: also the headers that its main one doesn't speak of


if __name__ == "__main__":
    folder, *names = sys.argv[1:]
    Path(folder).mkdir(parents=True, exist_ok=True)
    names = names or ["System", *sorted(p.name[:-10] for p in Path(SDK, "System/Library/Frameworks").glob("*.framework"))]
    total = 0
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        for framework, errors, got in pool.map(read, names):
            if got is None: continue
            total += len(got["decls"])
            Path(folder, framework + ".json").write_text(json.dumps(got, separators=(",", ":")))
            if errors: print(framework, errors, flush=True)
    print(total, "declarations")
