// For Electron 28 and newer: it waits for this file, so that an app written as modules is loaded before Electron says "ready".
import { createRequire } from "node:module";
globalThis.macAppEngineModule = true;
await createRequire(import.meta.url)("./boot.js").start();
