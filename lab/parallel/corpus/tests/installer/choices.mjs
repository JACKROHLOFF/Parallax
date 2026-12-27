// choices.mjs CHOICESCRIPT.MM: runs the JavaScript that Darling's installer gives to packages (its text is cut out of the C++ source) in Node, and asks it what the packages of the survey ask.
// The functions written in C++ (__run, __sysctl ...) are stand-ins here; the packages' own code is not in here, only code of ours that uses the same functions.
import { readFileSync } from "node:fs";
import vm from "node:vm";
const source = readFileSync(process.argv[2], "utf8");
const from = source.indexOf("std::string setup ="), body = source.slice(from, source.indexOf("std::string error;", from)).replace(/^\s*\/\/.*$/gm, "");
const values = { 'systemVersion("/")': '{"ProductVersion":"14.6.1","ProductBuildVersion":"23G93"}', "systemVersion(targetMountPoint)": '{"ProductVersion":"14.6.1"}', "quote(targetMountPoint)": '"/"', "environment()": '{"HOME":"/Users/me"}', "std::to_string((long long) availableKilobytes)": "1000000" };
let setup = "", rest = body.slice(body.indexOf("=") + 1);
while (rest.trim() && !rest.trim().startsWith(";")) {
  rest = rest.trim().replace(/^\+\s*/, "");
  if (rest[0] === '"') { const m = /^"((?:[^"\\]|\\.)*)"/.exec(rest); setup += JSON.parse('"' + m[1].replace(/\\'/g, "'") + '"'); rest = rest.slice(m[0].length); continue; }
  const name = Object.keys(values).find(k => rest.startsWith(k)); if (!name) throw new Error("unknown C++ in the setup: " + rest.slice(0, 60));
  setup += values[name]; rest = rest.slice(name.length);
}
const receipts = { "com.example.old": { id: "com.example.old", identifier: "com.example.old", version: "1.2" } };
const world = vm.createContext({ __fileExistsAtPath: p => p === "/Applications/Old.app", __plistJSON: p => p === "/x.plist" ? '{"A":1}' : undefined, __bundleJSON: p => p === "/Applications/Old.app" ? '{"CFBundleShortVersionString":"1.2"}' : undefined,
  __sysctl: n => ({ "hw.optional.arm64": 1, "hw.cputype": 16777228 })[n], __run: () => undefined, __log: () => undefined, __receiptJSON: id => receipts[id] && JSON.stringify(receipts[id]) });
vm.runInContext(setup, world);
let n = 0;
const is = (code, want) => { let got; try { got = vm.runInContext(code, world); } catch (e) { got = "throws " + e.message; } if (JSON.stringify(got) !== JSON.stringify(want)) { console.log(`WRONG ${code}: ${JSON.stringify(got)} instead of ${JSON.stringify(want)}`); process.exitCode = 1; } else n++; };
is("system.compareVersions(system.version.ProductVersion, '11.0') >= 0", true);
is("system.compareVersions(my.target.systemVersion.ProductVersion, '14.6.1')", 0);
is("system.version.ProductVersion.slice(0, 2)", "14");
is("system.files.fileExistsAtPath(my.target.mountpoint + 'Applications/Old.app')", true);
is("system.files.bundleAtPath('/Applications/Old.app').CFBundleShortVersionString", "1.2");
is("system.files.plistAtPath('/none')", null);
is("my.target.receiptForIdentifier('com.example.old') != null && my.target.receiptForIdentifier('com.example.old').version", "1.2");
is("my.target.receiptForIdentifier('com.example.none') == null", true);
is("(function () { my.result.title = system.localizedString('T'); my.result.message = system.localizedStringWithFormat('M', '1'); my.result.type = 'Fatal'; return my.result.type; })()", "Fatal");
is("system.sysctl('hw.optional.arm64') == 1", true);
is("system.applications.fromIdentifier('com.example').length", 0);
is("system.run('tool') === undefined", true);
if (!process.exitCode) console.log(`${n} questions of packages are answered`);
