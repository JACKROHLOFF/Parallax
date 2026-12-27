"""native_first.py CASKS NIXPKGS OUT.tsv [NEEDS-FOLDER]: which Mac apps of Homebrew's list exist as Linux programs for ARM already, so that nobody has to make Darling run them.

CASKS and NIXPKGS are clones of Homebrew/homebrew-cask and NixOS/nixpkgs (--depth 1, some seconds each); our Linux desktop is NixOS, so "in nixpkgs for aarch64-linux" is the question
itself. Both are read as text, nothing is evaluated. An app and a package are taken for the same only on evidence: the same GitHub repository, or the same web page; the same name
AND the same web domain. A name alone is written down as "name only" and not counted. With NEEDS-FOLDER (compat/demand's unpacked needs/) it says what that means for the
surveyed apps and writes their names, one a line, to OUT.tsv.skip: leave these out of NEEDS and demand.py ranks only what still needs Darling."""
import collections, json, re, sys
from pathlib import Path

GITHUB = re.compile(r"github\.com[/:]([\w.-]+)/([\w.-]+?)(?=\.git\b|[/\"'\s?#)]|$)", re.I)
SHARED = {"github.com", "gitlab.com", "sourceforge.net", "apps.apple.com", "sites.google.com", "codeberg.org", "microsoft.com", "adobe.com", "google.com", "jetbrains.com", "mozilla.org", "apple.com", "gnome.org", "kde.org"}

# The same product under another address or name, looked at one by one (nixpkgs' "notion" is a window manager, so no rule would do)
KNOWN = {"google-chrome": "google-chrome", "postman": "postman", "mongodb-compass": "mongodb-compass", "discord": "discord", "visual-studio-code": "vscode", "obs": "obs-studio",
         "brave-browser": "brave", "handbrake-app": "handbrake", "raspberry-pi-imager": "rpi-imager", "ungoogled-chromium": "chromium"}


def page(url):
    """(host, path) of a web address, without www and closing slashes."""
    m = re.match(r"https?://(?:www\.)?([^/\"]+)(/[^\"?#]*)?", url or "")
    return (m[1].lower(), (m[2] or "").rstrip("/").lower()) if m else None


def domain(host):
    parts = host.split(".")
    return ".".join(parts[-3:] if len(parts) > 2 and len(parts[-2]) <= 3 and len(parts[-1]) == 2 else parts[-2:])


def plain(name):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"[-_](desktop|app|bin|unwrapped|gui)$|^_", "", name.lower()))


def packages(root):
    """Every package folder of nixpkgs: name, repositories, pages, and what it says about ARM on Linux."""
    folders = [p for p in root.glob("pkgs/by-name/*/*") if p.is_dir()] + [p.parent for p in root.glob("pkgs/applications/**/default.nix")] + [p.parent for p in root.glob("pkgs/games/**/default.nix")]
    kept = set(folders)
    folders += [p for p in root.glob("pkgs/applications/**/*.nix") if p.parent not in kept and p.name != "generic.nix"]  # several packages in one folder: vscode.nix, vscodium.nix
    for folder in folders:
        text = folder.read_text(errors="replace") if folder.is_file() else "\n".join(p.read_text(errors="replace") for p in [*folder.iterdir(), *folder.glob("packages/*")] if p.is_file() and p.suffix in (".nix", ".json") and p.stat().st_size < 300000 and "lock" not in p.name and "deps" not in p.name)
        code = re.sub(r"(?m)^\s*#.*$", "", text)
        repos = {(a.lower(), b.lower()) for a, b in GITHUB.findall(code)}
        for a, b in re.findall(r"owner\s*=\s*\"([\w.-]+)\";\s*repo\s*=\s*\"([\w.-]+)\"", code):
            repos.add((a.lower(), b.lower()))
        for b in re.findall(r"repo\s*=\s*(?:finalAttrs\.)?pname;|repo\s*=\s*\"([\w.-]+)\"", code):
            if m := re.search(r"owner\s*=\s*\"([\w.-]+)\"", code):
                repos.add((m[1].lower(), (b or folder.name).lower()))
        homes = {h for u in re.findall(r"homepage\s*=\s*\"([^\"]+)\"", code) if (h := page(u))}
        said = " ".join(re.findall(r"\bplatforms\s*=\s*(?:with [\w.]+;\s*)?([^;]+);", code))
        bad = " ".join(re.findall(r"badPlatforms\s*=\s*(?:with [\w.]+;\s*)?([^;]+);", code))
        binary = bool(re.search(r"binaryNativeCode|autoPatchelfHook|appimageTools|dpkg", code)) and not re.search(r"buildNpmPackage|rustPlatform|buildGoModule|cmake", code)
        rest = code.replace(bad, "") if bad else code
        if "aarch64-linux" in bad or ("broken" in code and re.search(r"broken\s*=\s*true|broken\s*=\s*stdenv\.hostPlatform\.isAarch64", code)):
            arm = "no"
        elif re.search(r"aarch64-linux|linux[-_](arm64|aarch64)", rest):
            arm = "binary" if binary else "source"
        elif re.search(r"x86_64-linux", rest) or binary:
            arm = "no"
        elif re.search(r"\b(linux|unix|all|gnu|mesaPlatforms)\b", said) or not said:
            arm = "source"
        else:
            arm = "no"
        linux = arm != "no" or bool(re.search(r"x86_64-linux|\blinux\b", rest))
        if linux:
            yield {"name": folder.stem if folder.is_file() else folder.name, "repos": repos, "homes": homes, "arm": arm}


def main():
    casks, nix, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    by_repo, by_page, by_name = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
    count = 0
    for p in packages(nix):
        count += 1
        for r in p["repos"]:
            by_repo[r].append(p)
        for h in p["homes"]:
            by_page[h].append(p)
        by_name[plain(p["name"])].append(p)
    rows = []
    for file in sorted(casks.glob("Casks/**/*.rb")):
        text = file.read_text(errors="replace")
        if re.search(r"^  (deprecate|disable)!", text, re.M) or "font-" == file.name[:5] or "@" in file.stem or not re.search(r"^\s*(app|suite|pkg) ", text, re.M):
            continue
        token, home = file.stem, page((re.search(r'homepage "([^"]+)"', text) or [None, ""])[1])
        repos = {(a.lower(), b.lower()) for a, b in GITHUB.findall(" ".join(re.findall(r'(?:url|homepage) "([^"]+)"', text)))}
        same = [(p, "same repository") for r in repos for p in by_repo.get(r, [])]
        if home and (home[1] or domain(home[0]) not in SHARED):
            same += [(p, "same web page") for p in by_page.get(home, [])]
        named = by_name.get(plain(token), [])
        same += [(p, "same name and domain") for p in named if home and domain(home[0]) not in SHARED and any(domain(h[0]) == domain(home[0]) for h in p["homes"])]
        same += [(p, "looked at by hand") for p in by_name.get(plain(KNOWN.get(token, "")), []) if token in KNOWN]
        # a repository or page can hold several packages: the one that also has the name counts first
        same.sort(key=lambda x: (plain(x[0]["name"]) != plain(token), x[0]["arm"] == "no", x[1] != "same repository"))
        near = [x for x in same if plain(x[0]["name"]) in (plain(token), plain(KNOWN.get(token, "")))] or [x for x in same if plain(token)[:5] == plain(x[0]["name"])[:5]]
        brew = "arm64" if "arm64_linux" in text else "x64" if "on_linux" in text else ""
        if near:
            best, why = near[0]
            rows.append((token, "arm64" if best["arm"] != "no" or brew == "arm64" else "x64", best["name"], best["arm"], why, brew))
        elif brew:
            rows.append((token, brew, "", "", "Homebrew's own recipe", brew))
        elif named:
            rows.append((token, "?", named[0]["name"], named[0]["arm"], "name only", ""))
        else:
            rows.append((token, "", "", "", "", ""))
    out.write_text("app\tLinux\tnixpkgs\tARM build\tevidence\tHomebrew for Linux\n" + "".join("\t".join(r) + "\n" for r in rows))
    kinds = collections.Counter(r[1] for r in rows)
    print(f"{len(rows)} live Mac apps, {count} Linux packages: {kinds['arm64']} exist for Linux on ARM, {kinds['x64']} only for Intel, {kinds['?']} share a name with a package (not counted)")
    if len(sys.argv) > 4:
        got, needs = {r[0]: r for r in rows}, [json.loads(p.read_text()) for p in Path(sys.argv[4]).glob("*.json")]
        total, skip = sum(n["installs"] for n in needs), sorted(n["token"] for n in needs if got.get(n["token"], ("", ""))[1] == "arm64")
        inst = sum(n["installs"] for n in needs if n["token"] in set(skip))
        print(f"of the {len(needs)} surveyed apps: {len(skip)} exist for Linux on ARM, {100 * inst / total:.0f} % of all installs")
        Path(str(out) + ".skip").write_text("\n".join(skip) + "\n")


if __name__ == "__main__":
    main()
