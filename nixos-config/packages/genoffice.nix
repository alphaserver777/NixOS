{ lib, appimageTools, fetchurl, runtimeShell, writeShellScript }:

let
  pname = "genoffice";
  version = "0.14.953";
  src = fetchurl {
    url = "https://github.com/genspark-ai/genoffice/releases/download/v${version}/GenOffice-${version}.AppImage";
    hash = "sha256-NrbUFYR+mWzmtU/xk/V0ZPQqASylDLkc9mJusrVQv1M=";
  };
  contents = appimageTools.extract { inherit pname version src; };
in
appimageTools.wrapType2 {
  inherit pname version src;

  runScript = writeShellScript "genoffice-launch" ''
    if [ "''${1:-}" = --genoffice-cli ]; then
      shift
      exec /bin/sh ${contents}/resources/cli/genoffice "$@"
    fi
    unset ELECTRON_RUN_AS_NODE
    exec appimage-exec.sh -w ${contents} -- "$@"
  '';

  extraInstallCommands = ''
    mv "$out/bin/genoffice" "$out/bin/genoffice-desktop"
    test -f ${contents}/resources/cli/genoffice
    cat > "$out/bin/genoffice" <<EOF
    #!${runtimeShell}
    exec "$out/bin/genoffice-desktop" --genoffice-cli "\$@"
    EOF
    chmod +x "$out/bin/genoffice"

    install -Dm644 ${contents}/genoffice.desktop "$out/share/applications/genoffice.desktop"
    sed -i -E 's|^Exec=AppRun( --no-sandbox)?|Exec=genoffice-desktop|' "$out/share/applications/genoffice.desktop"
    cp -r ${contents}/usr/share/icons "$out/share/"
  '';

  meta = {
    description = "GenOffice desktop suite and command line";
    homepage = "https://github.com/genspark-ai/genoffice";
    license = lib.licenses.asl20;
    platforms = [ "x86_64-linux" ];
    mainProgram = "genoffice";
  };
}
