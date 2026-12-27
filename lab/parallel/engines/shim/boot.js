// The first program of every engine (resources/app of an Electron for Linux). It reads the app's record, which launch.py wrote, fills the gaps between Electron on a
// Mac and on Linux, and then does what Electron itself does for the app's own package: name, version, paths, main file. The app is told the truth: it runs on Linux.
"use strict";
const fs = require("fs"), path = require("path"), Module = require("module"), url = require("url");

function start() {
  const record = JSON.parse(fs.readFileSync(process.env.MAC_APP_RECORD, "utf8"));
  const electron = require("electron"), { app } = electron;
  const pack = JSON.parse(fs.readFileSync(path.join(record.code, "package.json"), "utf8"));

  // Where things are. Resources is the app's own, as on a Mac; Electron's stay beside the engine.
  Object.defineProperty(process, "resourcesPath", { value: record.resources, configurable: true, enumerable: true, writable: true });
  app.setAppPath(record.code);
  if (pack.version) app.setVersion ? app.setVersion(pack.version) : app._setDefaultVersion?.(pack.version);
  const name = pack.productName ?? pack.name;
  if (name) app.setName ? app.setName(name) : (app.name = name);
  app.setDesktopName?.(`${record.window}.desktop`);
  fs.mkdirSync(path.join(record.data, name ?? record.id), { recursive: true });
  app.setPath("appData", record.data);
  app.setPath("userData", path.join(record.data, name ?? record.id));
  try { app.setPath("logs", path.join(record.data, "Logs", name ?? record.id)); } catch { /* not in old versions */ }

  require("./system.js").install(record);
  require("./electron.js").install(electron, record);
  if (pack.v8Flags) require("v8").setFlagsFromString(pack.v8Flags);

  const main = Module._resolveFilename(path.resolve(record.code, pack.main || "index.js"), null, true);
  let folder = path.dirname(main), kind = null;  // the nearest package.json says which kind of module a .js file is
  while (kind === null) {
    const near = path.join(folder, "package.json");
    if (fs.existsSync(near)) kind = JSON.parse(fs.readFileSync(near, "utf8")).type ?? "commonjs";
    else if (path.dirname(folder) === folder) kind = "commonjs";
    folder = path.dirname(folder);
  }
  if (main.endsWith(".mjs") || (kind === "module" && !main.endsWith(".cjs"))) return import(url.pathToFileURL(main).toString());
  return Module._load(main, Module, true);
}

module.exports = { start };
if (!globalThis.macAppEngineModule) start();
