"""Is what virtualization.h says about Apple's interfaces true? And do the programs for the Macs build here at all?

The first needs objc2's translation of the public SDK, made by machine (github.com/madsmtm/objc2-generated):
    PARALLAX_OBJC2=FOLDER python3 -m unittest tests.test_machine_source"""

import os
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from parallax import build, macho

HEADER = build.INSIDE / "virtualization.h"
OBJC2 = os.environ.get("PARALLAX_OBJC2")
NUMBERS = {
    "BOOL": "bool", "bool": "bool", "NSInteger": "long", "NSUInteger": "unsigned long", "uint32_t": "u32", "u32": "u32", "uint64_t": "u64", "u64": "u64", "c_ulonglong": "u64", "u16": "u16",
    "int": "int", "c_int": "int", "double": "double", "CGFloat": "double", "c_double": "double", "NSTimeInterval": "double", "void": "void", "": "void", "()": "void",
    "NSRect": "NSRect", "NSOperatingSystemVersion": "NSOperatingSystemVersion", "instancetype": "object id", "id": "object id", "AnyObject": "object id", "Self": "object id",
}


def declared(text):
    """class -> (superclass, {sign + selector: (returns, [arguments])}) of a header in our own manner"""
    out = {}
    for name, parent, body in re.findall(r"^@interface (\w+) (?:: (\w+)|\(\w+\))(.*?)^@end", text, re.M | re.S):
        known = out.setdefault(name, [parent, {}])
        known[0] = known[0] or parent
        for sign, returns, rest in re.findall(r"^([-+]) \(([^)]*)\)(.*?);", body, re.M):
            parts = re.findall(r"(\w+):\(((?:[^()]|\([^()]*\))*)\)\w+", rest)
            selector = "".join(word + ":" for word, _ in parts) or rest.strip()
            known[1][sign + selector] = (ours(returns), [ours(kind) for _, kind in parts])
    return out


def ours(kind):
    kind = kind.strip()
    if "(^)" in kind:
        return "block(" + ", ".join(ours(one) for one in kind.split("(^)")[1].strip("()").split(",")) + ")"
    if kind.endswith("**"):
        return "error"
    return f"object {kind[:-1].strip()}" if kind.endswith("*") else NUMBERS[kind]


class Translation:
    """What objc2 says"""

    def __init__(self, folder):
        self.text = {part: "\n".join(path.read_text() for path in sorted(Path(folder, part).glob("*.rs"))) for part in ("Foundation", "AppKit", "Virtualization")}
        every = "\n".join(self.text.values())
        every = re.sub(r"^\s*///?.*\n", "", every, flags=re.M)
        self.plain = every
        self.enums = {name: NUMBERS[kind] for name, kind in re.findall(r"pub struct (\w+)\(pub (NSInteger|NSUInteger|u64|c_ulonglong)\)", every)}
        self.parents = {name: parents.split(",")[0].strip() for parents, name in re.findall(r"#\[unsafe\(super\(([^)]*)\)\)\](?:\s*#\[[^\n]*\])*\s*pub struct (\w+);", every)}
        self.methods = {}
        for name, body in re.findall(r"^impl (\w+) \{(.*?)^\}", every, re.M | re.S):
            for selector, arguments, returns in re.findall(r"method\(([\w:]+)\)\)\](?:\s*#\[[^\n]*\])*\s*pub (?:unsafe )?fn \w+\((.*?)\)(?: -> ([^;{]*?))?(?:;|\s*where)", body, re.S):
                self.methods.setdefault((name, selector.removesuffix("_")), (arguments, returns or ""))

    def kind(self, text):
        text = re.sub(r"\s+", " ", text).strip().rstrip(",")
        if found := re.search(r"Block<.*?fn\((.*?)\)(?: -> \w+)?,? ?>", text):
            return "block(" + ", ".join(self.kind(one) for one in found[1].split(",") if one.strip()) + ")"
        if found := re.fullmatch(r"(?:Option|Allocated)<(.*)>", text):
            return self.kind(found[1])
        if found := re.fullmatch(r"(?:Retained<|&mut |&|\*mut |\*const |NonNull<)(?:ProtocolObject<dyn )?(\w+).*", text):
            return "object id" if found[1] in ("AnyObject", "Self") else "object " + {"NSErrorDomain": "NSString"}.get(found[1], found[1])
        return self.enums.get(text) or NUMBERS.get(text, text)

    def method(self, name, selector):
        """(is it the class's own, returns, [arguments]) of the first class above that has it"""
        while name:
            if (name, selector) in self.methods:
                arguments, returns = self.methods[name, selector]
                parts, deep, word = [], 0, ""
                for c in re.sub(r"\s+", " ", arguments):
                    deep += (c in "<([") - (c in ">)]")
                    if c == "," and not deep:
                        parts.append(word)
                        word = ""
                    else:
                        word += c
                parts = [one.strip() for one in [*parts, word] if one.strip()]
                own = not any(one.startswith(("&self", "this:")) for one in parts)
                kinds = [self.kind(one.split(":", 1)[1]) for one in parts if ":" in one and not one.startswith("this:")]
                if found := re.match(r"Result<(.*), Retained<NSError>>$", re.sub(r"\s+", " ", returns).strip()):
                    return own, "bool" if found[1] == "()" else self.kind(found[1]), [*kinds, "error"]
                return own, self.kind(returns), kinds
            name = self.parents.get(name)
        return None

    def constant(self, name):
        found = re.search(rf'alias = "{name}"\)\]\s*(?:pub )?const \w+(?:: Self)? = (?:Self\()?([^;)]+)\)?;', self.plain)
        return eval(found[1], {}) if found else None  # a number or 1<<20


def same(here, there):
    if here == there:
        return True
    if here.startswith("block(") and there.startswith("block("):
        one, two = (some[6:-1].split(", ") for some in (here, there))
        return len(one) == len(two) and all(map(same, one, two))
    return here.startswith("object") and there.startswith("object") and "object id" in (here, there)


@unittest.skipUnless(OBJC2, "PARALLAX_OBJC2 doesn't name a copy of objc2-generated")
class Interfaces(unittest.TestCase):
    """A wrong selector or type would only show on a Mac, and there as a crash"""

    def test_every_class_and_method(self):
        truth, asked = Translation(OBJC2), 0
        for name, (parent, methods) in declared(HEADER.read_text()).items():
            if name != "NSString":  # objc2 writes it down in another manner
                self.assertIn(name, truth.parents)
            if parent and name != "VZMacGuestProvisioningOptions":
                chain, at = [], name
                while at := truth.parents.get(at):
                    chain.append(at)
                self.assertIn(parent, chain, name)
            for key, (returns, arguments) in methods.items():
                with self.subTest(f"{key[0]}[{name} {key[1:]}]"):
                    found = truth.method(name, key[1:])
                    self.assertIsNotNone(found, "there is no such method")
                    self.assertEqual(found[0], key[0] == "+")
                    self.assertTrue(same(returns, found[1]), f"returns {found[1]}, not {returns}")
                    self.assertEqual(len(arguments), len(found[2]), found[2])
                    for here, there in zip(arguments, found[2]):
                        self.assertTrue(same(here, there), f"takes {there}, not {here}")
                    asked += 1
        self.assertGreater(asked, 60)

    def test_every_constant(self):
        truth = Translation(OBJC2)
        found = re.findall(r"\b((?:VZ|NSActivity)\w+) = ([^,}]+?)(?=[,}]| \})", HEADER.read_text())
        self.assertGreaterEqual(len(found), 7)
        for name, value in found:
            self.assertEqual(eval(value.replace("ULL", ""), {}), truth.constant(name), name)

    def test_what_the_framework_calls(self):
        protocol = re.search(r"trait VZVirtualMachineDelegate.*?\n\}\n", Path(OBJC2, "Virtualization/VZVirtualMachineDelegate.rs").read_text() + "\n}\n", re.S)[0]
        for selector in ("guestDidStopVirtualMachine:", "virtualMachine:didStopWithError:"):
            self.assertIn(f"method({selector})", protocol)
            self.assertIn(selector.split(":")[0] + ":(VZVirtualMachine *)", (build.INSIDE / "machine.m").read_text())


@unittest.skipUnless(build._tool("clang") and (shutil.which("ld64.lld") or any(Path("/usr/lib").glob("llvm-*/bin/ld64.lld")) or os.uname().sysname == "Darwin"), "needs clang and lld")
class Builds(unittest.TestCase):
    def test_the_machine_builds_for_both_processors(self):
        with tempfile.TemporaryDirectory() as folder:
            for arch in build.ARCHS:
                out = build.build(build.INSIDE / "machine.m", Path(folder, arch), arch, ("Virtualization",), "27.0")
                image = macho.read(out)[arch]
                self.assertIn(build.FRAMEWORK.format("Virtualization", "A"), image.libraries)
                # It has to start on a Mac that lacks what came with macOS 27, so that must not be among the names that the loader wants
                self.assertNotIn("_OBJC_CLASS_$_VZMacGuestProvisioningOptions", {one.name for one in image.imports})
                self.assertIn("_OBJC_CLASS_$_VZMacOSInstaller", {one.name for one in image.imports})
