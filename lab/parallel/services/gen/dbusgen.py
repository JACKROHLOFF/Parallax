#!/usr/bin/env python3
"""dbusgen.py XML... -o FOLDER: D-Bus interface descriptions become typed C over svc_bus.h, one .h and .c per file.

A description is the ordinary introspection XML that every service prints (busctl introspect --xml-interface, gdbus introspect --xml),
cut down to what is used. Per interface the root or the interface carries annotations:
    org.darlinghq.Prefix   what the C names begin with: svc_PREFIX_...
    org.darlinghq.Bus      session or system
    org.darlinghq.Service  the well-known name
    org.darlinghq.Path     the object, if there is only one; otherwise every call takes a path
What comes out, for a method Scan(in a{sv} options, out u count) with prefix wifi:
    int svc_wifi_scan(const char* path, struct svc_value* options, uint32_t* count, int timeout_ms, struct svc_fault* fault);
for the properties: struct svc_wifi_props, svc_wifi_get_props (one GetAll), svc_wifi_free_props, svc_wifi_set_NAME for the writable ones, and
svc_wifi_on_props, which hands on PropertiesChanged; for a signal StateChanged(u new): svc_wifi_on_state_changed(path, handler, context).
Types: numbers and booleans as in stdint.h; s o g as const char* going in and char* (free it) coming out; as ao as strings and a count; ay as bytes and
a length; everything else as struct svc_value*, consumed going in and to be freed coming out.

    dbusgen.py --check XML...   only reads them, and says what a file would give (for tests)"""
import argparse, re, sys
import xml.etree.ElementTree as ET
from pathlib import Path

NUMBERS = {"y": ("uint8_t", "svc_num"), "b": ("int", "svc_num"), "n": ("int16_t", "svc_num"), "q": ("uint16_t", "svc_num"), "i": ("int32_t", "svc_num"), "u": ("uint32_t", "svc_num"),
           "x": ("int64_t", "svc_num"), "t": ("uint64_t", "svc_num"), "d": ("double", "svc_real"), "h": ("int", "svc_num")}
TEXTS = "sog"
KEYWORDS = set("auto break case char const continue default do double else enum extern float for goto if int long register return short signed sizeof static struct switch typedef union unsigned void volatile while".split())


def snake(name):
    name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", name).replace("-", "_").lower()
    return name + "_" if name in KEYWORDS else name


def single(sig):
    """Whether sig is exactly one complete type"""
    def one(i):
        c = sig[i]
        if c == "a": return one(i + 1)
        if c in "({":
            i += 1
            while sig[i] not in ")}": i = one(i)
        elif c not in "ybnqiuxtdhsogv": raise ValueError
        return i + 1
    try: return one(0) == len(sig)
    except (IndexError, ValueError): return False


def notes(element): return {a.get("name"): a.get("value") for a in element.findall("annotation")}


class Interface:
    def __init__(self, element, outer, file):
        a = {**outer, **notes(element)}
        self.name = element.get("name")
        try: self.prefix, self.bus, self.service = "svc_" + a["org.darlinghq.Prefix"], a["org.darlinghq.Bus"], a["org.darlinghq.Service"]
        except KeyError as missing: raise SystemExit(f"{file}: {self.name} has no annotation {missing}")
        if self.bus not in ("session", "system"): raise SystemExit(f"{file}: {self.name}: the bus is session or system")
        self.path = a.get("org.darlinghq.Path")
        self.methods = [(m.get("name"), *([(x.get("name") or f"arg{i}", x.get("type")) for i, x in enumerate(m.findall("arg")) if x.get("direction", "in") == way] for way in ("in", "out"))) for m in element.findall("method")]
        self.signals = [(s.get("name"), [(x.get("name") or f"arg{i}", x.get("type")) for i, x in enumerate(s.findall("arg"))]) for s in element.findall("signal")]
        self.properties = [(p.get("name"), p.get("type"), "write" in p.get("access", "read"), "read" in p.get("access", "read")) for p in element.findall("property")]
        for what, sig in [(f"{m}.{n}", t) for m, i, o in self.methods for n, t in i + o] + [(f"{s}.{n}", t) for s, x in self.signals for n, t in x] + [(p, t) for p, t, *_ in self.properties]:
            if not single(sig): raise SystemExit(f"{file}: {self.name}.{what}: '{sig}' is not one complete type")

    @property
    def kind(self): return f"SVC_{self.bus.upper()}_BUS"
    def object(self): return ([], f'"{self.path}"') if self.path else (["const char* path"], "path")


def goes_in(name, sig):
    """(parameters, the value that is made of them, what frees it if the call never happens)"""
    n = snake(name)
    if sig in NUMBERS: return [f"{NUMBERS[sig][0]} {n}"], (f"svc_double({n})" if sig == "d" else f"svc_int('{sig}', (int64_t) {n})")
    if sig in TEXTS: return [f"const char* {n}"], f"svc_text('{sig}', {n} != NULL ? {n} : \"{'/' if sig == 'o' else ''}\")"
    if sig in ("as", "ao"): return [f"const char* const* {n}", f"int {n}_count"], f"svc_strings('{sig[1]}', {n}, {n}_count)"
    if sig == "ay": return [f"const void* {n}", f"int {n}_length"], f"svc_bytes({n}, {n}_length)"
    default = f'svc_array("{sig[1:]}")' if sig[0] == "a" else "NULL"
    return [f"struct svc_value* {n}"], f"{n} != NULL ? {n} : {default}"


def fields(name, sig):
    n = snake(name)
    if sig in NUMBERS: return [(NUMBERS[sig][0], n)]
    if sig in TEXTS: return [("char*", n)]
    if sig in ("as", "ao"): return [("char**", n), ("int", f"{n}_count")]
    if sig == "ay": return [("uint8_t*", n), ("int", f"{n}_length")]
    return [("const struct svc_value*", n)]


def handed(name, sig, source):
    """what a handler of a signal gets: nothing that it has to free"""
    if sig in NUMBERS: return f"{NUMBERS[sig][0]} {snake(name)}", f"({NUMBERS[sig][0]}) {NUMBERS[sig][1]}({source})"
    if sig in TEXTS: return f"const char* {snake(name)}", f"svc_str({source})"
    return f"const struct svc_value* {snake(name)}", f"svc_plain({source})"


def comes_out(name, sig, source, to=""):
    """lines that put the value into to + name"""
    n = to + snake(name)
    if sig in NUMBERS: return [f"{n} = ({NUMBERS[sig][0]}) {NUMBERS[sig][1]}({source});"]
    if sig in TEXTS: return [f"{n} = strdup(svc_str({source}));"]
    if sig in ("as", "ao"): return [f"{n} = svc_take_strings({source}, &{n}_count);"]
    if sig == "ay": return [f"{n} = svc_take_bytes({source}, &{n}_length);"]
    return [f"{n} = {source};"]


def write(i):
    h, c, p = [], [], i.prefix
    objects, path = i.object()
    h += [f"/* {i.name} of {i.service} */", f'#define {p.upper()}_INTERFACE "{i.name}"', f'#define {p.upper()}_SERVICE "{i.service}"', ""]
    for name, ins, outs in i.methods:
        # a{sv} and other free forms coming out keep the whole answer alive: the caller gets the answer and reads in it
        free = [o for o in outs if o[1] not in NUMBERS and o[1] not in TEXTS and o[1] not in ("as", "ao", "ay")]
        made = [goes_in(*x) for x in ins]
        outputs = [f"{t}* {n}" if not t.startswith("const") else f"struct svc_value** {n}" for o in outs if o not in free for t, n in fields(*o)] + (["struct svc_value** answer"] if free else [])
        head = f"int {p}_{snake(name)}(" + ", ".join(objects + [x for m in made for x in m[0]] + outputs + ["int timeout_ms", "struct svc_fault* fault"]) + ")"
        if free: h.append(f"/* {', '.join(f'{snake(n)} ({t}) is svc_item(*answer, {outs.index((n, t))})' for n, t in free)}; svc_value_free(*answer) */")
        h.append(head + ";")
        c += [head, "{"] + (["\tstruct svc_value *arguments = svc_struct(), *reply;"] if ins else ["\tstruct svc_value *reply;"]) + ([] if not ins else ["\tint ok = 1;"]) + [""]
        for o in outs:
            if o in free: continue
            for t, n in fields(*o): c.append(f"\tif ({n} != NULL)\n\t\t*{n} = 0;")
        if free: c.append("\tif (answer != NULL)\n\t\t*answer = NULL;")
        for m in made: c.append(f"\tok = svc_add(arguments, {m[1]}) == 0 && ok;")
        if ins: c += ["\tif (!ok)", "\t{", "\t\tsvc_value_free(arguments);", "\t\targuments = NULL;", "\t\tif (fault != NULL)", '\t\t\tsnprintf(fault->name, sizeof(fault->name), "org.freedesktop.DBus.Error.InvalidArgs"), fault->message[0] = 0;', "\t\treturn -1;", "\t}"]
        c += [f'\treply = svc_call({i.kind}, "{i.service}", {path}, "{i.name}", "{name}", {"arguments" if ins else "NULL"}, timeout_ms, fault);', "\tif (reply == NULL)", "\t\treturn -1;"]
        for at, o in enumerate(outs):
            if o in free: continue
            f = fields(*o)
            n = f[0][1]
            if len(f) == 1: c.append(f"\tif ({n} != NULL)\n\t\t*" + comes_out(*o, f"svc_item(reply, {at})")[0])
            else: c.append(f"\tif ({n} != NULL && {f[1][1]} != NULL)\n\t\t*{n} = " + ("svc_take_bytes" if o[1] == "ay" else "svc_take_strings") + f"(svc_item(reply, {at}), {f[1][1]});")
        c += ["\tif (answer != NULL)", "\t\t*answer = reply;", "\telse", "\t\tsvc_value_free(reply);"] if free else ["\tsvc_value_free(reply);"]
        c += ["\treturn 0;", "}", ""]
    readable = [(n, t) for n, t, _, r in i.properties if r]
    if readable:
        h += ["", f"struct {p}_props {{"] + [f"\t{t} {n};" for x in readable for t, n in fields(*x)] + ["\tstruct svc_value* all;  /* everything that the service said; the free forms above point into it */", "};",
              "/* 0, or -1 and nothing to free. What the service doesn't have is 0 or \"\". */",
              f"int {p}_get_props(" + ", ".join(objects + [f"struct {p}_props* props", "struct svc_fault* fault"]) + ");", f"void {p}_free_props(struct {p}_props* props);"]
        c += [f"int {p}_get_props(" + ", ".join(objects + [f"struct {p}_props* props", "struct svc_fault* fault"]) + ")", "{", "\tstruct svc_value *arguments = svc_struct(), *reply;", "\tconst struct svc_value* all;", "", "\tmemset(props, 0, sizeof(*props));",
              f'\tif (svc_add(arguments, svc_text(\'s\', "{i.name}")) != 0)', "\t{", "\t\tsvc_value_free(arguments);", "\t\treturn -1;", "\t}",
              f'\treply = svc_call({i.kind}, "{i.service}", {path}, "org.freedesktop.DBus.Properties", "GetAll", arguments, 0, fault);', "\tif (reply == NULL)", "\t\treturn -1;", "\tprops->all = reply;", "\tall = svc_item(reply, 0);"]
        for n, t in readable: c += ["\t" + x for x in comes_out(n, t, f'svc_get(all, "{n}")', "props->")]
        c += ["\treturn 0;", "}", "", f"void {p}_free_props(struct {p}_props* props)", "{"]
        for n, t in readable:
            if t in TEXTS or t == "ay": c.append(f"\tfree(props->{snake(n)});")
            elif t in ("as", "ao"): c.append(f"\tsvc_free_strings(props->{snake(n)}, props->{snake(n)}_count);")
        c += ["\tsvc_value_free(props->all);", "\tmemset(props, 0, sizeof(*props));", "}", ""]
    for name, sig, writable, _ in i.properties:
        if not writable: continue
        params, value = goes_in(name, sig)
        head = f"int {p}_set_{snake(name)}(" + ", ".join(objects + params + ["struct svc_fault* fault"]) + ")"
        h.append(head + ";")
        c += [head, "{", "\tstruct svc_value *arguments = svc_struct(), *reply;", "\tint ok;", "", f'\tok = svc_add(arguments, svc_text(\'s\', "{i.name}")) == 0;', f'\tok = svc_add(arguments, svc_text(\'s\', "{name}")) == 0 && ok;',
              f"\tok = svc_add(arguments, svc_variant({value})) == 0 && ok;", "\tif (!ok)", "\t{", "\t\tsvc_value_free(arguments);", "\t\treturn -1;", "\t}",
              f'\treply = svc_call({i.kind}, "{i.service}", {path}, "org.freedesktop.DBus.Properties", "Set", arguments, 0, fault);', "\tsvc_value_free(reply);", "\treturn reply != NULL ? 0 : -1;", "}", ""]
    watched = [(n, x, i.name) for n, x in i.signals]
    if readable: watched.append(("PropsChanged", [("interface", "s"), ("changed", "a{sv}"), ("invalidated", "as")], "org.freedesktop.DBus.Properties"))
    for name, args, interface in watched:
        say = "props" if name == "PropsChanged" else snake(name)
        given = [handed(n, t, f"svc_item(arguments, {k})") for k, (n, t) in enumerate(args)]
        if say == "props": given = given[1:]
        h += ["", f"typedef void (*{p}_{say}_fn)(" + ", ".join(["void* context", "const char* path"] + [g[0] for g in given]) + ");",
              f"unsigned {p}_on_{say}(const char* path, {p}_{say}_fn handler, void* context);  /* path NULL: every object; svc_unwatch */"]
        c += [f"static void got_{p}_{say}(void* context, const char* path, const struct svc_value* arguments)", "{", "\tstruct svc_handler* to = context;", ""]
        if say == "props": c += [f'\tif (strcmp(svc_str(svc_item(arguments, 0)), "{i.name}") != 0)', "\t\treturn;"]
        c += ([] if given else ["\t(void) arguments;"]) + [f"\t(({p}_{say}_fn) to->handler)(" + ", ".join(["to->context", "path"] + [g[1] for g in given]) + ");", "}", "",
              f"unsigned {p}_on_{say}(const char* path, {p}_{say}_fn handler, void* context)", "{", "\tstruct svc_handler* to = malloc(sizeof(*to));", "", "\tif (to == NULL)", "\t\treturn 0;",
              "\tto->handler = (void (*)(void)) handler;", "\tto->context = context;",
              f'\treturn svc_watch_owning({i.kind}, "{i.service}", path, "{interface}", "{"PropertiesChanged" if say == "props" else name}", got_{p}_{say}, to, free);', "}", ""]
    return h, c, bool(watched)


def main():
    q = argparse.ArgumentParser(); q.add_argument("xml", nargs="+", type=Path); q.add_argument("-o", type=Path); q.add_argument("--check", action="store_true"); a = q.parse_args()
    licence = (Path(__file__).resolve().parent / "licence.txt").read_text()
    for file in a.xml:
        root = ET.parse(file).getroot()
        interfaces = [Interface(e, notes(root), file) for e in root.findall("interface")]
        if a.check:
            for i in interfaces: print(f"{file.name}\t{i.name}\t{len(i.methods)} methods\t{len(i.signals)} signals\t{len(i.properties)} properties")
            continue
        head, code, any_watch = [], [], False
        for i in interfaces:
            h, c, w = write(i); head += h + [""]; code += c; any_watch |= w
        name = "svc_" + file.stem.replace("-", "_"); guard = f"DARLING_{name.upper()}_H_"; note = f"/* Generated by gen/dbusgen.py from xml/{file.name}. Change that file, not this one. */"
        (a.o / f"{name}.h").write_text("\n".join([licence, note, "", f"#ifndef {guard}", f"#define {guard}", "", '#include "svc_bus.h"', "", "#ifdef __cplusplus", 'extern "C" {', "#endif", "", *head, "#ifdef __cplusplus", "}", "#endif", "#endif", ""]))
        holder = ["struct svc_handler {", "\tvoid (*handler)(void);", "\tvoid* context;", "};", ""] if any_watch else []
        (a.o / f"{name}.c").write_text("\n".join([licence, note, "", f'#include "{name}.h"', "", "#include <stdio.h>", "#include <stdlib.h>", "#include <string.h>", "", *holder, *code]))


if __name__ == "__main__": main()
