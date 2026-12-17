{ pkgs, lib, hostname, ... }:
let
  genoffice = pkgs.callPackage ../../packages/genoffice.nix { };
  officeTypes = [
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    "application/msword"
    "application/vnd.ms-excel"
    "application/vnd.ms-excel.sheet.macroEnabled.12"
    "application/vnd.ms-powerpoint"
    "application/vnd.oasis.opendocument.text"
    "application/vnd.oasis.opendocument.spreadsheet"
    "application/vnd.oasis.opendocument.presentation"
    "application/vnd.oasis.opendocument.text-template"
    "application/vnd.oasis.opendocument.spreadsheet-template"
    "application/vnd.oasis.opendocument.presentation-template"
  ];
in
lib.mkIf (builtins.elem hostname [ "x-disk" "Huawei" "main" ]) {
  home.packages = [ genoffice ];

  # GenOffice создаёт здесь ссылку на запуск из AppImage без среды Nix.
  home.file.".local/bin/genoffice".source = "${genoffice}/bin/genoffice";

  # Сохраняем изменяемый mimeapps.list и назначения для остальных форматов.
  home.activation.genofficeDefaults = lib.hm.dag.entryAfter [ "doubleCommanderDefault" ] ''
    run ${pkgs.xdg-utils}/bin/xdg-mime default genoffice.desktop ${lib.escapeShellArgs officeTypes}
  '';
}
