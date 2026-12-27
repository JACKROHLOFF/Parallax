// node --expose-internals asks.mjs APP.asar|APP-FOLDER [--main FILE] [--names NATIVE,...] [--sites]: what an Electron app's main process asks of the system if it is told that it runs on
// "darwin" and if it is told "linux". Nothing of the app is run: its JavaScript is parsed (Node's own acorn), every question about the platform is answered for the
// one and the other system, branches that can't be reached then are left out, and what remains is counted: names of Electron that only a Mac has, Mac programs,
// places in ~/Library, native modules, "not supported on this system". Read by engine_swap.py; prints one JSON object.
import fs from "node:fs";
import path from "node:path";
import { builtinModules, createRequire } from "node:module";
import { Worker, isMainThread, workerData, parentPort } from "node:worker_threads";

if (isMainThread) {  // deep syntax trees of minified programs need a deep stack
  const w = new Worker(new URL(import.meta.url), { workerData: process.argv.slice(2), resourceLimits: { stackSizeMb: 200, maxOldGenerationSizeMb: 6000 } });
  w.on("message", (m) => console.log(m));
  w.on("error", (e) => { console.error(e.stack || e); process.exitCode = 1; });
} else {
  const acorn = createRequire(import.meta.url)("internal/deps/acorn/acorn/dist/acorn");
  const here = path.dirname(new URL(import.meta.url).pathname);
  const MAC = JSON.parse(fs.readFileSync(path.join(here, "tables/mac-api.json"), "utf8")).names;
  const each = new Set(["BaseWindow", "BrowserWindow", "Tray", "WebContents", "NativeImage", "Notification"].flatMap((m) => Object.entries(MAC[m]?.each ?? {}).filter(([, e]) => e.unique && e.kind === "method").map(([n]) => n)));
  const own = Object.fromEntries(["app", "systemPreferences", "Menu", "nativeTheme", "powerMonitor", "dialog", "nativeImage", "clipboard", "pushNotifications"].map((m) => [m, new Set(Object.keys(MAC[m]?.own ?? {}))]));
  const TOOLS = new Set("open osascript defaults sw_vers pbcopy pbpaste security launchctl mdfind mdls plutil ditto hdiutil codesign xattr ioreg system_profiler scutil dscl pmset caffeinate say afplay tccutil sips networksetup spctl qlmanage textutil airport softwareupdate installer lsregister csrutil diskutil screencapture xcrun xcode-select".split(" "));
  const args = workerData, target = args.find((a) => !a.startsWith("--")), given = args.includes("--main") ? args[args.indexOf("--main") + 1] : null;
  const called = args.includes("--names") ? args[args.indexOf("--names") + 1].split(",").filter(Boolean) : [];

  // The app's files, from an archive or a folder
  let files, read;
  if (fs.statSync(target).isDirectory()) {
    files = new Set(fs.readdirSync(target, { recursive: true }).map((f) => f.split(path.sep).join("/")));
    read = (f) => fs.readFileSync(path.join(target, f), "utf8");
  } else {
    const fd = fs.openSync(target), head = Buffer.alloc(16);
    fs.readSync(fd, head, 0, 16, 0);
    const text = Buffer.alloc(head.readUInt32LE(12)), base = 8 + head.readUInt32LE(4), entries = new Map();
    fs.readSync(fd, text, 0, text.length, 16);
    const walk = (at, node) => { for (const [n, e] of Object.entries(node.files)) e.files ? walk(at + n + "/", e) : entries.set(at + n, e); };
    walk("", JSON.parse(text));
    files = new Set(entries.keys());
    read = (f) => {
      const e = entries.get(f);
      if (e.link) return read(e.link);
      if (e.unpacked) return fs.readFileSync(`${target}.unpacked/${f}`, "utf8");
      const b = Buffer.alloc(e.size);
      fs.readSync(fd, b, 0, e.size, base + Number(e.offset));
      return b.toString("utf8");
    };
  }

  const json = (f) => { try { return JSON.parse(read(f)); } catch { return {}; } };
  const file = (p) => [p, p + ".js", p + ".cjs", p + ".mjs", p + ".json", p + ".node", p + "/index.js", p + "/index.cjs", p + "/index.mjs"].find((c) => files.has(c));
  const condition = (e) => typeof e === "string" ? e : Array.isArray(e) ? condition(e[0]) : e && condition(e.node ?? e.require ?? e.import ?? e.default);
  function resolve(from, want) {
    if (want.startsWith("node:") || builtinModules.includes(want) || want === "electron" || want.startsWith("electron/")) return null;
    if (want.startsWith(".")) {
      const p = path.posix.normalize(path.posix.join(path.posix.dirname(from), want)).replace(/\/$/, "");
      return file(p) ?? (files.has(p + "/package.json") ? file(path.posix.join(p, json(p + "/package.json").main ?? "index.js")) : undefined);
    }
    const parts = want.split("/"), name = parts.splice(0, want[0] === "@" ? 2 : 1).join("/"), rest = parts.join("/");
    for (let at = path.posix.dirname(from); ; at = path.posix.dirname(at)) {
      const folder = path.posix.join(at === "." ? "" : at, "node_modules", name);
      if (files.has(folder + "/package.json")) {
        const pack = json(folder + "/package.json"), key = rest ? "./" + rest : ".", x = pack.exports;
        const hit = condition(x && (typeof x === "string" || Array.isArray(x) ? (rest ? null : x) : key in x ? x[key] : !rest && !Object.keys(x)[0]?.startsWith(".") ? x : null));
        return file(path.posix.join(folder, hit ?? (rest || pack.main || "index.js"))) ?? file(folder + "/index");
      }
      if (at === "." || at === "/") return undefined;
    }
  }

  // Names and what they were set to
  class Scope {
    constructor(up, whole) { this.up = up; this.whole = whole; this.names = new Map(); }
    add(name, init) { this.names.set(name, this.names.has(name) ? { init: null } : { init }); }
    find(name) { for (let s = this; s; s = s.up) if (s.names.has(name)) return s.names.get(name); }
    function() { let s = this; while (!s.whole) s = s.up; return s; }
  }
  function names(p, add) {
    if (!p) return;
    if (p.type === "Identifier") add(p.name, p);
    else if (p.type === "ObjectPattern") for (const q of p.properties) names(q.value ?? q.argument, add);
    else if (p.type === "ArrayPattern") for (const q of p.elements) names(q, add);
    else if (p.type === "AssignmentPattern") names(p.left, add);
    else if (p.type === "RestElement") names(p.argument, add);
  }
  const isNode = (v) => v && typeof v.type === "string";
  function* children(n) { for (const k in n) { const v = n[k]; if (k === "scope") continue; if (Array.isArray(v)) { for (const x of v) if (isNode(x)) yield x; } else if (isNode(v)) yield v; } }
  const FUNCTION = /^(FunctionDeclaration|FunctionExpression|ArrowFunctionExpression)$/;

  function scopes(node, scope, exported) {
    if (FUNCTION.test(node.type)) {
      if (node.type === "FunctionDeclaration" && node.id) scope.add(node.id.name, node);
      scope = node.scope = new Scope(scope, true);
      for (const p of node.params) names(p, (n) => scope.add(n, null));
      for (const c of children(node)) if (c !== node.id) scopes(c, scope, exported);
      return;
    }
    if (/^(BlockStatement|For\w*Statement|SwitchStatement|CatchClause|Program)$/.test(node.type)) scope = node.scope = new Scope(scope, node.type === "Program");
    if (node.type === "CatchClause") names(node.param, (n) => scope.add(n, null));
    if (node.type === "VariableDeclaration") {
      const to = node.kind === "var" ? scope.function() : scope;
      for (const d of node.declarations) {
        if (d.id.type === "Identifier") to.add(d.id.name, d.init ?? null);
        else if (d.id.type === "ObjectPattern" && d.init) {
          for (const q of d.id.properties) if (q.type === "Property" && q.value.type === "Identifier" && q.key.type === "Identifier") to.add(q.value.name, { type: "MemberExpression", object: d.init, property: q.key, computed: false, made: true });
          else names(q.value ?? q.argument, (n) => to.add(n, null));
        } else names(d.id, (n) => to.add(n, null));
      }
    }
    if (node.type === "ClassDeclaration" && node.id) scope.add(node.id.name, null);
    if (node.type === "ImportDeclaration") for (const s of node.specifiers) scope.add(s.local.name, { type: "Import", from: node.source.value, name: s.type === "ImportSpecifier" ? s.imported.name ?? s.imported.value : "*" });
    if (node.type === "AssignmentExpression") {
      names(node.left, (n) => { const f = scope.find(n); if (f) f.init = f.init === null && node.operator === "=" && !f.set ? node.right : undefined, f.set = true; });
      if (node.left.type === "MemberExpression" && node.left.property.type === "Identifier" && /^(exports|t|e)$/.test(node.left.object.name ?? "")) exported.push([node.left.property.name, node.right, scope]);
    }
    if (node.type === "UpdateExpression" && node.argument.type === "Identifier") { const f = scope.find(node.argument.name); if (f) f.init = undefined; }
    // what a bundler writes for "export": {name: () => value}
    if (node.type === "Property" && node.key.type === "Identifier" && node.value.type === "ArrowFunctionExpression" && !node.value.params.length && node.value.expression && node.value.body.type === "Identifier") exported.push([node.key.name, node.value.body, scope]);
    for (const c of children(node)) scopes(c, scope, exported);
  }

  const MODULE = (n, scope, deep = 0) => {  // the module an expression stands for: "electron", "os"...
    if (!n || deep > 6) return null;
    if (n.type === "Import") return n.name === "*" || n.name === "default" ? n.from : `${n.from}.${n.name}`;
    if (n.type === "CallExpression") {
      const a = n.arguments[0];
      if (n.callee.type === "Identifier" && /require/i.test(n.callee.name) && typeof a?.value === "string") return a.value;
      return a ? MODULE(a, scope, deep + 1) : null;  // __toESM(require("os")), interop helpers
    }
    if (n.type === "AwaitExpression") return MODULE(n.argument, scope, deep + 1);
    if (n.type === "ImportExpression") return n.source.value ?? null;
    if (n.type === "Identifier") { const f = scope.find(n.name); return f?.init ? MODULE(f.init, scope, deep + 1) : null; }
    if (n.type === "MemberExpression" && !n.computed) { const m = MODULE(n.object, scope, deep + 1); return !m ? null : n.property.name === "default" ? m : `${m}.${n.property.name}`; }
    if (n.type === "SequenceExpression") return MODULE(n.expressions.at(-1), scope, deep + 1);
    return null;
  };
  const NAMES = [[/^_?is_?(mac|macos|osx|darwin|macintosh)$/i, "darwin"], [/^_?is_?linux$/i, "linux"], [/^_?is_?(win|win32|windows)$/i, "win32"]];

  function look(code, name, P, out) {
    let tree;
    const options = { ecmaVersion: "latest", allowHashBang: true, allowReturnOutsideFunction: true, allowAwaitOutsideFunction: true, allowImportExportEverywhere: true, locations: false };
    try { tree = acorn.parse(code, { ...options, sourceType: "module" }); } catch { try { tree = acorn.parse(code, { ...options, sourceType: "script" }); } catch (e) { out.unread.push(`${name}: ${e.message}`); return; } }
    const exported = [], table = new Map();
    scopes(tree, null, exported);
    for (const [k, v, s] of exported) table.set(k, table.has(k) ? null : [v, s]);

    // The value an expression has on system P, undefined if that can't be said. asked: set if the platform had a part in it
    function value(n, scope, note, deep = 0) {
      if (!n || deep > 40) return undefined;
      switch (n.type) {
        case "Literal": return n.regex ? undefined : n.value;
        case "TemplateLiteral": { const v = n.expressions.map((e) => value(e, scope, note, deep + 1)); return v.some((x) => x === undefined) ? undefined : n.quasis.map((q, i) => q.value.cooked + (v[i] ?? "")).join(""); }
        case "Identifier": {
          if (n.name === "undefined") return undefined;
          const f = scope.find(n.name);
          return f?.init && !FUNCTION.test(f.init.type) ? value(f.init, scope, note, deep + 1) : undefined;
        }
        case "Import": return n.name === "platform" && /^(node:)?process$/.test(n.from) ? (note.asked = true, P) : undefined;
        case "MemberExpression": {
          const key = n.computed ? value(n.property, scope, note, deep + 1) : n.property.name;
          if (key === "platform" && ((n.object.type === "Identifier" && n.object.name === "process") || (n.object.type === "MemberExpression" && n.object.property.name === "process") || /^(node:)?process$/.test(MODULE(n.object, scope) ?? ""))) { note.asked = true; return P; }
          if (n.object.type === "ObjectExpression" && key !== undefined) { const p = n.object.properties.find((q) => q.key && (q.key.name ?? q.key.value) === key); return p ? value(p.value, scope, note, deep + 1) : undefined; }
          for (const [r, s] of NAMES) if (typeof key === "string" && r.test(key)) { note.asked = true; return P === s; }
          if (n.object.type === "Identifier" && n.object.name === "is" && /^(macos|linux|windows)$/.test(key)) { note.asked = true; return P === { macos: "darwin", linux: "linux", windows: "win32" }[key]; }
          const e = !n.computed && table.get(key);
          return e ? value(e[0], e[1], note, deep + 1) : undefined;
        }
        case "CallExpression": {
          const m = MODULE(n.callee, scope);
          if (/^(node:)?os\.platform$/.test(m ?? "")) { note.asked = true; return P; }
          if (/^(node:)?os\.type$/.test(m ?? "")) { note.asked = true; return { darwin: "Darwin", linux: "Linux", win32: "Windows_NT" }[P]; }
          if (n.callee.type === "MemberExpression" && !n.callee.computed) {
            const k = n.callee.property.name;
            if (k === "includes" && n.callee.object.type === "ArrayExpression") { const a = n.callee.object.elements.map((e) => value(e, scope, note, deep + 1)), v = value(n.arguments[0], scope, note, deep + 1); return v === undefined || a.some((x) => x === undefined) ? undefined : a.includes(v); }
            for (const [r, s] of NAMES) if (r.test(k) && !n.arguments.length) { note.asked = true; return P === s; }
            if (["startsWith", "toLowerCase", "includes"].includes(k)) { const o = value(n.callee.object, scope, note, deep + 1), a = n.arguments.map((x) => value(x, scope, note, deep + 1)); return typeof o === "string" && !a.some((x) => typeof x !== "string") ? o[k](...a) : undefined; }
          }
          if (n.callee.type === "Identifier") for (const [r, s] of NAMES) if (r.test(n.callee.name) && !n.arguments.length) { note.asked = true; return P === s; }
          return undefined;
        }
        case "UnaryExpression": { const v = value(n.argument, scope, note, deep + 1); return n.operator === "!" ? (v === undefined ? undefined : !v) : n.operator === "void" ? undefined : undefined; }
        case "LogicalExpression": {
          const a = value(n.left, scope, note, deep + 1);
          if (n.operator === "&&") { if (a !== undefined && !a) return a; const b = value(n.right, scope, note, deep + 1); return b !== undefined && !b ? b : a === undefined ? undefined : b; }
          if (n.operator === "||") { if (a) return a; const b = value(n.right, scope, note, deep + 1); return b ? b : a === undefined ? undefined : b; }
          return a;
        }
        case "ConditionalExpression": { const t = value(n.test, scope, note, deep + 1); return t === undefined ? undefined : value(t ? n.consequent : n.alternate, scope, note, deep + 1); }
        case "BinaryExpression": {
          const a = value(n.left, scope, note, deep + 1), b = value(n.right, scope, note, deep + 1);
          if (a === undefined || b === undefined) return undefined;
          return n.operator === "===" || n.operator === "==" ? a === b : n.operator === "!==" || n.operator === "!=" ? a !== b : n.operator === "+" ? a + b : undefined;
        }
        case "SequenceExpression": return value(n.expressions.at(-1), scope, note, deep + 1);
        case "ParenthesizedExpression": return value(n.expression, scope, note, deep + 1);
      }
      return undefined;
    }
    const ends = (n) => !n ? false : /^(Return|Throw|Continue|Break)Statement$/.test(n.type) || (n.type === "BlockStatement" && n.body.some(ends)) || (n.type === "IfStatement" && n.alternate && ends(n.consequent) && ends(n.alternate));
    const how = (at) => at.guard ? 2 : at.inside ? 1 : 0;
    const ask = (kind, what, at) => out.asks.push([kind, what, how(at), at.part ?? name, `${name}:${at.pos}`]);
    // A part: a file, a module inside a bundle ("#id"), or a function with a name. An edge says that one part runs another when it runs itself, or may do so.
    const edge = (to, at) => out.edges.push([at.part ?? name, to, how(at)]);
    const part = (f) => f.part ??= `${name}@${out.parts++}`;

    // a function with a name, or what a bundler wraps around a module: var f = wrap((exports, module) => ...), var f = wrap({"file.js"(exports, module) {...}})
    const FN = (n) => !n ? null : FUNCTION.test(n.type) ? n : n.type === "CallExpression" && n.arguments.length ? FN(n.arguments[0]) ?? null
      : n.type === "ObjectExpression" && n.properties.length === 1 && n.properties[0].type === "Property" && FUNCTION.test(n.properties[0].value.type) ? n.properties[0].value : null;
    const INLINE = /^(then|finally|forEach|map|filter|some|every|find|flatMap|reduce|whenReady)$/;
    const packed = (n) => n.type === "ObjectExpression" && n.properties.length > 0 && n.properties.every((p) => p.type === "Property" && FUNCTION.test(p.value.type) && p.value.params.length <= 3 && (p.key.type === "Literal" || /^\d+$/.test(p.key.name ?? "")));

    function walk(n, scope, at) {
      if (n.scope) scope = n.scope;
      const go = (c, a = at) => c && walk(c, scope, a);
      const look1 = (c) => go(c, c.type === "MemberExpression" ? { ...at, test: true } : at);  // "if (app.dock)" only looks
      switch (n.type) {
        case "IfStatement": case "ConditionalExpression": {
          const note = {}, t = value(n.test, scope, note);
          if (t !== undefined && note.asked) { out.answered++; go(n.test); return t ? go(n.consequent) : go(n.alternate); }
          look1(n.test);
          const g = guards(n.test);
          go(n.consequent, g ? { ...at, guard: true } : at); go(n.alternate); return;
        }
        case "LogicalExpression": {
          const note = {}, t = value(n.left, scope, note);
          look1(n.left);
          if (t !== undefined && note.asked && (n.operator === "&&" ? !t : n.operator === "||" ? t : true)) { out.answered++; return; }
          return go(n.right, n.operator === "&&" && guards(n.left) ? { ...at, guard: true } : at);
        }
        case "SwitchStatement": {
          const note = {}, t = value(n.discriminant, scope, note);
          if (t === undefined || !note.asked) break;
          out.answered++;
          let i = n.cases.findIndex((c) => c.test && value(c.test, scope, {}) === t);
          if (i < 0) i = n.cases.findIndex((c) => !c.test);
          for (; i >= 0 && i < n.cases.length; i++) { for (const s of n.cases[i].consequent) go(s); if (n.cases[i].consequent.some(ends)) return; }
          return;
        }
        case "Program": case "BlockStatement": case "StaticBlock":
          for (const s of n.body) {
            go(s);
            if (s.type === "IfStatement") { const note = {}, t = value(s.test, scope, note); if (t !== undefined && note.asked && ends(t ? s.consequent : s.alternate)) { for (const f of n.body.slice(n.body.indexOf(s) + 1)) if (f.type === "FunctionDeclaration") go(f); return; } }
          }
          return;
        case "TryStatement": go(n.block, n.handler ? { ...at, guard: true } : at); go(n.handler); go(n.finalizer); return;
        case "MemberExpression": {
          const key = n.property.name;
          if (n.object.type === "ObjectExpression" && n.computed) { const note = {}, k = value(n.property, scope, note); if (k !== undefined && note.asked) { out.answered++; const p = n.object.properties.find((q) => q.key && (q.key.name ?? q.key.value) === k); if (p) go(p.value); return; } }
          if (!n.computed && key) {
            const m = MODULE(n.object, scope), base = m?.startsWith("electron.") ? m.slice(9) : n.object.type === "Identifier" || n.object.type === "MemberExpression" ? n.object.name ?? n.object.property.name : null;
            for (const o in own) if (base === o && own[o].has(key)) ask("electron", `${o}.${key}`, { ...at, pos: n.start, guard: at.guard || at.test || (at.chain && key === "dock") });
          }
          break;
        }
        case "ChainExpression": return go(n.expression, { ...at, chain: true });
        case "UnaryExpression": if (n.operator === "typeof" || n.operator === "!") { return go(n.argument, { ...at, test: true }); } break;
        case "ObjectExpression":
          if (!packed(n)) break;
          for (const p of n.properties) { const id = `#${p.key.value ?? p.key.name}`; ids.add(id); walk(p.value.body, p.value.scope, { part: id }); }
          return;
        case "VariableDeclarator": {
          const f = n.id.type === "Identifier" && scope.find(n.id.name)?.init === n.init ? FN(n.init) : null;
          if (!f) break;
          if (n.init !== f && n.init.type === "CallExpression") { walk(n.init.callee, scope, at); for (const a of n.init.arguments.slice(1)) walk(a, scope, at); }
          return inner(f, { part: part(f) });
        }
        case "FunctionDeclaration": return inner(n, { part: part(n) });
        case "CallExpression": case "NewExpression": {
          if (n.callee.type === "Identifier") { const f = scope.find(n.callee.name), g = f?.init && FN(f.init); if (g) edge(part(g), at); }
          if (n.arguments[0]?.type === "Literal" && n.arguments.length <= 2 && /^(string|number)$/.test(typeof n.arguments[0].value) && n.callee.type === "Identifier") edge(`#${n.arguments[0].value}`, at);
          if (n.callee.type === "MemberExpression" && n.callee.property.name === "bind" && n.arguments[1]?.type === "Literal") edge(`#${n.arguments[1].value}`, { ...at, inside: true });
          const inline = n.callee.type === "MemberExpression" ? INLINE.test(n.callee.property.name) || (/^(on|once)$/.test(n.callee.property.name) && n.arguments[0]?.value === "ready") : n.type === "NewExpression" && n.callee.name === "Promise";
          if (inline) for (const a of n.arguments) if (FUNCTION.test(a.type)) a.inline = true;
          const c = n.callee, called = c.type === "Identifier" ? c.name : c.property?.name, first = n.arguments[0];
          if (c.type === "MemberExpression" && each.has(called) && !n.optional) ask("electron", `win.${called}`, { ...at, pos: n.start });
          if (called && /^(require|__require\d*|import)$/.test(called) && typeof first?.value === "string") wanted(first.value, at, n);
          else if (c.type === "Identifier" && /require/i.test(called) && typeof first?.value === "string") wanted(first.value, at, n);
          if (/^(exec|execFile|execSync|execFileSync|spawn|spawnSync|execa|execaSync|run|runCommand|spawnAsync|execAsync|\$)\w*$/.test(called ?? "") && first) {
            const v = value(first, scope, {});
            const word = typeof v === "string" ? v.trim().split(/\s+/)[0].replace(/^["']|["']$/g, "") : null;
            if (word && (word.endsWith(".exe") || /^(cmd|powershell|reg|wmic|tasklist|taskkill)$/.test(word))) ask("windows", word.split(/[\\/]/).at(-1), { ...at, pos: n.start });
            else if (word && TOOLS.has(word.split("/").at(-1)) && (word.includes("/") ? /^\/(usr|bin|sbin|System)/.test(word) : true)) ask("command", word.split("/").at(-1), { ...at, pos: n.start });
          }
          if ((c.type === "FunctionExpression" || c.type === "ArrowFunctionExpression") && !c.async) { for (const a of n.arguments) go(a); inner(c, at); return; }
          break;
        }
        case "ImportDeclaration": wanted(n.source.value, at, n); return;
        case "ExportNamedDeclaration": case "ExportAllDeclaration": if (n.source) wanted(n.source.value, at, n); break;
        case "ImportExpression": if (typeof n.source.value === "string") wanted(n.source.value, at, n); break;
        case "ThrowStatement": case "ReturnStatement": break;
        case "Literal": literal(n.value, n, at); return;
        case "TemplateElement": literal(n.value.cooked, n, at); return;
      }
      if (FUNCTION.test(n.type)) return inner(n, n.inline ? at : { ...at, inside: true, guard: false, test: false, chain: false });
      const next = n.type === "MemberExpression" || n.type === "CallExpression" ? (at.test ? { ...at, test: false } : at) : at.test || at.chain ? { ...at, test: false, chain: false } : at;
      for (const c of children(n)) walk(c, scope, next);
    }
    function inner(f, at) { for (const p of f.params) walk(p, f.scope, at); walk(f.body, f.scope, at); }
    const guards = (t) => { let hit = false; const s = (x) => { if (hit) return; if (x.type === "MemberExpression" && (x.property.name === "dock" || each.has(x.property.name) || Object.values(own).some((o) => o.has(x.property.name)))) hit = true; else for (const c of children(x)) s(c); }; s(t); return hit; };
    function literal(v, n, at) {
      if (typeof v !== "string" || v.length > 300) return;
      if (/^[\w@./-]+\.[cm]?js$/.test(v)) { const f = path.posix.normalize(path.posix.join(path.posix.dirname(name), v)); if (files.has(f)) queue.push(f); }  // workers, preloads
      const m = v.match(/^\/(?:usr\/(?:s?bin|libexec)|s?bin)\/([\w-]+)$/);
      if (m && TOOLS.has(m[1])) ask("command", m[1], { ...at, pos: n.start });
      else if (/^(~?\/)?Library(\/|$)/.test(v) && !/^\/?Library\/?$/.test(v) || /^\/(Applications|System\/Library|Volumes)\b/.test(v) || v === "Library") ask("place", v.split("/").filter(Boolean).slice(0, 3).join("/"), { ...at, pos: n.start });
      else if (/^\/(proc|sys\/class|etc\/(os-release|machine-id|lsb-release))|^xdg-|^\.?AppImage$|gsettings|\.desktop$/.test(v) && !v.startsWith("application/")) ask("linux", v.slice(0, 40), { ...at, pos: n.start });
      else if (/(unsupported|not supported|only (available|supported|works))[^.]{0,30}(platform|os\b|operating system|linux|mac|system)/i.test(v)) ask("refuses", v.slice(0, 80), { ...at, pos: n.start });
    }
    function wanted(want, at, n) {
      const to = resolve(name, want);
      if (to === null) return;  // Node's and Electron's own
      const plain = want.startsWith(".") ? null : want.split("/").slice(0, want[0] === "@" ? 2 : 1).join("/");
      out.wants.push([at.part ?? name, want, plain, how(at), to]);
      if (to) edge(to, at);
      if (to && /\.(c|m)?js$/.test(to)) queue.push(to);
    }
    const ids = new Set();
    walk(tree, tree.scope, {});
  }

  let main = given ?? json("package.json").main ?? "index.js";
  main = file(path.posix.normalize(main)) ?? main;
  let queue;
  const answer = { main };
  for (const P of ["darwin", "linux"]) {
    const out = { asks: [], wants: [], edges: [], unread: [], answered: 0, parts: 0 }, seen = new Set();
    queue = [main];
    let bytes = 0;
    while (queue.length) {
      const f = queue.pop();
      if (seen.has(f) || !files.has(f)) continue;
      seen.add(f);
      const code = read(f);
      bytes += code.length;
      look(code, f, P, out);
    }
    // Windows, workers and other programs of the app aren't reached from the main file. Those that name a native module are read too; they run when something asks for them.
    const rest = [];
    if (called.length) for (const f of files) if (!seen.has(f) && /\.[cm]?js$/.test(f) && !/(^|\/)node_modules\//.test(f)) {
      let code; try { code = read(f); } catch { continue; }
      if (called.some((n) => code.includes(n))) { rest.push(f); look(code, f, P, out); }
    }
    queue = [];
    // How surely a part runs: 0 at every start, 1 when something calls for it, 2 only where the app looked first or catches the failure
    const level = new Map([[main, 0], ...rest.map((f) => [f, 1])]), next = new Map(), todo = [main, ...rest], WORDS = ["start", "called", "guarded"];
    for (const [from, to, how] of out.edges) (next.get(from) ?? next.set(from, []).get(from)).push([to, how]);
    while (todo.length) { const p = todo.pop(); for (const [to, how] of next.get(p) ?? []) { const l = Math.max(level.get(p), how); if (l < (level.get(to) ?? 9)) { level.set(to, l); todo.push(to); } } }
    const at = (part, how) => WORDS[Math.max(how, level.get(part) ?? 1)];
    const asks = {}, first = {}, sites = {};
    for (const [kind, what, how, part, place] of out.asks) { const w = at(part, how), e = (asks[kind] ??= {})[what] ??= {}; e[w] = (e[w] ?? 0) + 1; if (args.includes("--sites")) (sites[`${kind} ${what} ${w}`] ??= []).push(place); }
    for (const [part, want, plain, how, to] of out.wants) if (plain || /\.node$/.test(want)) { const k = plain ?? want, w = at(part, how); if (!(k in first) || WORDS.indexOf(w) < WORDS.indexOf(first[k].how)) first[k] = { how: w, from: part, found: to !== undefined && to !== null }; }
    answer[P] = { files: seen.size, others: rest.length, bytes, questions: out.answered, asks, packages: first, unread: out.unread, ...(args.includes("--sites") ? { sites } : {}) };
  }
  parentPort.postMessage(JSON.stringify(answer));
}
