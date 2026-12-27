// What Electron offers only on a Mac, for apps that call it without looking first. Names and kinds come from mac-api.json, which mac_api.py makes from Electron's own
// description; only where an empty answer would be a wrong one is the answer written here. Nothing that Linux has is replaced, except Mac updates.
"use strict";
const fs = require("fs"), path = require("path");

const plain = (type, list) => {
  if (list) return [];
  const t = Array.isArray(type) ? type[0] : type;
  return { boolean: false, Boolean: false, string: "", String: "", Integer: 0, Double: 0, Float: 0, Number: 0, number: 0, Buffer: Buffer.alloc(0) }[t] ?? (t === "void" || !t || /^[A-Z]/.test(t) ? undefined : t === "Object" || t === "Record" ? {} : undefined);
};
const answer = (e) => e.promise ? async () => plain(e.promise.type, e.promise.list) : () => plain(e.type, e.list);

function fill(target, names, answers = {}) {
  let made = 0;
  if (!target) return made;
  for (const [name, e] of Object.entries(names)) {
    if (!/^[\w$]+$/.test(name) || name in target) continue;
    if (e.kind === "method") Object.defineProperty(target, name, { value: answers[name] ?? answer(e), writable: true, configurable: true });
    else { const own = answers[name], kept = new WeakMap(); Object.defineProperty(target, name, { get() { return kept.has(this) ? kept.get(this) : own !== undefined ? own : plain(e.type, e.list); }, set(v) { kept.set(this, v); }, configurable: true }); }
    made++;
  }
  return made;
}

function install(electron, record) {
  const names = JSON.parse(fs.readFileSync(path.join(__dirname, "mac-api.json"), "utf8")).names;
  const own = (m) => names[m]?.own ?? {}, each = (m) => names[m]?.each ?? {};
  const { app, shell, nativeTheme } = electron;
  let made = 0, number = 0;

  // The Dock: our Linux desktop's shows numbers and asks for attention through the same calls that Linux apps use
  const front = () => electron.BrowserWindow.getAllWindows()[0];
  const dock = fill.bind(null), icon = {};
  dock(icon, each("Dock"), {
    bounce: () => { front()?.flashFrame?.(true); return ++number; }, cancelBounce: () => front()?.flashFrame?.(false),
    setBadge(text) { this.text = String(text ?? ""); app.setBadgeCount?.(/^\d+$/.test(this.text) ? Number(this.text) : 0); }, getBadge() { return this.text ?? ""; },
    show: async () => {}, isVisible: () => true, setMenu(m) { this.menu = m; }, getMenu() { return this.menu ?? null; },
  });

  // What an app keeps in macOS's defaults, beside its other data
  const store = path.join(record.data, "defaults.json");
  let defaults; const registered = {};
  const all = () => defaults ??= (() => { try { return JSON.parse(fs.readFileSync(store, "utf8")); } catch { return {}; } })();
  const keep = () => fs.writeFileSync(store, JSON.stringify(all()));
  const dark = () => nativeTheme?.shouldUseDarkColors ? "dark" : "light";
  const empty = { string: "", boolean: false, integer: 0, float: 0, double: 0, url: "", array: [], dictionary: {} };

  made += fill(app, own("app"), { dock: icon, isInApplicationsFolder: () => true, moveToApplicationsFolder: () => true, isActive: () => !!electron.BrowserWindow.getFocusedWindow?.(), isHidden: () => false,
    getBadgeCount: () => 0, getLoginItemSettings: () => ({ openAtLogin: false, openAsHidden: false, wasOpenedAtLogin: false, wasOpenedAsHidden: false, restoreState: false, status: "not-registered", executableWillLaunchAtLogin: false, launchItems: [] }) });
  made += fill(electron.systemPreferences, own("systemPreferences"), {
    // Linux asks nobody for these, so an app that goes on only after "granted" may go on
    getMediaAccessStatus: () => "granted", askForMediaAccess: async () => true, isTrustedAccessibilityClient: () => true,
    getUserDefault: (key, type) => all()[key] ?? registered[key] ?? (key === "AppleInterfaceStyle" && dark() === "dark" ? "Dark" : empty[type]),
    setUserDefault: (key, type, value) => { all()[key] = value; keep(); }, removeUserDefault: (key) => { delete all()[key]; keep(); }, registerDefaults: (d) => void Object.assign(registered, d),
    getEffectiveAppearance: dark, effectiveAppearance: undefined, isDarkMode: () => dark() === "dark", getAppLevelAppearance: () => null, canPromptTouchID: () => false,
    promptTouchID: async () => { throw new Error("There is no Touch ID here"); }, getSystemColor: () => "#808080ff", getColor: () => "#808080ff",
    subscribeNotification: () => ++number, subscribeLocalNotification: () => ++number, subscribeWorkspaceNotification: () => ++number,
  });
  for (const m of ["Menu", "nativeTheme", "powerMonitor", "dialog", "nativeImage", "clipboard"]) made += fill(electron[m], own(m), { getCurrentThermalState: () => "nominal", createFromNamedImage: () => electron.nativeImage.createEmpty(), createMenuSymbol: () => electron.nativeImage.createEmpty(), createThumbnailFromPath: async (p) => electron.nativeImage.createFromPath(p) });
  if (electron.Notification) made += fill(electron.Notification, own("Notification"), { getHistory: async () => [] });

  const yes = () => true, window = {
    isMovable: yes, isMinimizable: yes, isMaximizable: yes, isClosable: yes, isFocusable: yes, movable: true, minimizable: true, maximizable: true, closable: true, focusable: true,
    setSimpleFullScreen(on) { this.setFullScreen(on); }, isSimpleFullScreen() { return this.isFullScreen(); }, previewFile: (p) => void shell.openPath(p),
    setRepresentedFilename(f) { this.representedFilename = f; }, getRepresentedFilename() { return this.representedFilename; }, setDocumentEdited(on) { this.documentEdited = on; }, isDocumentEdited() { return this.documentEdited; },
    getWindowButtonPosition: () => null, getTrafficLightPosition: () => ({ x: 0, y: 0 }),
  };
  for (const c of ["BaseWindow", "BrowserWindow"]) if (electron[c]) made += fill(electron[c].prototype, each(c), window);
  if (electron.Tray) made += fill(electron.Tray.prototype, each("Tray"));
  try { made += fill(Object.getPrototypeOf(electron.nativeImage.createEmpty()), each("NativeImage")); } catch { /* only before the app is ready */ }

  // New versions of a Mac app come as a Mac app: our Linux desktop replaces the .app, the app itself must not try
  const updates = electron.autoUpdater;
  if (updates) Object.defineProperties(updates, Object.fromEntries(Object.entries({
    setFeedURL() {}, getFeedURL: () => "", quitAndInstall() {}, checkForUpdates() { setImmediate(() => { updates.emit("checking-for-update"); updates.emit("update-not-available"); }); },
  }).map(([k, value]) => [k, { value, writable: true, configurable: true }])));

  // Helpers and windows with Node in them need system.js as well
  const utility = electron.utilityProcess;
  if (utility?.fork) { const fork = utility.fork.bind(utility); utility.fork = (file, args = [], options) => Array.isArray(args) ? fork(path.join(__dirname, "helper.js"), [file, ...args], options) : fork(path.join(__dirname, "helper.js"), [file], args); }
  if (record.windowsNeedSystem) app.on("session-created", (s) => s.registerPreloadScript ? s.registerPreloadScript({ type: "frame", filePath: path.join(__dirname, "window.js") }) : s.setPreloads([...s.getPreloads(), path.join(__dirname, "window.js")]));
  return made;
}
module.exports = { install, fill };
