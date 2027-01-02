#!/bin/sh
# prepare.sh USER: makes a fresh macOS machine into one that can be asked. Runs in it, as root, through agent.c; its input is the user's password.
# The same for every version of macOS, so that what differs between two of them is macOS and not how it was set up.
# It can run again and again. Says "again" if the machine has to start anew before it is ready, "ready" if not. Ends with an error if anything that matters didn't work.
set -u
user=$1
IFS= read -r word || [ -n "$word" ] || { echo "no password" >&2; exit 2; }
fail() { echo "prepare: $*" >&2; exit 1; }
version=$(sw_vers -productVersion) build=$(sw_vers -buildVersion)

# ---- a user, if macOS hasn't made one already (the framework does that from macOS 27 on) ----
new=
if ! id "$user" >/dev/null 2>&1; then
  sysadminctl -addUser "$user" -fullName "$user" -password "$word" -admin >/dev/null 2>&1
  id "$user" >/dev/null 2>&1 || fail "no user could be made"
  createhomedir -c -u "$user" >/dev/null 2>&1
  new=yes
fi
number=$(id -u "$user") home=$(dscl . -read "/Users/$user" NFSHomeDirectory | awk '{print $2}')
[ -d "$home" ] || fail "the user has no home folder"

# ---- signed in at every start ----
# /etc/kcpassword is the form in which loginwindow keeps the password for that: each byte against a fixed row. First zeros up to the next dozen (at least one), then the row:
# the other way round the user is signed in, and the keychain is replaced at every start.
if [ "$(defaults read /Library/Preferences/com.apple.loginwindow autoLoginUser 2>/dev/null)" != "$user" ] || [ ! -s /etc/kcpassword ]; then
  printf %s "$word" | perl -e '
    binmode STDIN; binmode STDOUT; local $/; my @word = unpack "C*", <STDIN>; my @row = (125, 137, 82, 35, 210, 188, 221, 234, 163, 185, 31);
    push @word, (0) x (12 - @word % 12); print pack "C*", map { $word[$_] ^ $row[$_ % @row] } 0 .. $#word' > /etc/kcpassword || fail "no automatic sign-in"
  chown root:wheel /etc/kcpassword; chmod 600 /etc/kcpassword
  defaults write /Library/Preferences/com.apple.loginwindow autoLoginUser "$user" || fail "no automatic sign-in"
  new=yes
fi
defaults delete /Library/Preferences/com.apple.loginwindow AccountInfo >/dev/null 2>&1  # a "first login" in there brings the Setup Assistant back

# ---- no questions after that ----
touch /var/db/.AppleSetupDone /var/db/.AppleDiagnosticsSetupDone
for at in /Library/Preferences/com.apple.SetupAssistant "$home/Library/Preferences/com.apple.SetupAssistant"; do
  for key in Accessibility Appearance AppearanceSetup ApplePaySetup AvatarSetup CloudSetup iCloudLoginForStorageServices LockdownMode Privacy ScreenTime SiriSetup SyncSetup SyncSetup2 TermsOfAddress TouchIDSetup TrueTone TrueToneSetup; do
    defaults write "$at" "DidSee$key" -bool true
  done
  defaults write "$at" GestureMovieSeen none
  defaults write "$at" LastSeenBuddyBuildVersion "$build"
  for key in AgeRangeSelection Cloud Diagnostics Privacy Siri Sync; do
    defaults write "$at" "LastSeen${key}ProductVersion" "$version"
  done
done

# ---- everywhere the same: language, place, clock ----
as() { launchctl asuser "$number" sudo -u "$user" HOME="$home" "$@"; }
for at in /Library/Preferences/.GlobalPreferences "$home/Library/Preferences/.GlobalPreferences"; do
  defaults write "$at" AppleLanguages -array en-US
  defaults write "$at" AppleLocale en_US
done
ln -sf /var/db/timezone/zoneinfo/GMT /etc/localtime

# ---- nothing that works on its own, and nothing that opens what was open before ----
for key in AutomaticCheckEnabled AutomaticDownload AutomaticallyInstallMacOSUpdates ConfigDataInstall CriticalUpdateInstall; do
  defaults write /Library/Preferences/com.apple.SoftwareUpdate $key -bool false
done
defaults write /Library/Preferences/com.apple.commerce AutoUpdate -bool false
softwareupdate --schedule off >/dev/null 2>&1
mdutil -a -i off >/dev/null 2>&1
tmutil disable >/dev/null 2>&1
pmset -a sleep 0 displaysleep 0 disksleep 0 powernap 0 >/dev/null 2>&1
p=$home/Library/Preferences
defaults write "$p/.GlobalPreferences" NSQuitAlwaysKeepsWindows -bool false
defaults write "$p/com.apple.loginwindow" TALLogoutSavesState -bool false
defaults write "$p/com.apple.screensaver" idleTime 0
defaults write "$p/com.apple.screensaver" askForPassword -int 0
defaults write "$p/com.apple.CrashReporter" DialogType none
chown -R "$user" "$home/Library" 2>/dev/null

# ---- the second agent: the signed-in user's, in the desktop session ----
here=/usr/local/parallax
chown root:wheel "$here" "$here/agent" && chmod 755 "$here" "$here/agent" || fail "the agent isn't where it should be"
job=/Library/LaunchAgents/parallax.user.plist
cat > "$job" <<P || fail "no second agent"
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>parallax.user</string>
<key>ProgramArguments</key><array><string>$here/agent</string><string>vsock</string><string>7312</string></array>
<key>LimitLoadToSessionType</key><string>Aqua</string>
<key>RunAtLoad</key><true/><key>KeepAlive</key><true/><key>ProcessType</key><string>Interactive</string>
</dict></plist>
P
chown root:wheel "$job"; chmod 644 "$job"
plutil -lint "$job" >/dev/null || fail "the second agent's description is broken"

sync
if [ -n "$new" ] || [ "$(stat -f %Su /dev/console)" != "$user" ]; then echo again; else as defaults write -g ApplePersistenceIgnoreState -bool true; echo ready; fi
