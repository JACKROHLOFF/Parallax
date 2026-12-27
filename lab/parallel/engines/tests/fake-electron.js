// Stands in for Electron's main program in the tests: the few parts that the shim and the test apps touch, with nothing that only a Mac has.
"use strict";
const { EventEmitter } = require("events"), Module = require("module"), path = require("path"), cp = require("child_process");
const app = Object.assign(new EventEmitter(), { paths: {}, isPackaged: path.basename(process.env.FAKE_EXEC) !== "electron", setAppPath(p) { this.at = p; }, getAppPath() { return this.at; }, setVersion(v) { this.v = v; }, getVersion() { return this.v; },
  setName(n) { this.n = n; }, getName() { return this.n; }, setDesktopName(n) { this.desktop = n; }, setPath(k, v) { this.paths[k] = v; }, getPath(k) { return this.paths[k]; }, setBadgeCount(n) { this.badge = n; return true; }, whenReady: async () => {} });
class BrowserWindow extends EventEmitter { static getAllWindows() { return []; } static getFocusedWindow() { return null; } setFullScreen(on) { this.full = on; } isFullScreen() { return !!this.full; } isMovable() { return "Linux's own"; } }
class Tray extends EventEmitter {}
const electron = { app, BrowserWindow, Tray, shell: { openPath: async (p) => p }, nativeTheme: { shouldUseDarkColors: true }, systemPreferences: new EventEmitter(), Menu: class Menu {}, nativeImage: { createEmpty: () => ({}) , createFromPath: (p) => ({ p }) }, autoUpdater: Object.assign(new EventEmitter(), { checkForUpdates() { throw new Error("no updates on Linux"); } }),
  utilityProcess: { fork: (file, args, options) => cp.spawn(process.argv0, [file, ...args], { ...options, stdio: ["ignore", "pipe", "inherit"] }) } };
const fork = cp.fork;  // as Electron's own fork does
cp.fork = (file, args, options) => fork(file, args, { ...options, env: { ...(options?.env ?? process.env), ELECTRON_RUN_AS_NODE: "1" } });
const load = Module._load;
Module._load = function (want, ...rest) { return want === "electron" ? electron : load.call(this, want, ...rest); };
Object.defineProperty(process, "execPath", { value: process.env.FAKE_EXEC, configurable: true });
Object.defineProperty(process, "resourcesPath", { value: path.join(path.dirname(process.env.FAKE_EXEC), "resources"), configurable: true, writable: false });
if (!process.env.ELECTRON_RUN_AS_NODE) process.argv.splice(0, 2, process.env.FAKE_EXEC);  // a fork inherits --require
