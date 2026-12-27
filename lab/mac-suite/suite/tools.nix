# Test tools only, from the same pinned nixpkgs. Nothing is installed on the system.
{ nixpkgs }:
let pkgs = import (/. + nixpkgs) { config = { }; overlays = [ ]; };
in pkgs.symlinkJoin {
  name = "maclab-tools";
  paths = with pkgs; [ (python3.withPackages (p: [ p.numpy ])) ffmpeg-headless (tesseract.override { enableLanguages = [ "eng" ]; }) sway-unwrapped grim wl-clipboard pulseaudio
    dbus bash coreutils procps util-linux gnugrep gnused findutils file jq mesa-demos git patch llvm ];
}
