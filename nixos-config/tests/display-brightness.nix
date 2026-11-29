{ pkgs }:
pkgs.testers.runNixOSTest {
  name = "display-brightness-access";
  nodes.machine = { ... }: {
    imports = [ ../nixos/modules/display-brightness.nix ];
    services.xserver.enable = true;
    services.xserver.displayManager.startx.enable = true;
    boot.kernelModules = [ "i2c-stub" ];
    boot.extraModprobeConfig = "options i2c-stub chip_addr=0x50";
  };
  testScript = ''
    start_all()
    machine.wait_for_unit("multi-user.target")
    machine.succeed("lsmod | grep '^i2c_dev '")
    machine.succeed("getent group i2c")
    machine.succeed("grep 'TAG+=\"uaccess\"' /etc/udev/rules.d/70-i2c.rules")
    machine.wait_until_succeeds("test -c /dev/i2c-0")
    machine.succeed("test $(stat -c %a /dev/i2c-0) = 660")
    machine.succeed("test $(stat -c %G /dev/i2c-0) = i2c")
    machine.succeed("ddcutil --version")
  '';
}
