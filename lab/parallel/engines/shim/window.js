// In windows that have Node (nodeIntegration, or a preload without sandbox); in all others there is no "module" to reach and nothing to do.
try { require("./system.js").install(JSON.parse(require("fs").readFileSync(process.env.MAC_APP_RECORD, "utf8"))); } catch { /* a sandboxed window */ }
