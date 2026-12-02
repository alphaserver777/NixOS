"""Однократное дополнение изменяемых настроек перед запуском Double Commander."""

import argparse
import configparser
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET

VERSION = 1


def native_running():
    for process in Path("/proc").iterdir():
        if not process.name.isdigit():
            continue
        try:
            if process.stat().st_uid == os.getuid() and (process / "exe").resolve().name == "doublecmd":
                return True
        except (OSError, RuntimeError):
            pass
    return False


def atomic_write(path, data):
    descriptor, temporary = tempfile.mkstemp(prefix=".productivity-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def set_text(root, path, value):
    node = root
    for name in path.split("/"):
        found = node.find(name)
        node = found if found is not None else ET.SubElement(node, name)
    node.text = str(value)
    return node


def load_xml(path, defaults, name):
    if path.exists():
        return ET.parse(path)
    template = defaults / name
    return ET.parse(template) if template.exists() else ET.ElementTree(ET.Element("doublecmd"))


def column_set(root, name, columns):
    sets = root.find("ColumnsSets")
    if sets is None:
        sets = ET.SubElement(root, "ColumnsSets")
    if any(item.findtext("Name") == name for item in sets):
        return
    group = ET.SubElement(sets, "ColumnsSet", {"UseFrameCursor": "False"})
    for field, value in [("Name", name), ("Unique", str(uuid.uuid4()).upper()),
                         ("CustomView", "False"), ("FileSystem", "<General>"),
                         ("PixelsPerInch", "96")]:
        set_text(group, field, value)
    container = ET.SubElement(group, "Columns")
    for title, function, width in columns:
        item = ET.SubElement(container, "Column")
        for field, value in [("Title", title), ("Unique", str(uuid.uuid4()).upper()),
                             ("FuncString", function), ("Width", width), ("Align", "0"),
                             ("Font/Name", "default"), ("Font/Size", "10")]:
            set_text(item, field, value)


def migrate(config, defaults, plugins, sevenzip, state):
    config.mkdir(parents=True, exist_ok=True)
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    marker = state / "applied.json"
    previous = json.loads(marker.read_text()) if marker.exists() else {}
    if (previous.get("version") == VERSION and previous.get("plugins") == str(plugins)
            and previous.get("sevenzip") == str(sevenzip)):
        return {"changed": False}
    paths = [config / name for name in ["doublecmd.xml", "shortcuts.scf", "multiarc.ini"]]
    trees = [load_xml(paths[0], defaults, "doublecmd.xml"),
             load_xml(paths[1], defaults, "shortcuts.scf")]
    root = trees[0].getroot()
    first = previous.get("version") != VERSION
    if first:
        set_text(root, "FilesViews/Sorting/NaturalSorting", "True")
        set_text(root, "Configuration/DateTimeFormat", "dd.mm.yyyy hh:nn")
        set_text(root, "Behaviours/DateTimeFormat", "dd.mm.yyyy hh:nn")
        set_text(root, "QuickSearch/MatchBeginning", "False")
        set_text(root, "QuickSearch/MatchEnding", "False")
        if root.findtext("Lua/PathToLibrary", "") in ["", "liblua5.1.so.0"]:
            set_text(root, "Lua/PathToLibrary", str(defaults.parent / "liblua.so.5.2"))

    base = plugins / "lib/doublecmd/plugins"
    image = '(EXT="PNG")|(EXT="JPG")|(EXT="JPEG")|(EXT="WEBP")|(EXT="GIF")|(EXT="BMP")|(EXT="TIFF")|(EXT="TIF")|(EXT="SVG")'
    video = '|'.join(f'(EXT="{ext}")' for ext in "MP4 MKV MOV AVI WEBM MPG MPEG MP3 FLAC WAV OGG M4A".split())
    documents = '|'.join(f'(EXT="{ext}")' for ext in "PDF DOC DOCX RTF XLS XLSX ODT CSV ZIP 7Z RAR TAR GZ XZ BZ2 ZST".split())
    manifest = [
        ("Wlx", "qtimgview", "qtimgview/qtimgview_qt5.wlx", image),
        ("Wlx", "qmediaplayer_qt", "qmediaplayer_qt/qmediaplayer_qt_qt5.wlx", video),
        ("Wlx", "fileinfo_qt", "fileinfo_qt/fileinfo_qt_qt5.wlx", documents),
        ("Wdx", "mediainfo_crap", "mediainfo_crap/mediainfo_crap.wdx", video),
        ("Wdx", "exiftoolwdx_c", "exiftoolwdx_c/exiftoolwdx_c.wdx", documents + "|" + image),
        ("Wdx", "agewdx", "agewdx/agewdx.lua", 'EXT="*"'),
    ]
    for kind, name, relative, detection in manifest:
        target = base / kind.lower() / relative
        if not target.is_file():
            raise RuntimeError(f"Отсутствует дополнение: {target}")
        group = root.find(f"Plugins/{kind}Plugins")
        if group is None:
            group = set_text(root, f"Plugins/{kind}Plugins", "")
        item = next((p for p in group if p.findtext("Name") == name or
                     Path(p.findtext("Path", "")).name == target.name), None)
        if item is None:
            item = ET.SubElement(group, kind + "Plugin", {"Enabled": "True"})
        for field, value in [("Name", name), ("Path", target), ("DetectString", detection)]:
            set_text(item, field, value)

    names = ("Имя", "[DC().GETFILENAME{}]", 300)
    date = ("Изменён", "[DC().GETFILETIME{}]", 140)
    size = ("Размер", "[DC().GETFILESIZE{}]", 85)
    column_set(root, "По датам", [names, date, ("Дней", "[Plugin(agewdx).Age{days}]", 55),
                                  ("Сегодня", "[Plugin(agewdx).Today{}]", 65), size])
    column_set(root, "Документы", [names, date, ("Автор", "[Plugin(exiftoolwdx_c).Author{}]", 140),
                                    ("Страниц", "[Plugin(exiftoolwdx_c).Page Count{}]", 65), size])
    column_set(root, "Мультимедиа", [names,
        ("Длительность", "[Plugin(mediainfo_crap).General: Duration, HH:MM:SS{}]", 110),
        ("Разрешение", "[Plugin(mediainfo_crap).Video: Resolution{}]", 110),
        ("Формат", "[Plugin(mediainfo_crap).General: Format{}]", 90), size])

    shortcut_root = trees[1].getroot()
    hotkeys = shortcut_root.find("Hotkeys")
    if hotkeys is None:
        hotkeys = ET.SubElement(shortcut_root, "Hotkeys", {"Version": "71"})
    main = hotkeys.find("Form[@Name='Main']")
    if main is None:
        main = ET.SubElement(hotkeys, "Form", {"Name": "Main"})
    conflicts = []
    bindings = [(f"Ctrl+Shift+{i}", "cm_ColumnsView", [f"columnset={name}"])
                for i, name in enumerate(["По датам", "Документы", "Мультимедиа"], 1)]
    default_columns = root.findtext("ColumnsSets/ColumnsSet/Name", "Default")
    bindings += [("Ctrl+Shift+0", "cm_ColumnsView", [f"columnset={default_columns}"]),
                 ("Ctrl+Shift+9", "cm_UniversalSingleDirectSort",
                  ["panel=active", "column=datetime", "order=descending"])]
    for key, command, parameters in bindings:
        existing = next((h for h in main if h.findtext("Shortcut") == key), None)
        if existing is not None:
            if existing.findtext("Command") != command:
                conflicts.append(key)
            continue
        item = ET.SubElement(main, "Hotkey")
        set_text(item, "Shortcut", key)
        set_text(item, "Command", command)
        for parameter in parameters:
            ET.SubElement(item, "Param").text = parameter

    archive = None
    if paths[2].exists():
        archive = configparser.ConfigParser(interpolation=None, strict=False)
        archive.optionxform = str
        archive.read(paths[2], encoding="utf-8-sig")
        for section in ["7Z", "7Z (ro)"]:
            if archive.has_section(section):
                archive.set(section, "Archiver", str(sevenzip))

    backup = state / ("backup-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    backup.mkdir(mode=0o700)
    for path in paths:
        if path.exists():
            shutil.copy2(path, backup / path.name)
            os.chmod(backup / path.name, 0o600)
    for path, tree in zip(paths, trees):
        ET.indent(tree, space="  ")
        atomic_write(path, ET.tostring(tree.getroot(), encoding="utf-8", xml_declaration=True))
    if archive is not None:
        import io
        output = io.StringIO()
        archive.write(output, space_around_delimiters=False)
        atomic_write(paths[2], output.getvalue().encode())
    result = {"version": VERSION, "plugins": str(plugins), "sevenzip": str(sevenzip), "backup": str(backup),
              "skippedShortcuts": conflicts}
    atomic_write(marker, json.dumps(result, ensure_ascii=False, indent=2).encode())
    return {"changed": True, **result}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plugins", type=Path, required=True)
    parser.add_argument("--defaults", type=Path, required=True)
    parser.add_argument("--sevenzip", type=Path, required=True)
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if native_running():
        return  # Открытый экземпляр может сохранять XML и выполнять передачи.
    config = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "doublecmd"
    values = args.arguments
    for index, value in enumerate(values):
        if value.startswith("--config-dir="):
            config = Path(value.split("=", 1)[1]).expanduser()
        elif value == "--config-dir" and index + 1 < len(values):
            config = Path(values[index + 1]).expanduser()
    # На новом хосте сначала даём программе создать полный штатный набор.
    # Не записываем урезанный shortcuts.scf вместо стандартных F3/F5/F6.
    if not (config / "doublecmd.xml").exists() or not (config / "shortcuts.scf").exists():
        return
    key = hashlib.sha256(str(config.absolute()).encode()).hexdigest()[:16]
    state = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "doublecmd-productivity" / key
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (state / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            migrate(config, args.defaults, args.plugins, args.sevenzip, state)
        except (OSError, ValueError, ET.ParseError, RuntimeError) as error:
            print(f"Настройка Double Commander отложена: {error}", file=sys.stderr)


if __name__ == "__main__":
    main()
