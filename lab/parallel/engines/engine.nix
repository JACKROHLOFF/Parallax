# An engine for Mac apps on NixOS: nixpkgs' Electron of the same major version with the exact version's files in it, and our first program (shim/) as its app.
# launch.py looks for it in $MAC_APP_ENGINES/engines/VERSION; link it there. sha256 is the line for electron-vVERSION-linux-ARCH.zip in the release's SHASUMS256.txt.
#   nix-build engine.nix --argstr version 39.2.7 --argstr sha256 445465a43bd2ffaec09877f4ed46385065632a4683c2806cc6211cc73c110024
{ pkgs ? import <nixpkgs> { }, version, sha256 }:
let
  inherit (pkgs) lib stdenv;
  major = lib.versions.major version;
  arch = { aarch64-linux = "arm64"; x86_64-linux = "x64"; }.${stdenv.hostPlatform.system};
  # A major version that nixpkgs no longer has is made from the newest one it has: only the list of libraries comes from there
  base = pkgs."electron_${major}-bin" or pkgs.electron-bin;
  electron = base.overrideAttrs (_: {
    inherit version;
    src = pkgs.fetchurl { url = "https://github.com/electron/electron/releases/download/v${version}/electron-v${version}-linux-${arch}.zip"; inherit sha256; };
  });
  main = if lib.versionAtLeast version "28" then "boot.mjs" else "boot.js";
in
pkgs.runCommand "mac-app-engine-${version}" { nativeBuildInputs = [ pkgs.jq pkgs.makeWrapper ]; } ''
  mkdir -p $out
  cp -r ${electron}/libexec/electron/. $out/
  chmod -R u+w $out
  # Its name has to be another than "electron", or it tells the app that a developer runs it
  mv $out/electron $out/.mac-app-engine
  cp -r ${./shim} $out/resources/app
  chmod -R u+w $out/resources/app
  cp ${./tables/mac-api.json} $out/resources/app/mac-api.json
  jq '.main = "${main}"' ${./shim/package.json} > $out/resources/app/package.json
  makeWrapper $out/.mac-app-engine $out/mac-app-engine --inherit-argv0 \
    --prefix PATH : ${lib.makeBinPath [ pkgs.xdg-utils pkgs.wl-clipboard ]} \
    --prefix XDG_DATA_DIRS : ${pkgs.gtk3}/share/gsettings-schemas/${pkgs.gtk3.name}
''
