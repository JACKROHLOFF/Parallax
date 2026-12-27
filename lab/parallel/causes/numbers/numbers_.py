#!/usr/bin/env python3
"""numbers_.py [FRAMEWORK,...]: constants that have another number in Darling's headers than in macOS's. compat/shape asks the same, but takes only numbers written out; here names that stand for another constant (old names, sums of options) are worked out too.
An app holds macOS's numbers, so a wrong one means something else to Darling, or writes outside a table (NSTextBlockPadding is -1 on macOS and was 0 here). Compiles one file for each framework, runs nothing. In env.sh's setting."""
import os, re, subprocess, sys
from pathlib import Path
WORK = os.environ["WORK"]; GEN = Path(WORK, "calls/generated"); BARE = Path(__file__).resolve().parents[2] / "bare"
HEAD = {"AppKit": "AppKit/AppKit.h", "Foundation": "Foundation/Foundation.h", "QuartzCore": "QuartzCore/QuartzCore.h", "CoreFoundation": "CoreFoundation/CoreFoundation.h", "CoreGraphics": "CoreGraphics/CoreGraphics.h", "CoreText": "CoreText/CoreText.h", "CoreServices": "CoreServices/CoreServices.h", "ImageIO": "ImageIO/ImageIO.h", "Security": "Security/Security.h",
    "AVFoundation": "AVFoundation/AVFoundation.h", "CoreImage": "CoreImage/CoreImage.h", "WebKit": "WebKit/WebKit.h", "Metal": "Metal/Metal.h", "MetalKit": "MetalKit/MetalKit.h", "CoreMedia": "CoreMedia/CoreMedia.h", "CoreVideo": "CoreVideo/CoreVideo.h", "AudioToolbox": "AudioToolbox/AudioToolbox.h", "CoreAudio": "CoreAudio/CoreAudio.h", "CoreData": "CoreData/CoreData.h", "UserNotifications": "UserNotifications/UserNotifications.h", "Carbon": "Carbon/Carbon.h", "IOKit": "IOKit/IOKitLib.h", "SystemConfiguration": "SystemConfiguration/SystemConfiguration.h", "ServiceManagement": "ServiceManagement/ServiceManagement.h", "QuickLookUI": "Quartz/Quartz.h", "PDFKit": "Quartz/Quartz.h", "MapKit": "MapKit/MapKit.h", "CoreLocation": "CoreLocation/CoreLocation.h", "LocalAuthentication": "LocalAuthentication/LocalAuthentication.h", "StoreKit": "StoreKit/StoreKit.h", "Accessibility": "Accessibility/Accessibility.h", "ApplicationServices": "ApplicationServices/ApplicationServices.h"}
SIGNED = 1 << 63


def read():
    """framework -> C name -> (type and name in Rust, expression)"""
    exprs, names = {}, {}
    for p in GEN.glob("*/*.rs"):
        scope = None; alias = None; fw = p.parent.name
        for l in re.sub(r"=\s*\n\s*", "= ", p.read_text(errors="replace")).splitlines():
            if m := re.match(r"impl (\w+) \{", l): scope = m[1]
            elif l.startswith("}"): scope = None
            elif m := re.match(r"\s*(?:const )?impl (\w+): ", l) or re.match(r"\s*impl (\w+): \w+ \{", l): scope = m[1]
            elif m := re.search(r'#\[doc\(alias = "(\w+)"\)\]', l): alias = m[1]
            elif m := re.match(r"\s*(?:pub )?const (\w+)(?:: [\w:]+)?\s*=\s*(.*);\s*$", l):
                key = (scope, m[1]); exprs[key] = m[2]; names.setdefault(fw, {})[alias or m[1]] = key; alias = None
            elif l.strip() and not l.strip().startswith(("#", "//")): alias = None
    return exprs, names


def work_out(exprs, key, seen=()):
    if key in seen or key not in exprs: return None
    e = exprs[key].strip()
    if m := re.fullmatch(r"\w+\((.*)\)", e, re.S): e = m[1]
    e = re.sub(r"\bas _\b|\bas \w+\b", "", e); ok = [True]
    def name(m):
        v = work_out(exprs, (key[0] if m[1] == "Self" else m[1], m[2]), seen + (key,)); ok[0] &= v is not None; return f"({v})"
    e = re.sub(r"\b(\w+)::(\w+)\.(?:0|bits\(\))", name, e); e = re.sub(r"(0x[0-9a-fA-F_]+|\b\d[\d_]*)(?:[iu](?:8|16|32|64|size))?\b", lambda m: m[1].replace("_", ""), e).replace("!", "~")
    if not ok[0] or not re.fullmatch(r"[-+*~|&()\s<>0-9a-fxA-F]+", e): return None
    try: v = eval(e, {"__builtins__": {}})
    except Exception: return None
    return v if isinstance(v, int) else None


if __name__ == "__main__":
    exprs, names = read(); want = sys.argv[1].split(",") if len(sys.argv) > 1 else HEAD; out = Path(WORK, "numbers"); out.mkdir(exist_ok=True); total = 0
    for fw in want:
        table = {n: (k, v) for n, k in names.get(fw, {}).items() if (v := work_out(exprs, k)) is not None}; src = out / f"{fw}.mm"
        # a name that Darling lacks is no fault of this kind: __typeof__ in a template would need it, so names are asked in two passes
        def ask(some, line): src.write_text(f"#import <{HEAD[fw]}>\n#line 1 \"numbers\"\n" + "".join(line(n) + "\n" for n in some)); return subprocess.run([str(BARE / "guest.sh"), str(src), str(out / "x.o"), "-fsyntax-only", "-ferror-limit=0", "-Wno-everything"], capture_output=True, text=True, errors="replace").stderr
        list_ = sorted(table); err = ask(list_, lambda n: f"static_assert((long long)({n}) == (long long)({table[n][1] & (1 << 64) - 1:#x}ull) || (sizeof({n}) == 4 && (unsigned)({n}) == (unsigned)({table[n][1] & (1 << 64) - 1:#x}ull)), \"{n}\");")
        if "file not found" in err: print(f"{fw}: {err.splitlines()[0][:160]}"); continue
        absent, wrong = set(), []
        for m in re.finditer(r"^numbers:(\d+):\d+: error: (.*)", err, re.M):
            n = list_[int(m[1]) - 1]
            if "static assertion failed" in m[2] or "static_assert failed" in m[2]: wrong.append(n)
            else: absent.add(n)
        wrong = [n for n in wrong if n not in absent]   # clang guesses a like-named constant for one that is absent, and then judges that
        total += len(wrong); print(f"{fw}: {len(list_)} constants worked out, {len(absent)} not in our headers, {len(wrong)} with another number")
        for n in wrong: print(f"  {n}\t{table[n][1]}\t{table[n][0][0] or ''}")
