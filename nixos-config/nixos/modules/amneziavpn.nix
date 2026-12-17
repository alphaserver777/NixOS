{ inputs, pkgs, ... }: {
  programs.amnezia-vpn.enable = true;
  programs.amnezia-vpn.package = inputs.nixpkgs-amnezia.legacyPackages.${pkgs.stdenv.hostPlatform.system}.amnezia-vpn;
}
