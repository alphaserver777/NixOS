{ config, lib, pkgs, ... }:
{
  # Задача 063: штатные права локального сеанса для DDC/CI, без sudo в панели.
  config = lib.mkIf (config.programs.hyprland.enable || config.services.xserver.enable) {
    hardware.i2c.enable = true;
    environment.systemPackages = [ pkgs.ddcutil ];
  };
}
