{ pkgs, lib, hostname, ... }:
{
  home.packages = lib.optional (hostname == "x-disk") (
    pkgs.callPackage ../../packages/genoffice.nix { }
  );
}
