{ lib, symlinkJoin, makeWrapper, doublecmd, libssh2, unrar
, productivity ? null, python3, _7zz, qt5, gst_all_1 }:

# Задача 032: ftp.wfx загружает библиотеку по имени во время работы.
# Используем готовый Double Commander и библиотеки того же nixpkgs.
# Задача 033: без переданного адреса используем существующий локальный агент.
# Задача 038: unrar.wcx загружает libunrar.so во время открытия RAR.
let
  extraArgs = lib.optionals (productivity != null) [
    "--prefix" "QT_PLUGIN_PATH" ":" "${qt5.qtmultimedia.bin}/${qt5.qtbase.qtPluginPrefix}"
    "--prefix" "GST_PLUGIN_SYSTEM_PATH_1_0" ":"
    (lib.makeSearchPath "lib/gstreamer-1.0" [ gst_all_1.gst-plugins-base gst_all_1.gst-plugins-good gst_all_1.gst-libav ])
    "--run" "${python3}/bin/python3 ${../home-manager/modules/doublecmd-productivity.py} --plugins ${productivity} --defaults ${doublecmd}/lib/doublecmd/default --sevenzip ${_7zz}/bin/7zz -- \"$@\""
  ];
in symlinkJoin {
  name = "doublecmd-${doublecmd.version}";
  paths = [ doublecmd ];
  nativeBuildInputs = [ makeWrapper ];
  postBuild = ''
    wrapProgram "$out/bin/doublecmd" \
      --prefix LD_LIBRARY_PATH : ${lib.makeLibraryPath [ libssh2 unrar ]} \
      ${lib.escapeShellArgs extraArgs} \
      --run 'if [[ -z "''${SSH_AUTH_SOCK:-}" ]]; then
        doublecmd_agent_socket="''${XDG_RUNTIME_DIR:-/run/user/$UID}/ssh-agent"
        if [[ -S "$doublecmd_agent_socket" ]]; then
          export SSH_AUTH_SOCK="$doublecmd_agent_socket"
        fi
      fi'
  '';
  inherit (doublecmd) meta;
}
