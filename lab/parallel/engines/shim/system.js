// Files and programs. In the app's main program, in its helpers, workers and windows:
//  - a native module of the app is a Mac library; where a Linux build of the same module and version lies in the overlay, that one is loaded
//  - a program of the app is a Mac program; a well-known one is taken from the system if it is installed, any other one is run by Darling, with the same arguments and pipes
//  - macOS's own small tools (/usr/bin/open...) are answered by bin/
"use strict";
const fs = require("fs"), path = require("path"), Module = require("module"), cp = require("child_process");
const MAC = new Set(["cffaedfe", "cafebabe", "cafebabf"]), HOST = "/Volumes/SystemRoot";
let record = null;

const inside = (file) => path.isAbsolute(file) && file.startsWith(record.app + "/");
const solid = (file) => { const p = file.replace(/\.asar(?=\/)/, ".asar.unpacked"); return fs.existsSync(p) ? p : file; };
const mac = (file) => { try { const f = fs.openSync(file, "r"), b = Buffer.alloc(4); try { fs.readSync(f, b, 0, 4, 0); } finally { fs.closeSync(f); } return MAC.has(b.toString("hex")); } catch { return false; } };
const tool = (file) => { const m = /^\/(?:usr\/)?s?bin\/([\w-]+)$/.exec(file); return m && !fs.existsSync(file) && fs.existsSync(path.join(__dirname, "bin", m[1])) ? path.join(__dirname, "bin", m[1]) : null; };

// A program and its arguments as they can run here
function program(file, args, cwd) {
  if (typeof file !== "string") return [file, args];
  const own = tool(file);
  if (own) return [own, args];
  const at = path.isAbsolute(file) ? file : path.resolve(cwd ?? process.cwd(), file);
  if (!file.includes("/") || !inside(at)) return [file, args];
  const real = solid(at), known = record.programs[path.relative(record.app + "/Contents", real)];
  if (known && (process.env.PATH ?? "").split(":").some((d) => d && fs.existsSync(path.join(d, known)))) return [known, args];
  if (!mac(real)) return [file, args];
  const guest = (p) => HOST + p;
  return [record.darling, ["shell", "/bin/bash", "-c", 'cd "$1" && shift && exec "$@"', "engine", guest(path.resolve(cwd ?? process.cwd())), guest(real), ...args.map((a) => typeof a === "string" && path.isAbsolute(a) && fs.existsSync(a) ? guest(a) : a)]];
}
// The same for a line of shell: only macOS's tools with their full address
const line = (text) => text.replace(/(^|[\s;&|(`"'])(\/(?:usr\/)?s?bin\/[\w-]+)(?=$|[\s;&|)`"'])/g, (all, before, file) => tool(file) ? before + tool(file) : all);

function programs() {
  const spawn = cp.ChildProcess.prototype.spawn;
  cp.ChildProcess.prototype.spawn = function (options) {  // spawn, exec, execFile and fork all come through here
    const args = options.args ?? [], node = options.file === process.execPath && (options.envPairs ?? []).some((e) => /^ELECTRON_RUN_AS_NODE=./.test(e));
    if (node) options.args = [args[0], "--require", __filename, ...args.slice(1)];
    else if (/^\/bin\/(ba|z)?sh$/.test(options.file) && args[1] === "-c") {
      options.args = [args[0], "-c", line(args[2]), ...args.slice(3)];
      if (options.file === "/bin/zsh" && !fs.existsSync(options.file)) options.file = "/bin/sh";
    } else {
      const [file, rest] = program(options.file, args.slice(1), options.cwd);
      if (file !== options.file) { options.file = file; options.args = [args[0] && file === record.darling ? file : args[0], ...rest]; }
    }
    return spawn.call(this, options);
  };
  for (const name of ["spawnSync", "execFileSync"]) {
    const old = cp[name];
    cp[name] = (file, args, options) => {
      if (!Array.isArray(args)) { options = args; args = []; }
      const [f, a] = program(file, args, options?.cwd);
      return old(f, a, options);
    };
  }
  const execSync = cp.execSync;
  cp.execSync = (command, options) => execSync(line(command), options);
  Module.syncBuiltinESMExports?.();
}

function modules() {
  const over = path.join(record.overlay, "node_modules"), has = new Map();
  const there = (name) => has.get(name) ?? has.set(name, fs.existsSync(path.join(over, name, "package.json"))).get(name);
  const nameOf = (want) => want.split("/").slice(0, want[0] === "@" ? 2 : 1).join("/");
  // node_modules/NAME/REST inside the app, if the overlay has NAME
  const twin = (file) => { const m = inside(file) && /^.*\/node_modules(?:\.asar(?:\.unpacked)?)?\/((?:@[^/]+\/)?[^/]+)(?:\/(.*))?$/.exec(file); if (!m || !there(m[1])) return null; const p = path.join(over, m[1], m[2] ?? ""); return fs.existsSync(p) ? p : null; };

  const resolve = Module._resolveFilename;
  Module._resolveFilename = function (want, parent, main, options) {
    if (typeof want === "string" && !Module.isBuiltin?.(want) && want !== "electron") {
      if (path.isAbsolute(want)) { const t = twin(want); if (t) return resolve.call(this, t, parent, main, options); }
      else if (want[0] !== "." && there(nameOf(want))) return resolve.call(this, want, { id: over, filename: path.join(over, "x.js"), paths: [over] }, main);
      else if (want[0] !== "." && parent?.filename?.startsWith(over)) try { return resolve.call(this, want, parent, main, options); } catch (e) { return resolve.call(this, want, { id: record.code, filename: path.join(record.code, "x.js"), paths: Module._nodeModulePaths(record.code) }, main); }
    }
    return resolve.call(this, want, parent, main, options);
  };
  Module.registerHooks?.({ resolve(want, context, next) {  // import, in versions of Node that let us
    if (/^[@\w]/.test(want) && !want.includes(":") && !Module.isBuiltin(want) && there(nameOf(want)) && !context.parentURL?.includes(over)) return next(want, { ...context, parentURL: require("url").pathToFileURL(path.join(over, "x.js")).href });
    return next(want, context);
  } });

  const open = process.dlopen;
  process.dlopen = function (module, file, ...rest) {
    const real = path.toNamespacedPath(file);
    const other = inside(real) && (twin(real) ?? record.files[path.basename(real)]);
    if (!other && inside(real) && mac(solid(real))) { const e = new Error(`${path.basename(real)}: a part made for macOS only`); e.code = "ERR_DLOPEN_FAILED"; throw e; }
    return open.call(this, module, other || file, ...rest);
  };
}

function install(r) {
  if (record) return;
  record = r;
  if (record.programPath && !(process.env.PATH ?? "").includes(path.join(__dirname, "bin"))) process.env.PATH = `${process.env.PATH ?? "/usr/bin:/bin"}:${path.join(__dirname, "bin")}`;
  programs();
  modules();
  const threads = require("worker_threads"), Old = threads.Worker;  // a worker has a module system of its own
  threads.Worker = class Worker extends Old { constructor(file, options = {}) { super(file, { ...options, execArgv: ["--require", __filename, ...(options.execArgv ?? [])] }); } };
  Module.syncBuiltinESMExports?.();
}
module.exports = { install, program: (...a) => program(...a), line };
if (process.env.MAC_APP_RECORD && !process.env.MAC_APP_MAIN && require.main !== module && (process.env.ELECTRON_RUN_AS_NODE || !require("worker_threads").isMainThread)) install(JSON.parse(fs.readFileSync(process.env.MAC_APP_RECORD, "utf8")));
