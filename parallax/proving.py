"""Can the answers of this Mac be relied on? Everything that the tests on Linux can only play, asked of the real one: parallax mac prove NAME.

Each line is something that would spoil recordings without anybody noticing if it weren't so.
"""

from __future__ import annotations

import json
import tempfile
from collections.abc import Callable
from pathlib import Path

from . import recording
from .macs import Mac, NoAnswer, Session
from .recording import Questions

VERSION = """#import <Foundation/Foundation.h>
#include <stdio.h>
int main(void) {
    @autoreleasepool {
        NSOperatingSystemVersion v = [[NSProcessInfo processInfo] operatingSystemVersion];
        printf("%ld.%ld.%ld", (long)v.majorVersion, (long)v.minorVersion, (long)v.patchVersion);
#if defined(__x86_64__)
        puts(" x86_64");
#else
        puts(" arm64");
#endif
    }
    return 0;
}
"""
WINDOW = """#import <AppKit/AppKit.h>
#include <stdio.h>
int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSWindow *window = [[NSWindow alloc] initWithContentRect: NSMakeRect(50, 50, 200, 100) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: NO];
        [window orderFrontRegardless];
        printf("%s, %s\\n", [[NSScreen screens] count] ? "a screen" : "no screen", [window windowNumber] > 0 ? "a window" : "no window");
    }
    return 0;
}
"""
WALLED = """#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>
int main(void) {
    int file = open("/tmp/parallax-got-out", O_WRONLY | O_CREAT, 0600);
    if (file >= 0) unlink("/tmp/parallax-got-out");
    puts(file >= 0 ? "it could write" : "it couldn't write");
    return 0;
}
"""


def prove(mac: Mac, one: Callable = recording.compile_one, how: Callable[[], dict] = recording.compiler, ready: bool = False) -> list[tuple[bool, str, str]]:
    """(was it so, what, what came instead)"""
    out: list[tuple[bool, str, str]] = []

    def so(good: bool, what: str, instead: object = "") -> None:
        out.append((bool(good), what, "" if good else str(instead)))

    with tempfile.TemporaryDirectory(prefix="parallax-") as place:
        folder = Path(place)
        for name, text in (("version", VERSION), ("window", WINDOW), ("walled", WALLED)):
            (folder / f"{name}.m").write_text(text)
        built = recording.build(Questions("prove", [folder / f"{name}.m" for name in ("version", "window", "walled")]), recording.PROCESSORS, folder, one, how)
        so(not built.failed, "programs for both processors can be built here", built.failed)

        def told(session: Session, name: str, processor: str, walled: bool) -> str:
            its = recording.Built({(name, processor): built.programs[name, processor]}, {}, {})
            steady, unsteady, _ = recording.ask_programs(session, its, processor, walled, 3, 30, lambda _: None)
            if name in unsteady:
                return f"not the same three times: {unsteady[name]}"
            said = json.loads(steady[name])
            return said["out"] if said["end"] == "exit 0" else f"{said['end']} {said['out']}"

        with mac.session(ready) as session:
            who = session.who
            so(who.real and who.kind == mac.kind, f"it says itself that it is {mac.kind}", who.kind)
            so(not mac.about.get("build") or who.build == mac.about["build"], "it is the macOS that it was made with", who.build)
            codes = [session.run(script).code for script in ("exit 7", "sh -c 'kill -SEGV $$'")]
            so(codes == [7, 139], "a code and a signal come back as they were", codes)
            big = bytes(range(256)) * 8192
            so(session.run("cat", big).out == big, "two megabytes go there and come back unharmed")
            for processor in recording.PROCESSORS:
                if (processor != session.who.machine and not who.intel) or ("version", processor) not in built.programs:
                    continue
                said, wanted = told(session, "version", processor, not mac.spare), ".".join((who.version.split(" ")[0].split(".") + ["0", "0"])[:3]) + f" {processor}"
                so(said == wanted, f"a program for {processor} finds itself on macOS {who.version}", said)
            if ("walled", session.who.machine) in built.programs:
                said = told(session, "walled", session.who.machine, True)
                so(said == "it couldn't write", "a program in the sandbox can't write outside of it", said)
            if mac.spare and ("window", session.who.machine) in built.programs:
                so(who.desktop, "the one who asks is signed in at the screen", "nobody, or somebody else")
                said = told(session, "window", session.who.machine, False)
                so(said == "a screen, a window", "a program can open a window", said)
            if mac.how == "made":
                so(session.run("route -n get default").code != 0, "it has no network, so nothing from outside can change an answer", "there is a way out")
                so((who.language.split(",")[0], who.locale, who.zone) in (("en-US", "en_US", "GMT"), ("en-US", "en_US", "UTC")), "language, region and time zone are those of all machines", (who.language, who.locale, who.zone))
                session.run('echo mark > "$HOME/parallax-mark"').need("leaving a mark")
        if mac.how == "made":
            with mac.session() as session:
                so(session.run('test -e "$HOME/parallax-mark"').code == 1, "what one use leaves behind, the next one doesn't meet", "the mark was still there")
    return out


def tell(mac: Mac, **more) -> int:
    try:
        found = prove(mac, **more)
    except (NoAnswer, ValueError) as error:
        print(f"NO   {error}")
        return 1
    for good, what, instead in found:
        print(f"{'ok' if good else 'NO':4} {what}" + (f": {instead}" if instead else ""))
    bad = sum(not good for good, _, _ in found)
    print(f"{mac.name}: " + (f"{bad} of {len(found)} are not as they have to be: don't rely on its answers yet" if bad else f"all {len(found)} are as they have to be"))
    return 1 if bad else 0
