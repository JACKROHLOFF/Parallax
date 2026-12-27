"""faces.py: macOS's public Swift interfaces, as faces.sh copied them out of an SDK (they stay out of the repository)."""
import os, re, sys
from functools import lru_cache
from pathlib import Path

SHARE = Path(os.environ.get("FACES") or (Path(os.environ.get("LAB_MAC", Path.home() / "Aurora/darling-lab")) / "share/faces" if sys.platform == "darwin" else "/share/faces"))

# What macOS has in several modules and Darling in one: the first is part of the second
IN = {"SwiftUICore": "SwiftUI", "CoreAudioTypes": "CoreAudio", "_DarwinFoundation1": "Darwin", "_DarwinFoundation2": "Darwin", "_DarwinFoundation3": "Darwin", "UIFoundation": "AppKit"}


@lru_cache(None)
def face(name):
    """macOS's public interface of a module, with the parts that Darling has in it; "" if there is none"""
    parts = [f.read_text() for n in [*[k for k, v in IN.items() if v == name and v != "Darwin"], name] if (f := SHARE / f"{n}.swiftinterface").exists()] if name not in IN else []
    text = "\n".join(parts)
    for k, v in IN.items():
        text = re.sub(rf"^((?:@\w+ )*(?:public )?import ){k}$", rf"\g<1>{v}" if v != name else "// ", text, flags=re.M)
        text = re.sub(rf"\b{k}(?=::|\.)", v, text)
    return text
