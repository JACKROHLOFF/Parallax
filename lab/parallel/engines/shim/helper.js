// The first program of a helper (utilityProcess.fork): system.js, then the app's own file with the arguments it expects.
"use strict";
const fs = require("fs"), url = require("url");
require("./system.js").install(JSON.parse(fs.readFileSync(process.env.MAC_APP_RECORD, "utf8")));
const [file] = process.argv.splice(2, 1);
process.argv[1] = file;
if (/\.mjs$/.test(file)) import(url.pathToFileURL(file).toString());
else try { require(file); } catch (e) { if (e.code !== "ERR_REQUIRE_ESM") throw e; import(url.pathToFileURL(file).toString()); }
