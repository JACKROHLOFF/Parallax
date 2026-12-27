#!/usr/bin/env python3
"""casks.py CASKS [OUT.json]: every Mac program of Homebrew's public list (a clone of github.com/Homebrew/homebrew-cask), with address, checksum, version and kind. ARCH=arm64|x86_64.

farm/farm.py's own list leaves out what its reader can't follow: casks that build their address from words like #{os} and #{url_end}, installers, apps in a folder. This one follows the words
that casks may use (version.major, before_comma, on_arch_conditional, on_system_conditional ...) and names each cask that it still can't read. Nothing of a cask is run; it is read as text.
Written per cask: url, sha256 (None: the cask says none), version, app or pkg (names), kind (app, pkg, installer, other), host (github or other), needs (macOS version)."""
import collections, json, os, re, sys
from pathlib import Path

ARM = os.environ.get("ARCH", "arm64") == "arm64"
MINE, OTHER = ("arm", "intel") if ARM else ("intel", "arm")
OLD = "el_capitan|sierra|high_sierra|mojave|catalina|big_sur|monterey|ventura|sonoma"
TEXT = r'"((?:#\{[^{}]*\}|[^"\\]|\\.)*)"'


def pick(rest):
    """The value for this processor and macOS of: "x" or  arm: "x", intel: "y"  or  macos: "x", linux: "y" """
    if m := re.match(rf"\s*{TEXT}", rest):
        return m[1]
    for word in (MINE, "macos", "arm64" if ARM else "x86_64"):
        if m := re.search(rf"\b{word}:\s*(?:on_(?:system|arch)_conditional\(?\s*(?:macos|{MINE}):\s*)?{TEXT}", rest):
            return m[1]
    return "" if re.search(rf"\b(?:{OTHER}|linux):", rest) else None


def change(value, calls):
    """A version after Homebrew's words for its parts"""
    for call in re.findall(r"\.(\w+(?:\((?:[^()]|\([^)]*\))*\))?|\[[^\]]*\])", calls):
        word, _, rest = call.partition("(")
        dots = value.split(",")[0].split(".") if isinstance(value, str) else []
        if word == "csv":
            value = value.split(",") if isinstance(value, str) else value
        elif call.startswith("["):
            return None
        elif word in ("first", "second", "third", "fourth", "last") and isinstance(value, list):
            i = -1 if word == "last" else ("first", "second", "third", "fourth").index(word)
            value = value[i] if i < len(value) else ""
        elif isinstance(value, list):
            return None
        elif word in ("major", "minor", "patch"):
            i = ("major", "minor", "patch").index(word)
            value = dots[i] if i < len(dots) else ""
        elif word in ("major_minor", "minor_patch", "major_minor_patch"):
            value = ".".join(dots[1:3] if word == "minor_patch" else dots[:2 if word == "major_minor" else 3])
        elif word == "before_comma":
            value = value.split(",")[0]
        elif word == "after_comma":
            value = value.partition(",")[2]
        elif word.startswith("no_"):
            value = value.translate({ord(c): None for c in {"no_dots": ".", "no_hyphens": "-", "no_underscores": "_", "no_dividers": ".-_"}.get(word, "")})
        elif m := re.fullmatch(r"(dots|hyphens|underscores)_to_(dots|hyphens|underscores|slashes)", word):
            sign = {"dots": ".", "hyphens": "-", "underscores": "_", "slashes": "/"}
            value = value.replace(sign[m[1]], sign[m[2]])
        elif word in ("to_s", "to_str", "chomp") and not rest:
            pass
        elif word in ("downcase", "upcase"):
            value = value.lower() if word == "downcase" else value.upper()
        elif word in ("tr", "sub", "gsub", "delete", "delete_prefix", "delete_suffix"):
            got = list(re.finditer(rf"{TEXT}|/((?:[^/\\]|\\.)*)/", rest))
            a = [m[1] if m[1] is not None else re.compile(m[2]) for m in got] + [""]
            if not got:
                return None
            if word == "tr" and isinstance(a[0], str):
                value = value.translate({ord(c): (a[1] or " ")[min(i, len(a[1]) - 1)] if a[1] else None for i, c in enumerate(a[0])})
            elif word in ("sub", "gsub"):
                to = re.sub(r"\\\\(\d)", r"\\\1", a[1])
                value = re.sub(a[0] if not isinstance(a[0], str) else re.escape(a[0]), to, value, count=word == "sub")
            elif word == "delete":
                value = "".join(c for c in value if c not in a[0])
            else:
                value = value.removeprefix(a[0]) if word == "delete_prefix" else value.removesuffix(a[0])
        else:
            return None
    return value if isinstance(value, str) else None


def fill(text, words):
    for _ in range(4):
        def one(m):
            got = words.get(m[1])
            got = change(got, m[2]) if got is not None and m[2] else got
            return m[0] if got is None else got
        new = re.sub(r"#\{(\w+)((?:\.\w+(?:\((?:[^()]|\([^)]*\))*\))?)*)\}", one, text)
        if new == text:
            break
        text = new
    return None if "#{" in text else text


def blocks(text):
    """The text without the parts for the other processor, older systems and Linux and without the notes; conditional blocks of ours are opened up"""
    out, skip = [], None
    for line in text.splitlines():
        depth = len(line) - len(line.lstrip())
        if skip is not None:
            if depth <= skip and line.strip():
                skip = None
                if line.strip() in ("end", "]", "EOS", "}"):
                    continue
            else:
                continue
        word = line.strip()
        if re.match(rf"on_(?:\w+ :or_older|{OTHER}|linux)\b.*do$|on_(?:{OLD})\b(?! :or_newer).*do$|(?:livecheck|caveats|postflight|preflight|uninstall_\w+)\b.*do$|(?:zap|uninstall|caveats)\b", word):
            skip = depth
        elif not re.match(r"on_\w+.*do$", word):
            out.append(line)
    return "\n".join(out) + "\n"


def read(text, name):
    needs = re.search(r"depends_on macos: (?:\">= )?:?(\w+)", text)
    text = blocks(text)
    if re.search(rf"^\s*depends_on arch: :?\[?:?{'x86_64' if ARM else 'arm64'}\]?\s*$", text, re.M):
        return "not for this processor"
    words = {"arch": "", "token": name, "os": ""}
    joined = re.sub(r",\s*\n\s*", ", ", text)
    for m in re.finditer(r"^\s*(\w+)(?: = |\s+)(.*)$", joined, re.M):
        word, rest = m[1], m[2]
        if " = " in m[0].split(m[2])[0] if rest else False:
            conditional = re.match(r"on_(?:arch|system)_conditional\s*\(?(.*)", rest)
            got = pick(conditional[1] if conditional else rest)
            if conditional or re.match(rf"\s*{TEXT}\s*(?:if .*)?$", rest):
                words[word] = got
            elif copy := re.match(r"(\w+)((?:\.\w+(?:\([^)]*\))?)*)\s*$", rest):
                words[word] = change(words.get(copy[1]) or "", copy[2]) if copy[1] in words else None
        elif word in ("version", "sha256", "arch", "os") and word not in ("url",):
            words.setdefault(word, None)
            words[word] = pick(rest) if not rest.startswith(":") else rest[1:].strip()
        if words.get(word) is None:
            words.pop(word, None)
    url = re.search(rf"^\s*url\s+{TEXT}", joined, re.M)
    if not url:
        return "address is found by a program"
    if "version" not in words:
        return "no version"
    at = fill(url[1], words)
    if not at:
        return "address not understood: " + url[1]
    names = {k: [fill(n, words) or n for n in re.findall(rf"^\s*{k}\s+{TEXT}", joined, re.M)] for k in ("app", "pkg")}
    digest = words.get("sha256")
    return {"url": at, "sha256": digest if digest and re.fullmatch(r"[0-9a-f]{64}", digest) else None, "version": words["version"], "app": (names["app"] or [""])[0].split("/")[-1], "apps": names["app"], "pkg": names["pkg"],
            "kind": "pkg" if names["pkg"] else "app" if names["app"] else "installer" if re.search(r"^\s*installer ", text, re.M) else "other", "host": "github" if re.match(r"https://(?:github\.com|[\w.-]*githubusercontent\.com)/", at) else "other",
            "needs": needs[1] if needs else ""}


def main(casks, out=None):
    found, no = {}, collections.defaultdict(list)
    for p in sorted((Path(casks) / "Casks").rglob("*.rb")):
        text = p.read_text()
        if p.stem.startswith("font-") or "@" in p.stem:
            continue
        if re.search(r"^\s*(deprecate|disable)!", text, re.M):
            no["given up"].append(p.stem)
            continue
        got = read(text, p.stem)
        if isinstance(got, str):
            no[got.split(":")[0]].append(p.stem)
        else:
            found[p.stem] = got
    if out:
        Path(out).write_text(json.dumps(found, indent=0))
    print(len(found), "read;", {k: len(v) for k, v in no.items()}, file=sys.stderr)
    print(dict(collections.Counter(f"{v['kind']} on {v['host']}" for v in found.values())), file=sys.stderr)
    return found, no


if __name__ == "__main__":
    found, no = main(*sys.argv[1:3])
    if os.environ.get("SHOW"):
        print({k: v[:60] for k, v in no.items() if k != "given up"})
