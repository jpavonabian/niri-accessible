{
  description = "Accessible Niri desktop for NixOS, built around the Orca screen reader";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      nixosModules = {
        # The accessible Niri desktop: niri-accessible.desktop.enable = true;
        desktop = ./modules/desktop.nix;
        # Speech on the text console: niri-accessible.consoleSpeech.enable = true;
        console-speech = ./modules/console-speech.nix;
        # Both
        default = {
          imports = [ ./modules/desktop.nix ./modules/console-speech.nix ];
        };
      };

      packages = forAllSystems (pkgs: {
        scripts = pkgs.callPackage ./pkgs/scripts { };
        network-panel = pkgs.callPackage ./pkgs/network-panel { };
      });
    };
}
