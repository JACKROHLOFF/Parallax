"""mac_api.py ELECTRON-API.json...: writes tables/mac-api.json, what of Electron exists only on macOS, from the machine-readable description that every Electron
release carries (github.com/electron/electron/releases/download/vN/electron-api.json, MIT). Several versions are joined: a name counts as Mac-only only if no version
offers it on Linux. The shim (shim/electron.js) makes its answers from this table and asks.mjs counts calls with it; nothing is typed by hand."""
import json, sys
from pathlib import Path

KINDS = (("methods", "own"), ("staticMethods", "own"), ("instanceMethods", "each"), ("properties", "own"), ("staticProperties", "own"), ("instanceProperties", "each"))
versions, table, everywhere = [], {}, set()


def number(api):
    return [int(x) for x in api[0]["version"].lstrip("v").split("-")[0].split(".")]


for api in sorted((json.loads(Path(f).read_text()) for f in sys.argv[1:]), key=number):
    if "os_macos" not in str(api):
        continue  # before version 5 the description didn't say which system a name belongs to
    versions.append(api[0]["version"])
    for module in api:
        if module["type"] not in ("Module", "Class"):
            continue
        for key, whose in KINDS:
            for item in module.get(key) or []:
                systems = {t for t in item.get("additionalTags", []) if t.startswith("os_")}
                value = item if "ropert" in key else item.get("returns") or {}
                promise = (value.get("innerTypes") or [{}])[0] if value.get("type") == "Promise" else None
                table[module["name"], whose, item["name"]] = {
                    "kind": "property" if "ropert" in key else "method", "type": value.get("type"), "list": bool(value.get("collection")),
                    "promise": promise and {"type": promise.get("type"), "list": bool(promise.get("collection"))}, "mac": "os_macos" in systems and "os_linux" not in systems}
everywhere = {name for (_, _, name), e in table.items() if not e["mac"]}
out = {}
for (module, whose, name), e in sorted(table.items()):
    if e["mac"]:
        types = e["type"]
        e["type"] = [t["type"] for t in types] if isinstance(types, list) else types
        out.setdefault(module, {}).setdefault(whose, {})[name] = {k: v for k, v in e.items() if k != "mac" and v}
        if name not in everywhere:
            out[module][whose][name]["unique"] = True
to = Path(__file__).parent / "tables/mac-api.json"
to.write_text(json.dumps({"electron": versions, "names": out}, indent=1) + "\n")
print(f"{sum(len(n) for m in out.values() for n in m.values())} names in {len(out)} modules only exist on a Mac, from {len(versions)} versions")
