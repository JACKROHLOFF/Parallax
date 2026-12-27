#!/usr/bin/env python3
"""ask.py: what macOS's Swift frameworks answer, asked by a program that is written out of their public interface: the raw value of every case, every constant, what a new value of each type holds, which argument
ends up in which property, how it is written as JSON.

  ask.py mac MODULE...      on a Mac with Xcode and the throwaway macOS (mac-host/mac): learned/MODULE.tsv, "question<tab>answer", for ever and for every lab
  ask.py here MODULE...     in the lab: the same questions to Darling's version; what differs, and how much agrees
  ask.py write MODULE OUT   only writes the program

make.py puts the answers into the framework: raw values and constants as they are, defaults and the way of the arguments as rules. FACES: the interfaces (faces.sh)."""
import json, os, re, subprocess, sys, time
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent)]
from face import *  # noqa: E402,F403
from faces import face  # noqa: E402

LEARNED = here / "learned"
ON_MAC = sys.platform == "darwin"
SIMPLE = {"Swift.String": '"text{n}"', "Swift.Substring": '"text{n}"', "Swift.Int": "{n}", "Swift.UInt": "{n}", "Swift.Bool": "{b}", "Swift.Double": "{n}.5", "Swift.Float": "{n}.5", "CoreFoundation.CGFloat": "{n}.5",
          "Swift.Character": '"c"', "Foundation.URL": 'Foundation.URL(string: "https://example.com/{n}")!', "Foundation.Date": "Foundation.Date(timeIntervalSince1970: {n}000)", "Foundation.Data": "Foundation.Data([{n}, 2, 3])",
          "Foundation.UUID": 'Foundation.UUID(uuidString: "00000000-0000-0000-0000-0000000000{n:02}")!', "Foundation.TimeInterval": "{n}.5", "CoreFoundation.CGSize": "CoreFoundation.CGSize(width: {n}, height: 2)",
          "CoreFoundation.CGPoint": "CoreFoundation.CGPoint(x: {n}, y: 2)", "CoreFoundation.CGRect": "CoreFoundation.CGRect(x: {n}, y: 2, width: 3, height: 4)", "Foundation.Locale": 'Foundation.Locale(identifier: "en_US")',
          "Foundation.TimeZone": "Foundation.TimeZone(secondsFromGMT: 0)!", "Foundation.Calendar": "Foundation.Calendar(identifier: .gregorian)", "Foundation.LocalizedStringResource": '"text{n}"', "Swift.Duration": ".seconds({n})",
          "Foundation.DateComponents": "Foundation.DateComponents(year: 2000 + {n}, month: 2)", "Foundation.Decimal": "Foundation.Decimal({n})", "Foundation.AttributedString": 'Foundation.AttributedString("text{n}")', "Swift.AnyHashable": '"text{n}"',
          **{f"Swift.{u}Int{b}": "{n}" for u in ("", "U") for b in (8, 16, 32, 64)}}
PROGRAM = r'''
import Foundation
import Combine
setvbuf(stdout, nil, _IONBF, 0)
func q(_ s: String) -> String {
  var o = "\""
  for u in s.unicodeScalars { switch u { case "\"": o += "\\\""; case "\\": o += "\\\\"; default: if u.value < 32 { let h = String(u.value, radix: 16); o += "\\u" + String(repeating: "0", count: 4 - h.count) + h } else { o.unicodeScalars.append(u) } } }
  return o + "\""
}
func number(_ x: Double) -> String { x.isNaN ? "{\"f\":\"nan\"}" : x.isInfinite ? "{\"f\":\"\(x < 0 ? "-inf" : "inf")\"}" : "{\"f\":\(x)}" }
func integer<I: BinaryInteger>(_ i: I) -> String { String(i) }
func floating<F: BinaryFloatingPoint>(_ f: F) -> String { number(Double(f)) }
func raw<R: RawRepresentable>(_ r: R) -> Any { r.rawValue }
func plain(_ s: String) -> String { var t = s; while let r = t.range(of: "0x[0-9a-f]{5,}", options: .regularExpression) { t.replaceSubrange(r, with: "0x") }; return String(t.prefix(1000)) }
// How a type lies in memory: an application that was built with a @frozen type has its layout inside of it. The fields come from the standard library's own _forEachField(of:options:body:).
@_silgen_name("$ss13_forEachField2of7options4bodySbypXp_s01_bC7OptionsVSbSPys4Int8VG_SiypXps13_MetadataKindOtXEtF")
func eachField(_ of: Any.Type, _ options: UnsafeRawPointer, _ body: (UnsafePointer<CChar>, Int, Any.Type, UnsafeRawPointer) -> Bool) -> Bool
struct Said { let json: String }
func layout<T>(_ t: T.Type) -> Said {
  var fields: [String] = []; var options: UInt32 = 0
  _ = eachField(t, &options) { name, offset, type, _ in fields.append(q("\(String(cString: name))@\(offset): \(String(reflecting: type))")); return true }
  return Said(json: "{\"size\":\(MemoryLayout<T>.size),\"align\":\(MemoryLayout<T>.alignment),\"fields\":[" + fields.joined(separator: ",") + "]}")
}
func bits<T>(_ v: T) -> Said { Said(json: "{\"bits\":\"" + withUnsafeBytes(of: v) { $0.map { String($0, radix: 16) }.joined(separator: " ") } + "\"}") }
final class AnObject: NSObject, ObservableObject {}
struct AThing: Identifiable, Hashable { var id = 1 }
func say(_ v: Any?, _ depth: Int = 0) -> String {
  guard let v = v else { return "null" }
  if let l = v as? Said { return l.json }
  let kind = type(of: v)
  if kind == String.self { return "{\"s\":" + q(plain(v as! String)) + "}" }
  if kind == Bool.self { return (v as! Bool) ? "true" : "false" }
  let m = Mirror(reflecting: v)
  if m.displayStyle == .optional { return m.children.first.map { say($0.value, depth) } ?? "null" }
  if let i = v as? any BinaryInteger { return integer(i) }
  if let f = v as? any BinaryFloatingPoint { return floating(f) }
  if let u = v as? URL { return "{\"url\":" + q(u.absoluteString) + "}" }
  if let d = v as? Date { return "{\"date\":\(d.timeIntervalSince1970)}" }
  if let d = v as? Data { return "{\"data\":\"" + d.prefix(200).base64EncodedString() + "\"}" }
  if let s = v as? CGSize { return "{\"size\":[\(s.width),\(s.height)]}" }
  if let s = v as? CGPoint { return "{\"point\":[\(s.x),\(s.y)]}" }
  let name = String(reflecting: kind)
  if let r = v as? any RawRepresentable, depth < 4 { return "{\"t\":" + q(name) + ",\"raw\":" + say(raw(r), depth + 1) + "}" }
  if m.displayStyle == .enum { return m.children.first.map { "{\"t\":" + q(name) + ",\"case\":" + q($0.label ?? "?") + ",\"of\":" + (depth < 3 ? say($0.value, depth + 1) : "0") + "}" } ?? "{\"t\":" + q(name) + ",\"case\":" + q("\(v)") + "}" }
  if m.displayStyle == .collection, depth < 3 { return "[" + m.children.prefix(20).map { say($0.value, depth + 1) }.joined(separator: ",") + "]" }
  return "{\"t\":" + q(name) + ",\"d\":" + q(plain(String(describing: v))) + "}"
}
func json(_ v: Any) -> Any? { guard let e = v as? any Encodable else { return "not encodable" }; let c = JSONEncoder(); c.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]; do { return String(decoding: try c.encode(e), as: UTF8.self) } catch { return "throws \(type(of: error))" } }
@MainActor var prefix = ""
@MainActor func a(_ name: String, _ v: @autoclosure () throws -> Any?) { print(prefix + name, terminator: "\t"); do { print(say(try v())) } catch { print("{\"throws\":" + q(String(describing: type(of: error))) + "}") } }
'''


# What can stand for the parameter of a generic type, by what is asked of it
STANDS = {"View": "SwiftUI.EmptyView", "ViewModifier": "SwiftUI.EmptyModifier", "Shape": "SwiftUI.Rectangle", "InsettableShape": "SwiftUI.Rectangle", "ShapeStyle": "SwiftUI.Color", "VectorArithmetic": "Swift.Double", "Animatable": "SwiftUI.EmptyModifier",
          "StringProtocol": "Swift.String", "RandomAccessCollection": "[AThing]", "Collection": "[AThing]", "Sequence": "[AThing]", "MutableCollection": "[AThing]", "RangeReplaceableCollection": "[AThing]", "BidirectionalCollection": "[AThing]", "ObservableObject": "AnObject",
          "AnyObject": "AnObject", "Identifiable": "AThing", "Gesture": "SwiftUI.TapGesture", "Commands": "SwiftUI.EmptyCommands", "Layout": "SwiftUI.VStackLayout", "BinaryFloatingPoint": "Swift.Double", "FloatingPoint": "Swift.Double", "Publisher": "Combine.Empty<Swift.Int, Swift.Never>",
          "Subject": "Combine.PassthroughSubject<Swift.Int, Swift.Never>", "Error": "Swift.Never", "Codable": "Swift.Int", "TransitionProtocol": "SwiftUI.OpacityTransition", "Transition": "SwiftUI.OpacityTransition", "ParseableFormatStyle": "Foundation.IntegerFormatStyle<Swift.Int>",
          "FormatStyle": "Foundation.IntegerFormatStyle<Swift.Int>", "ResizableAttribute": "Swift.Int"}


def escaped(text):
    return text.replace("\\", "\\\\").replace('"', '\\"')


class Asker:
    def __init__(self, module, face):
        self.module, self.lines, self.probes = module, [], 0
        self.tops, _ = parse(bare(face) if "/*" in face else face)
        self.types, self.members = {}, {}
        self.collect(self.tops, "", False)

    def collect(self, decls, path, generic):
        for d in decls:
            if d.kind in ("struct", "class", "enum", "actor", "protocol"):
                p = f"{path}.{d.name}" if path else d.name
                g = generic or bool(re.match(r"\w+\s+[`\w]+\s*<", d.head))
                self.types[p] = (d, g)
                self.members.setdefault(p, []).extend(d.body)
                self.collect(d.body, p, g)
            elif d.kind == "extension" and " where " not in d.head:
                p = re.sub(rf"^{self.module}\.", "", d.name)
                self.members.setdefault(p, []).extend(d.body)
                self.collect(d.body, p, generic)

    def usable(self, d):
        return not any(re.match(r"@available\((?:macOS|\*)[^)]*unavailable|@_spi|@_alwaysEmitIntoClient", a) for a in d.attrs) and not {"internal", "package", "private", "fileprivate"} & set(d.mods) and not d.name.startswith("_")

    def value(self, t, n, depth=0):
        """Source text of a value of a type, or None"""
        t = re.sub(r"^(?:(?:@escaping|@autoclosure|@Sendable|@MainActor|@_implicitSelfCapture|sending|consuming|borrowing|__owned|__shared|any)\s+|@[\w.]+(?:<[^>]*>)?\s+)+", "", t.strip())
        if t in SIMPLE:
            return re.sub(r"\{n(:02)?\}", lambda m: f"{n:02}" if m[1] else str(n), SIMPLE[t]).replace("{b}", "true" if n % 2 else "false")
        if t.endswith("?"):
            return self.value(t[1:-2] if t.startswith("(") and t.endswith(")?") else t[:-1], n, depth)
        if t.startswith("[") and t.endswith("]"):
            k = split(t[1:-1], ":")
            parts = [self.value(x, n + i, depth) for i, x in enumerate(k)]
            return None if None in parts else "[" + ": ".join(parts) + "]"
        if m := re.match(r"\((.*)\)\s*->\s*(?:Swift\.Void|\(\))$", t):
            count = len(split(m[1]))
            return "{ " + (", ".join("_" for _ in range(count)) + " in " if count else "") + "}"
        path = re.sub(rf"^{self.module}\.", "", t)
        if path not in self.types or self.types[path][1] or depth > 2:
            return None
        d = self.types[path][0]
        if d.kind == "enum":
            cases = [m for m in d.body if m.kind == "case" and "(" not in m.head and self.usable(m)]
            return f"{self.module}.{path}.{cases[-1 if n % 2 else 0].name}" if cases else None
        for m in self.members[path]:
            if m.kind == "init" and self.usable(m) and not re.match(r"init[?!]", m.head) and "throws" not in m.head and "async" not in signature(m).effects:
                args = self.arguments(m, n, depth + 1, False)
                if args is not None:
                    return f"{self.module}.{path}({args})"
        return next((f"{self.module}.{path}.{m.name}" for m in self.members[path] if m.kind in ("var", "let") and "static" in m.mods and of_type(m) in (t, "Self") and self.usable(m)), None)

    def arguments(self, m, n, depth, whole, given=None):
        """Source text of the arguments of a call; GIVEN gets (label, text) of each"""
        out = []
        s = signature(m)
        if s.generics or s.where:
            return None
        for i, p in enumerate(s.params):
            if p.default and not whole:
                continue
            v = self.value(p.type, n + i, depth) if "..." not in p.type else self.value(p.type.replace("...", ""), n + i, depth)
            if v is None:
                if p.default:
                    continue
                return None
            out.append((p.label + ": " if p.label != "_" else "") + v)
            if given is not None and not v.startswith("{"):
                given.append((p.label if p.label != "_" else p.name, v, re.sub(r"^(?:(?:@escaping|@autoclosure|@Sendable|sending|consuming|borrowing|__owned|__shared|inout)\s+)+", "", p.type)))
        return ", ".join(out)

    def calls(self, on, members, static):
        """Lines that call the functions of a type that give something back"""
        out = []
        for m in members:
            if m.kind != "func" or static != bool({"static", "class"} & set(m.mods)) or "mutating" in m.mods or not re.match(r"func\s+`?[A-Za-z_]", m.head) or m.name in ("hash", "encode"):
                continue
            s = signature(m)
            if "async" in s.effects or s.returns in ("", "()", "Swift.Void", "Void", "Swift.Never") or re.search(r"\bsome\b|~", s.returns) or any("inout" in p.type or "Unsafe" in p.type for p in s.params):
                continue
            args = self.arguments(m, 1, 1, False)
            if args is not None and len(out) < 60:
                out.append((f'a("{m.name.strip("`")}({escaped(args)})", {"try " if "throws" in s.effects else ""}{on}.{m.name}({args}))', False))
        return out

    def probe(self, prefix, lines):
        if lines:
            i = self.probes
            self.probes += 1
            self.lines.append((f'@MainActor func p{i}() {{ print("#{i}"); prefix = {json.dumps(prefix)}', i, True))
            self.lines += [("  " + l, i, must) for l, must in lines]
            self.lines.append(("}", i, True))

    def concrete(self, path):
        """A type with something in place of its parameters, as source text"""
        out, done = self.module, ""
        for part in path.split("."):
            done = f"{done}.{part}" if done else part
            head = self.types[done][0].head if done in self.types else ""
            out += "." + part
            if m := re.match(r"\w+\s+[`\w]+\s*<", head):
                end, open_ = m.end(), 1
                while open_ and end < len(head):
                    open_ += (head[end] == "<") - (head[end] == ">" and head[end - 1] != "-")
                    end += 1
                inside, rest, names = head[m.end():end - 1], head[end:], []
                asked = {}
                for x in split(inside):
                    n, _, c = x.partition(":")
                    names.append(n.strip())
                    asked[n.strip()] = [c.strip()] if c else []
                for x in split(rest.split(" where ", 1)[1]) if " where " in rest else []:
                    n, _, c = x.partition(":")
                    if c and n.strip() in asked:
                        asked[n.strip()].append(c.strip())
                if any(n.startswith("each ") for n in names):
                    return None
                found = [next((STANDS[k] for c in asked[n] for y in split(c, "&") if (k := re.sub(r"<.*", "", y).strip().split(".")[-1]) in STANDS), "Swift.Int") for n in names]
                out += "<" + ", ".join(found) + ">"
        return out

    def layouts(self):
        """The types whose layout applications have inside of them"""
        for path, (d, generic) in self.types.items():
            if not any(a.startswith("@frozen") for a in d.attrs) or d.kind not in ("struct", "enum") or {"internal", "package", "private", "fileprivate"} & set(d.mods) or any(re.match(r"@available\((?:macOS|\*)[^)]*unavailable", a) for a in d.attrs):
                continue
            t = self.concrete(path)
            if t is None:
                continue
            lines = [(f'a("{path}", layout({t}.self))', False)]
            if d.kind == "enum":
                lines += [(f'a("{path}.{c.name.strip("`")}", bits({t}.{c.name}))', False) for c in d.body if c.kind == "case" and "(" not in c.head]
            for line in lines:
                self.probe("layout ", [line])

    def write(self):
        M = self.module
        self.layouts()
        for path, (d, generic) in self.types.items():
            if generic or not self.usable(d) or d.kind == "protocol" or any(part.startswith("_") for part in path.split(".")):
                continue
            members = [m for m in self.members[path] if self.usable(m)]
            readable = [m for m in members if m.kind in ("var", "let") and "static" not in m.mods and "class" not in m.mods and not re.search(r"\b(async|throws|mutating get)\b", m.body if isinstance(m.body, str) else "") and not m.name.startswith("$")]
            q = f"{M}.{path}"
            if d.kind == "enum":
                cases = [m for m in d.body if m.kind == "case" and "(" not in m.head and self.usable(m)]
                if any(re.sub(r"^Swift\.", "", a) in ("String", "Int", "UInt", "Int32", "UInt32", "UInt8", "Int8", "Int16", "UInt16", "Int64", "UInt64", "Character") for a in (split(d.head.split(":", 1)[1]) if ":" in d.head else [])):
                    self.probe(f"raw {path}.", [(f'a("{c.name.strip("`")}", {q}.{c.name}.rawValue)', False) for c in cases])
                for p in [m for m in readable if m.name not in ("rawValue", "hashValue")]:
                    self.probe(f"of {path}.", [(f'a("{c.name.strip("`")}.{p.name.strip("`")}", {q}.{c.name}.{p.name})', False) for c in cases[:80]])
            statics = [m for m in members if m.kind in ("var", "let") and ("static" in m.mods or "class" in m.mods) and not re.search(r"\b(async|throws)\b", m.body if isinstance(m.body, str) else "") and "Never" not in m.head]
            for k in range(0, len(statics), 25):
                lines = []
                for m in statics[k:k + 25]:
                    lines.append((f'a("{m.name.strip("`")}", {q}.{m.name})', False))
                    lines += [(f'a("{m.name.strip("`")}.{p.name.strip("`")}", {q}.{m.name}.{p.name})', False) for p in self.readable(of_type(m), path)[:14]]
                self.probe(f"static {path}.", lines)
            self.probe(f"call {path}.", self.calls(q, members, True))
            if d.kind in ("struct", "class") or (d.kind == "enum" and readable):
                count = 0
                for m in members:
                    if m.kind != "init" or count > 9 or "async" in signature(m).effects or signature(m).params and "Decoder" in signature(m).params[0].type:
                        continue
                    forms = {}
                    for n, whole in ((1, False), (1, True), (4, True)):
                        given = []
                        args = self.arguments(m, n, 0, whole, given)
                        if args is not None and args not in forms:
                            forms[args] = given
                    for form, given in forms.items():
                        count += 1
                        failing, throwing = re.match(r"init[?!]", m.head), "throws" in signature(m).effects
                        make = f"{'try ' if throwing else ''}{q}({form})"
                        lines = [(f'let x = {make}', True)] if not failing and not throwing else [(f'guard let x = {"try? " if throwing else ""}{q}({form}) else {{ a("", nil); return }}', True)]
                        make = lines
                        lines = make + [(f'a("<{label.strip("`")}", ({v}) as {t if not t.endswith("...") else f"[{t[:-3]}]"})', False) for label, v, t in given] + [(f'a("{p.name.strip("`")}", x.{p.name})', False) for p in readable if p.name != "hashValue"] + [('a("as JSON", json(x))', False)]
                        self.probe(f"new {path}({form}).", lines)
                        if count < 4 and (more := self.calls("x", members, False)):
                            self.probe(f"call {path}({form}).", make + more)
        for d in self.tops:
            if d.kind in ("let", "var") and self.usable(d) and "async" not in (d.body or ""):
                self.probe("global ", [(f'a("{d.name}", {M}.{d.name})', False)])
        for line in self.calls(M, [d for d in self.tops if d.kind == "func" and self.usable(d)], False):
            self.probe("call ", [line])

    def readable(self, t, path=""):
        """The properties of a type of this module that can be asked without more"""
        t = path if t == "Self" else re.sub(rf"^{self.module}\.", "", t.rstrip("?"))
        if t not in self.types or self.types[t][1] or self.types[t][0].kind == "protocol":
            return []
        return [m for m in self.members[t] if m.kind in ("var", "let") and self.usable(m) and not {"static", "class"} & set(m.mods) and not re.search(r"\b(async|throws|mutating get)\b", m.body if isinstance(m.body, str) else "") and m.name not in ("hashValue", "rawValue", "description", "debugDescription", "customMirror") and not m.name.startswith("$")]

    def program(self, without):
        """The text, and for each line the probe that it belongs to; WITHOUT: {(probe, line of it)} or {probe} that didn't compile"""
        out, where, count = PROGRAM.split("\n"), [None] * len(PROGRAM.split("\n")), {}
        out.insert(1, f"import {self.module}")
        where.append(None)
        alive = []
        for text, i, must in self.lines:
            k = count[i] = count.get(i, -1) + 1
            if i in without or (i, k) in without:
                continue
            out.append(text)
            where.append((i, k, must))
            if k == 0:
                alive.append(i)
        n = len(alive)
        for k in range(0, n, 200):
            out.append(f"@MainActor let all{k}: [@MainActor () -> Void] = [" + ", ".join(f"p{i}" for i in alive[k:k + 200]) + "]")
        out.append("@MainActor let all: [@MainActor () -> Void] = " + (" + ".join(f"all{k}" for k in range(0, n, 200)) or "[]"))
        out.append('MainActor.assumeIsolated { let from = CommandLine.arguments.count > 1 ? Int(CommandLine.arguments[1])! : 0; for i in from..<max(from, all.count) { print("@\\(i)"); alarm(8); all[i]() } }')
        return "\n".join(out) + "\n", where


def compiled(asker, file, steps):
    """Writes the program and leaves out what doesn't compile, until the rest does. STEPS: commands that all have to go through, one after the other"""
    without, reached = set(), 0
    for n in range(40):
        text, where = asker.program(without)
        file.write_text(text)
        for i in range(max(0, reached - 1), len(steps)):
            done = subprocess.run([*steps[i], str(file)], capture_output=True, text=True, errors="replace")
            reached = max(reached, i)
            if done.returncode:
                break
        if not done.returncode:
            return without
        errors = [(int(l), m) for f, l, m in re.findall(r"^(\S+?):(\d+):\d+: error: (.*)$", done.stderr, re.M) if f.endswith(file.name)]
        before = len(without)
        for line, message in errors:
            at = where[line - 1] if line - 1 < len(where) else None
            if at:
                without.add(at[0] if at[2] else at[:2])
        if len(without) == before:
            raise SystemExit(f"{asker.module}: no more ideas: " + (str(errors[:3]) if errors else done.stderr[-1500:]))
    raise SystemExit(f"{asker.module}: still errors")


RUN = """export SWIFT_DETERMINISTIC_HASHING=1 TZ=UTC; i=0; rm -f answers errors; while :; do ./probe $i >> answers 2>> errors; r=$?; [ $r = 0 ] && break; echo "" >> answers; l=$(grep '^@' answers | tail -1); echo "!ended $r" >> answers; l=${l#@}; [ -z "$l" ] && break; [ $((l + 1)) -le $i ] && break; i=$((l + 1)); done; cat answers"""


def answers(text):
    """{question: answer} of a run; what ended the program is an answer too"""
    out, last = {}, ""
    for line in text.split("\n"):
        if line.startswith(("@", "#")) or not line:
            continue
        if line.startswith("!ended"):
            if last and "\t" in last and not last.split("\t", 1)[1]:
                out[last.split("\t")[0]] = "ends"
        elif "\t" in line:
            k, v = line.split("\t", 1)
            if v:
                out[k] = v
        last = line
    return out


def on_mac(module):
    begin = time.time()
    work = Path(os.environ.get("LAB_MAC", Path.home() / "Aurora/darling-lab")) / "share/ask" / module
    work.mkdir(parents=True, exist_ok=True)
    asker = Asker(module, face_of(module))
    asker.write()
    file, sdk = work / "main.swift", subprocess.run(["xcrun", "--show-sdk-path"], capture_output=True, text=True).stdout.strip()
    base = ["xcrun", "swiftc", "-suppress-warnings", "-swift-version", "5", "-target", "arm64-apple-macos27.0", "-sdk", sdk]
    without = compiled(asker, file, [[*base, "-typecheck"], [*base, "-Onone", "-o", str(work / "probe")]])  # some errors only show when code is made
    (work / "run.sh").write_text("cd \"$(dirname \"$0\")\"\n" + RUN + "\n")
    mac, env = str(here.parent.parent / "mac-host/mac"), {**os.environ, "NAME": os.environ.get("NAME", "ask")}
    subprocess.run([mac, "put", "-C", str(work), "probe", "/private/tmp/factory"], env=env, check=True, capture_output=True)
    subprocess.run([mac, "put", "-C", str(work), "run.sh", "/private/tmp/factory"], env=env, check=True, capture_output=True)
    subprocess.run([mac, "sh", "pkill -9 -x probe; pkill -9 -f factory/run.s[h]; true"], env=env, capture_output=True, timeout=60)
    runs = [answers(subprocess.run([mac, "sh", "bash /private/tmp/factory/run.sh"], env=env, capture_output=True, text=True, errors="replace", timeout=900).stdout) for _ in range(2)]
    found = {k: v for k, v in runs[0].items() if runs[1].get(k) == v}  # what is another every time says nothing
    LEARNED.mkdir(exist_ok=True)
    (LEARNED / f"{module}.tsv").write_text("".join(f"{k}\t{v}\n" for k, v in sorted(found.items())))
    print(f"{module}: {len(found)} answers of macOS, {len(runs[0]) - len(found)} that are another every time; {len(without)} questions don't compile; {time.time() - begin:.0f} s", flush=True)


def learned(module):
    f = LEARNED / f"{module}.tsv"
    return dict(l.split("\t", 1) for l in f.read_text().splitlines() if "\t" in l) if f.exists() else {}


def in_darling(module, shown=int(os.environ.get("SHOWN") or 12)):
    import build
    begin, truth = time.time(), learned(module)
    if not truth:
        raise SystemExit("macOS was never asked")
    work = build.LAB / f"probes/ask-{module}"
    work.mkdir(parents=True, exist_ok=True)
    asker = Asker(module, face_of(module))
    asker.write()
    file, words = work / "main.swift", build.client()
    without = compiled(asker, file, [[*words, "-typecheck"], [*words, "-c", "-o", str(work / "probe.o")]])
    nobody = build.program([work / "probe.o"], work / "probe")
    (work / "run.sh").write_text("cd \"${TMPDIR:-/tmp}\"; cp \"$(dirname \"$0\")/probe\" probe\n" + RUN + "\n")
    subprocess.run(["chmod", "-R", "a+rX", str(work)])
    out = build.FACTORY / module / "asked"
    subprocess.run(["bash", str(here.parent.parent / "cloud/guest.sh"), str(out), "/bin/bash", f"/probes/ask-{module}/run.sh"], env={**os.environ, "ERRORS_APART": "1", "SAID": "0", "SECONDS_MOST": "300", "LIMIT": "400"}, capture_output=True)
    if not (out / "said.txt").exists():
        raise SystemExit("it never ran: " + (out / "log.txt").read_text()[-800:])
    ours = answers((out / "said.txt").read_text(errors="replace"))
    same = {k for k, v in truth.items() if alike(ours.get(k), v)}
    other = {k: (truth[k], ours[k]) for k in truth if k in ours and k not in same}
    lost = [k for k in truth if k not in ours]
    (build.FACTORY / module / "verified.json").write_text(json.dumps({"same": sorted(same), "other": other, "lost": lost, "not compiled": len(without), "nobody": nobody}, indent=1))
    print(f"{module}: {len(same)} of macOS's {len(truth)} answers are the same ({100 * len(same) / len(truth):.1f} %), {len(other)} other, {len(lost)} without an answer; {len(without)} questions don't compile, {len(nobody)} names are nowhere; {time.time() - begin:.0f} s")
    for k in list(other)[::max(1, len(other) // max(1, shown))][:shown]:
        print(f"      {k[:110]}\n          macOS   {other[k][0][:150]}\n          Darling {other[k][1][:150]}")


def alike(a, b):
    if a is None:
        return False
    plain = lambda s: re.sub(r"0x[0-9a-f]+", "0x", re.sub(r"\b(?:probe|Program)\.(?=A(?:nObject|Thing)\b)", "", re.sub(r"\bSwiftUICore\.", "SwiftUI.", s)))
    return a == b or plain(a) == plain(b)


def face_of(module):
    text = face(module)
    if not text:
        raise SystemExit(f"no interface of {module}")
    return text


if __name__ == "__main__":
    what, names = sys.argv[1], sys.argv[2:]
    if what == "write":
        asker = Asker(names[0], face_of(names[0]))
        asker.write()
        Path(names[1]).write_text(asker.program(set())[0])
        print(asker.probes, "questions")
    elif what in ("mac", "here"):
        for m in names:
            try:
                (on_mac if what == "mac" else in_darling)(m)
            except (SystemExit, subprocess.SubprocessError) as e:
                print(f"{m}: not asked: {str(e)[:600]}")
