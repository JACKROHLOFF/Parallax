# The checkout's own package expressions, built from outside it. Nothing is activated.
# patchesFrom: another checkout whose list of patches to use, to change one thing at a time.
# pathFix: Darling's build runs /bin/chmod, and a script that starts with #!/bin/bash and ends with /bin/rmdir. NixOS's
# sealed builds have none of them. CoreGraphics and CoreText also use fontconfig's header without asking for it, which only
# works where /usr/include has it. This names the same tools and that header by their store paths, and changes nothing else.
{ src, nixpkgs, pathFix ? "no", patchesFrom ? src }:
let
  root = /. + src;
  pkgs = import (/. + nixpkgs) { config = { }; overlays = [ ]; };
  mig = "src/external/bootstrap_cmds";
  callPackage = file: args:
    let made = pkgs.callPackage file args;
    in if pathFix == "yes" && baseNameOf (toString file) == "parts.nix" then
      made.overrideAttrs (old: {
        env = old.env // { OBJC_INCLUDE_PATH = "${pkgs.fontconfig.dev}/include"; OBJCPLUS_INCLUDE_PATH = "${pkgs.fontconfig.dev}/include"; };
        ninjaFlags = old.ninjaFlags ++ [ "-k0" ];  # show every problem in one go
        postPatch = old.postPatch + ''
          substituteInPlace ${mig}/CMakeLists.txt --replace-fail '-E env /bin/chmod' '-E env ${pkgs.coreutils}/bin/chmod'
          substituteInPlace ${mig}/migcom.tproj/mig.sh --replace-fail '#!/bin/bash' '#!${pkgs.bash}/bin/bash' \
            --replace-fail '/bin/rmdir' '${pkgs.coreutils}/bin/rmdir'
        '';
      })
    else made;
  upstream = builtins.fromJSON (builtins.readFile (/. + patchesFrom + "/desktop-config/nixos/darling-upstream.json"));
  package = root + "/desktop-config/nixos/darling/package.nix";
  # The control: Darling's own build without any of our fixes. Nothing is compiled.
  official = pkgs.callPackage package { source = upstream // { patches = [ ]; }; };
  darling = pkgs.callPackage (root + "/desktop-config/nixos/darling/package.nix") ({ inherit callPackage; } // (if patchesFrom == src then { } else { source = upstream; }));
in
{
  inherit darling official pkgs; inherit (darling) lab parts downloads;
  # What devbuild.sh works in: the compilers and libraries of `parts`, without fetching the source that the package is pinned to.
  shell = darling.parts.overrideAttrs { src = null; };
}
