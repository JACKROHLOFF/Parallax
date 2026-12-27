#!/bin/bash
# sheet.sh OUT.png TAG APP...: the last pictures of several apps of a run on one sheet, with their names
out=$1 tag=$2; shift 2
page=$(mktemp --suffix=.html)
{
  echo '<body style="margin:0;background:#555;display:grid;grid-template-columns:repeat(3,1fr);gap:8px;font:14px sans-serif;color:#ff6">'
  for a in "$@"; do
    echo "<div>$a<br><img style='max-width:520px;max-height:380px' src='data:image/png;base64,$(base64 -w0 "$LAB/farm/results/$tag/$a.png")'></div>"
  done
} > "$page"
NODE_PATH=$(npm root -g) node -e '
const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1600, height: 400 } });
  await p.goto("file://" + process.argv[1]); await p.screenshot({ path: process.argv[2], fullPage: true }); await b.close();
})();' "$page" "$out"
rm -f "$page"
