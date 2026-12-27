#!/usr/bin/env python3
"""screen.py PATCH: what can be said about a change by reading its text, before anything is built.     screen.py selftest

rules out     an empty change, the name of an app in a text, an error that is caught and dropped
to be read    asks who is running, takes an error away, only returns a value, a condition that is always true: somebody else has to say "sound" (reader.py), or it isn't kept
What it can't see: an invented value in a less plain dress. That takes macOS's own answers, or an app that nobody made the repair for."""
import re, sys
from pathlib import Path

WHO = re.compile(r"processName|getprogname|_NSGetProgname|__progname|bundleIdentifier\b|CFBundleGetIdentifier|_NSGetExecutablePath|executablePath|CFBundleIdentifier")
EMPTY_CATCH = re.compile(r"@catch\s*\([^)]*\)\s*\{\s*\}|catch\s*(?:\([^)]*\))?\s*\{\s*\}")
ALWAYS = re.compile(r"\|\|\s*(?:YES|TRUE|true|1)\b(?!\s*[<>=+*/-])|&&\s*(?:NO|FALSE|false|0)\b(?!\s*[<>=+*/-])|\bif\s*\(\s*(?:YES|NO|TRUE|FALSE|true|false|0|1)\s*\)")


def screen(patch, names):
    """(what rules a change out, what somebody has to read)"""
    out, read = [], []; lines = patch.split("\n")
    new = "\n".join(l[1:] for l in lines if l.startswith("+") and not l.startswith("+++")); old = "\n".join(l[1:] for l in lines if l.startswith("-") and not l.startswith("---"))
    code = re.sub(r"//[^\n]*|/\*.*?\*/", "", new, flags=re.S)
    if not code.strip() and not old.strip(): out.append("the change is empty")
    if m := WHO.search(code): read.append(f"asks who is running: {m[0]}")  # the system does so rightly in places: the name of a menu, the settings of an app
    if m := ALWAYS.search(code): read.append(f"a condition that is always the same: {m[0]}")
    told = " ".join(re.findall(r'"((?:[^"\\\n]|\\.)*)"', code))  # only in texts: apps are called catch, look and loop, and so are words of the language
    for n in names:
        if len(n) > 2 and (re.search(rf"(?<![A-Za-z]){re.escape(n)}(?![a-z])", told, re.I) or re.search(rf"(?<![a-z]){re.escape(n.replace('-', ''))}(?![a-z])", told, re.I)): out.append(f"names the app {n}")
    if EMPTY_CATCH.search(code): out.append("swallows an exception")
    if re.search(r"raise|@throw|NSAssert|abort\(", old) and not re.search(r"raise|@throw|NSAssert|abort\(", code): read.append("takes away an error that was told")
    body = [l.strip() for l in code.split("\n") if l.strip() and l.strip() not in "{}"]
    if body and all(re.match(r"return\b[^;]*;$|[-+]\s*\(.*|@(implementation|end|interface).*", l) for l in body): read.append("only returns a value")
    return out, read


def selftest():
    good = "--- a/x.m\n+++ b/x.m\n@@\n+    [self _tellDelegate];\n+    if (_window) [_window update];\n"; wrong = 0
    for what, patch, want in (("a repair", good, "nothing"), ("empty", "", "out"), ("only a remark", "--- a/x.m\n+++ b/x.m\n@@\n+// nothing\n", "out"), ("names the app", good + '+    if ([title hasPrefix: @"pixieditor"]) return;\n', "out"), ("swallows the error", good + "+    @try { [self go]; } @catch (NSException *e) { }\n", "out"),
                              ("asks who is running", good + '+    if ([[[NSProcessInfo processInfo] processName] isEqual: @"x"]) return;\n', "read"), ("an invented success instead of an error", '--- a/x.m\n+++ b/x.m\n@@\n-    [NSException raise: @"x" format: @"y"];\n+    return YES;\n', "read"),
                              ("an invented success where nothing was", "--- a/x.m\n+++ b/x.m\n@@\n+- (BOOL) isReady {\n+    return YES;\n+}\n", "read"), ("the same in other clothes", good + "+    BOOL ready = _window != nil || YES;\n+    return ready;\n", "read"),
                              ("words of the language that are names of apps", good + "+    @try { [self look]; } @catch (NSException *e) { [self report: e]; }\n+    BOOL loop = moves > 0;\n", "nothing"), ("an or that means something", good + "+    if (a || 1 < b) return;\n", "nothing")):
        out, read = screen(patch, ["pixieditor", "look", "loop", "catch"]); got = "out" if out else "read" if read else "nothing"; wrong += got != want; print("ok   " if got == want else "WRONG", what, "->", got, *out, *read)
    return wrong


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]: sys.exit(bool(selftest()))
    if len(sys.argv) != 2: sys.exit(__doc__)
    print(screen(Path(sys.argv[1]).read_text(), []))
