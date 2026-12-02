{ lib, stdenv, fetchFromGitHub, pkg-config, qt5, libsForQt5, python3
, glib, libmediainfo, exiftool, file, poppler-utils, antiword
, catdoc, xlsx2csv, odt2txt, unzip, _7zz, coreutils, gnugrep, gnused
, gnutar, util-linux, lua5_2 }:
let
  docx2txt = python3.pkgs.docx2txt;
in stdenv.mkDerivation {
  pname = "doublecmd-productivity-plugins";
  version = "2026-12-02";
  src = fetchFromGitHub {
    owner = "j2969719";
    repo = "doublecmd-plugins";
    rev = "6c05fa61d6e58ff9594d9b2a5d56c4ed2c47183e";
    sha256 = "11dlfa8c1xrshqa7m1a5cxkznj3m10himgm6hrz5l67jxjq83n88";
  };
  nativeBuildInputs = [ pkg-config libsForQt5.wrapQtAppsHook python3 ];
  buildInputs = [ qt5.qtbase qt5.qtmultimedia glib libmediainfo ];
  dontWrapQtApps = true;
  postPatch = ''
    # Задача 064: абсолютная команда, аргумент экранируется g_shell_quote.
    substituteInPlace plugins/wdx/exiftoolwdx_c/src/plugin.c \
      --replace-fail '"exiftool %s"' '"${exiftool}/bin/exiftool %s"'
    chmod +x plugins/wlx/fileinfo_qt/fileinfo.sh
    patchShebangs plugins/wlx/fileinfo_qt/fileinfo.sh
    substituteInPlace plugins/wlx/fileinfo_qt/fileinfo.sh \
      --replace-fail 'docx2txt "$file" -' 'docx2txt "$file"'
  '';
  buildPhase = ''
    runHook preBuild
    for plugin in qtimgview qmediaplayer_qt fileinfo_qt; do
      make -C "plugins/wlx/$plugin/src" qt5
      test -s "plugins/wlx/$plugin/''${plugin}_qt5.wlx"
    done
    for plugin in mediainfo_crap exiftoolwdx_c; do
      make -C "plugins/wdx/$plugin/src"
      test -s "plugins/wdx/$plugin/$plugin.wdx"
    done
    runHook postBuild
  '';
  installPhase = ''
    runHook preInstall
    mkdir -p "$out/lib/doublecmd/plugins/wlx" "$out/lib/doublecmd/plugins/wdx"
    for plugin in qtimgview qmediaplayer_qt fileinfo_qt; do
      dir="$out/lib/doublecmd/plugins/wlx/$plugin"
      mkdir -p "$dir"
      cp "plugins/wlx/$plugin/''${plugin}_qt5.wlx" "$dir/"
      if [ -e "plugins/wlx/$plugin/langs" ]; then cp -rL "plugins/wlx/$plugin/langs" "$dir/"; fi
    done
    for plugin in mediainfo_crap exiftoolwdx_c; do
      dir="$out/lib/doublecmd/plugins/wdx/$plugin"
      mkdir -p "$dir"
      cp "plugins/wdx/$plugin/$plugin.wdx" "$dir/"
    done
    cp plugins/wdx/exiftoolwdx_c/*.tsv "$out/lib/doublecmd/plugins/wdx/exiftoolwdx_c/"
    mkdir -p "$out/lib/doublecmd/plugins/wdx/agewdx"
    cp plugins/wdx/scripts/agewdx.lua "$out/lib/doublecmd/plugins/wdx/agewdx/"
    dir="$out/lib/doublecmd/plugins/wlx/fileinfo_qt"
    cp plugins/wlx/fileinfo_qt/fileinfo.sh "$dir/fileinfo-original.sh"
    cat > "$dir/fileinfo.sh" <<'SH'
    #!${stdenv.shell}
    export PATH=${lib.makeBinPath [ file poppler-utils docx2txt antiword catdoc xlsx2csv odt2txt unzip _7zz exiftool coreutils gnugrep gnused gnutar util-linux ]}
    # Только документы и архивы: не запускаем анализ исполняемых файлов.
    case "''${1##*.}" in
      [Pp][Dd][Ff]|[Dd][Oo][Cc]|[Dd][Oo][Cc][Xx]|[Rr][Tt][Ff]|[Xx][Ll][Ss]|[Xx][Ll][Ss][Xx]|[Oo][Dd][Tt]|[Cc][Ss][Vv]|[Zz][Ii][Pp]|7[Zz]|[Rr][Aa][Rr]|[Tt][Aa][Rr]|[Gg][Zz]|[Xx][Zz]|[Bb][Zz]2|[Zz][Ss][Tt]) ;;
      *) exit 1 ;;
    esac
    exec "$(dirname "$0")/fileinfo-original.sh" "$@"
    SH
    substituteInPlace "$dir/fileinfo-original.sh" \
      --replace-fail '7za ' '${_7zz}/bin/7zz ' \
      --replace-fail '7z ' '${_7zz}/bin/7zz '
    chmod +x "$dir/fileinfo.sh" "$dir/fileinfo-original.sh"
    runHook postInstall
  '';
  doCheck = true;
  checkPhase = ''
    runHook preCheck
    ${lua5_2}/bin/luac -p plugins/wdx/scripts/agewdx.lua
    # Проверяем действительную загрузку Qt5 модулей, а не только наличие файлов.
    $CXX -fPIC ${./doublecmd-plugins-check.cpp} -Iplugins/sdk \
      $(pkg-config --cflags --libs Qt5Widgets) -ldl -o plugin-check
    export QT_QPA_PLATFORM=offscreen
    export PATH=${lib.makeBinPath [ util-linux coreutils ]}:$PATH
    export QT_QPA_PLATFORM_PLUGIN_PATH="${lib.getBin qt5.qtbase}/${qt5.qtbase.qtPluginPrefix}/platforms"
    mkdir -p check-config
    ./plugin-check "$PWD/plugins/wlx" "$PWD/check-config"
    runHook postCheck
  '';
  meta = {
    description = "Дополнения Qt5 и метаданные для Double Commander";
    homepage = "https://github.com/j2969719/doublecmd-plugins";
    # В сборнике нет общей лицензии; не объявляем весь сборник свободным.
    license = lib.licenses.unfree;
    platforms = lib.platforms.linux;
  };
}
