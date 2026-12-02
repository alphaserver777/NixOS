import importlib.util
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

SOURCE = Path(__file__).resolve().parents[1] / "home-manager/modules/doublecmd-productivity.py"
spec = importlib.util.spec_from_file_location("productivity", SOURCE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class MigrationTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.config = self.root / "config"
        self.config.mkdir()
        self.defaults = self.root / "defaults"
        self.defaults.mkdir()
        self.plugins = self.root / "plugins"
        files = ["wlx/qtimgview/qtimgview_qt5.wlx",
                 "wlx/qmediaplayer_qt/qmediaplayer_qt_qt5.wlx",
                 "wlx/fileinfo_qt/fileinfo_qt_qt5.wlx",
                 "wdx/mediainfo_crap/mediainfo_crap.wdx",
                 "wdx/exiftoolwdx_c/exiftoolwdx_c.wdx", "wdx/agewdx/agewdx.lua"]
        for name in files:
            path = self.plugins / "lib/doublecmd/plugins" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        (self.config / "doublecmd.xml").write_text('''<doublecmd>
            <UnrelatedSetting>keep-me</UnrelatedSetting>
            <Plugins Version="3"><WfxPlugins><WfxPlugin Enabled="True"><Name>FTP</Name><Path>ftp.wfx</Path></WfxPlugin></WfxPlugins></Plugins>
            <ColumnsSets><ColumnsSet><Name>Личный вид</Name></ColumnsSet></ColumnsSets>
            </doublecmd>''')
        (self.config / "shortcuts.scf").write_text('''<doublecmd><Hotkeys Version="71"><Form Name="Main">
            <Hotkey><Shortcut>F5</Shortcut><Command>cm_Copy</Command></Hotkey>
            <Hotkey><Shortcut>Ctrl+Shift+9</Shortcut><Command>cm_UserMenu</Command></Hotkey>
            </Form></Hotkeys></doublecmd>''')
        (self.config / "multiarc.ini").write_text("[7Z]\nArchiver=/old/7z\nEnabled=1\n[Custom]\nArchiver=/personal/archiver\n")
        self.state = self.root / "state"

    def apply(self, sevenzip=Path("/new/bin/7zz")):
        return module.migrate(self.config, self.defaults, self.plugins, sevenzip, self.state)

    def test_preserves_personal_settings_connections_and_shortcuts(self):
        originals = {p.name: p.read_bytes() for p in self.config.iterdir()}
        report = self.apply()
        root = ET.parse(self.config / "doublecmd.xml").getroot()
        self.assertEqual(root.findtext("UnrelatedSetting"), "keep-me")
        self.assertEqual(root.findtext("Plugins/WfxPlugins/WfxPlugin/Path"), "ftp.wfx")
        self.assertIn("Личный вид", [p.findtext("Name") for p in root.findall("ColumnsSets/ColumnsSet")])
        keys = ET.parse(self.config / "shortcuts.scf").getroot()
        self.assertEqual(keys.findtext(".//Hotkey[Shortcut='F5']/Command"), "cm_Copy")
        self.assertEqual(keys.findtext(".//Hotkey[Shortcut='Ctrl+Shift+9']/Command"), "cm_UserMenu")
        self.assertEqual(report["skippedShortcuts"], ["Ctrl+Shift+9"])
        self.assertEqual(keys.findtext(".//Hotkey[Shortcut='Ctrl+Shift+0']/Param"), "columnset=Личный вид")
        self.assertEqual(root.findtext("Lua/PathToLibrary"), str(self.defaults.parent / "liblua.so.5.2"))
        for name, contents in originals.items():
            self.assertEqual((Path(report["backup"]) / name).read_bytes(), contents)
        self.assertIn("Archiver=/personal/archiver", (self.config / "multiarc.ini").read_text())
        self.assertIn("Archiver=/new/bin/7zz", (self.config / "multiarc.ini").read_text())

    def test_second_run_preserves_subsequent_user_edits(self):
        self.apply()
        root = ET.parse(self.config / "doublecmd.xml")
        root.find("FilesViews/Sorting/NaturalSorting").text = "False"
        root.write(self.config / "doublecmd.xml")
        before = (self.config / "doublecmd.xml").read_bytes()
        self.assertEqual(self.apply(), {"changed": False})
        self.assertEqual((self.config / "doublecmd.xml").read_bytes(), before)
        self.apply(Path("/updated/bin/7zz"))
        self.assertEqual(ET.parse(self.config / "doublecmd.xml").findtext("FilesViews/Sorting/NaturalSorting"), "False")

    def test_invalid_xml_is_not_rewritten(self):
        path = self.config / "doublecmd.xml"
        path.write_text("<broken>")
        with self.assertRaises(ET.ParseError):
            self.apply()
        self.assertEqual(path.read_text(), "<broken>")
        self.assertFalse((self.state / "applied.json").exists())

    def test_running_file_manager_defers_migration(self):
        arguments = ["setup", "--plugins", str(self.plugins), "--defaults", str(self.defaults),
                     "--sevenzip", "/new/bin/7zz"]
        with patch("sys.argv", arguments), patch.object(module, "native_running", return_value=True), patch.object(module, "migrate") as migrate:
            module.main()
            migrate.assert_not_called()


if __name__ == "__main__":
    unittest.main()
