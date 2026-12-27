# The programs this folder's scripts use, from the same packages as the running our Linux desktop.
{
  nixpkgs ? let path = builtins.getEnv "OURDESKTOP_NIXPKGS"; in
    if path != "" then path else (builtins.fromJSON (builtins.readFile "/etc/maclab-store/runtime.json")).pinned_nixpkgs,
  pkgs ? import nixpkgs { config = { }; overlays = [ ]; },
}:
let
  darling = pkgs.callPackage ../nixos/darling/package.nix { };
in
{
  inherit darling;
  inherit (darling) parts lab;
  # Darling's Mac parts without our patches: quick to make, for trying changed parts on top (build.sh).
  plain = pkgs.callPackage ../nixos/darling/package.nix {
    source = pkgs.lib.importJSON ../nixos/darling-upstream.json // { patches = [ ]; };
  };
  # The final check on a PC: the Mac parts for both kinds of Mac app, as the MacBook builds them.
  both = pkgs.callPackage ../nixos/darling/package.nix {
    callPackage = file: arguments: pkgs.callPackage file (arguments
      // pkgs.lib.optionalAttrs (baseNameOf file == "parts.nix") { archs = [ "arm64" "x86_64" ]; });
  };
  tools = pkgs.symlinkJoin {
    name = "lab-tools";
    paths = with pkgs; [
      darling.lab.lab-input sway-unwrapped xwayland grim wl-clipboard pulseaudio dbus gdb binutils ffmpeg_8
      llvmPackages_21.clang-unwrapped llvmPackages_21.lld llvmPackages_21.llvm (python3.withPackages (p: [ p.numpy ]))
    ];
  };
}
