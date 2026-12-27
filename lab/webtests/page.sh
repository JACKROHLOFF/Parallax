#!/bin/bash
# page.sh PAGE.html: the page in an app's web view under Darling and in Chromium, side by side in $LAB/scratch/look/wkpage/both.png (1000 x 640 points, two pixels each).
# Two engines that know nothing of each other: where they differ, look at Darling's CoreGraphics, CoreText and QuartzCore first. PARTS as in look.sh.
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
D=$R/lab; page=$(readlink -f "$1"); [[ -f $page ]] || exit 2
app=apps/new/wkpage/app/WKPage.app/Contents; mkdir -p "$app/MacOS" "$app/Resources"
if [[ ! -e $app/MacOS/WKPage || $D/webtests/page.m -nt $app/MacOS/WKPage ]]; then
  BUILD=${BUILD:-$LAB/builds/all95-lab} bash suite/guest_build.sh "${ARCH:-x86_64}" "$LAB/$app/MacOS/WKPage" 26.0 "$D/webtests/page.m" || exit 1
  cat > "$app/Info.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>CFBundleExecutable</key><string>WKPage</string><key>CFBundleIdentifier</key><string>org.darlinghq.wkpage</string><key>CFBundleName</key><string>WKPage</string><key>CFBundlePackageType</key><string>APPL</string><key>NSHighResolutionCapable</key><true/></dict></plist>
P
fi
cp "$page" "$app/Resources/page.html"; chmod -R a+rX apps/new/wkpage
KEEP=1 LIMIT=${LIMIT:-40} bash "$D/cloud/look.sh" wkpage "wait ${WAIT:-8}" "sharp page" > /dev/null 2>&1
node -e "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1000,height:640},deviceScaleFactor:2});await p.goto('file://'+process.argv[1]);await p.waitForTimeout(500);await p.screenshot({path:process.argv[2]});await b.close();})();" "$page" scratch/look/wkpage/chromium.png
python3 - scratch/look/wkpage <<'P'
import sys
from PIL import Image, ImageChops
at = sys.argv[1]
screen, other = Image.open(at + "/page.png").convert("RGB"), Image.open(at + "/chromium.png").convert("RGB")
# the window's content: 1000 x 640 points in the middle of the screen, below a title bar of 24
left, top = (screen.width - other.width) // 2, (screen.height - other.height) // 2 + 24
best = min(((sum(ImageChops.difference(screen.crop((left + x, top + y, left + x + 2000, top + y + 1280)).resize((200, 128)), other.resize((200, 128))).convert("L").histogram()[24:]), x, y) for x in range(-6, 7, 2) for y in range(-60, 61, 2)))
ours = screen.crop((left + best[1], top + best[2], left + best[1] + 2000, top + best[2] + 1280))
both = Image.new("RGB", (4020, 1280), "red"); both.paste(ours, (0, 0)); both.paste(other, (2020, 0)); both.save(at + "/both.png")
far = ImageChops.difference(ours, other).convert("L").point(lambda v: 255 if v > 48 else 0)
print("differ clearly:", sum(far.histogram()[255:]), "of", ours.width * ours.height, "pixels, within", far.getbbox())
P
