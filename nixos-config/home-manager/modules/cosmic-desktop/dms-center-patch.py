"""Добавить панель к установленным исходникам DMS без пересборки программы."""
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])


def replace(path, before, after):
    target = root / path
    source = target.read_text()
    if source.count(before) != 1:
        raise RuntimeError(f"Изменилась структура DMS: {path}")
    target.write_text(source.replace(before, after))


# Задача 065: вкладки приложений в общей памятке DMS.
keybinds_content = "Modals/KeybindsContent.qml"
replace(keybinds_content, "import qs.Widgets\n",
        'import qs.Widgets\nimport "KeybindReference.js" as Reference\n')
replace(keybinds_content, "    Keys.onPressed: event => {\n",
        """    Keys.onPressed: event => {
        const tabKey = event.key === Qt.Key_Tab || event.key === Qt.Key_Backtab;
        if (tabKey && (event.modifiers & Qt.ControlModifier)) {
            const backwards = event.key === Qt.Key_Backtab || (event.modifiers & Qt.ShiftModifier);
            const count = Reference.tabs.length;
            referenceTabs.currentIndex = (referenceTabs.currentIndex + (backwards ? -1 : 1) + count) % count;
            event.accepted = true;
            return;
        }
""")
replace(keybinds_content, 'text: KeybindsService.cheatsheet.title || I18n.tr("Keybinds")',
        'text: I18n.tr("Keybinds")')
replace(keybinds_content, "        RowLayout {\n            width: parent.width",
        "        RowLayout {\n            id: header\n            width: parent.width")
replace(keybinds_content, "                onTextEdited: searchDebounce.restart()\n",
        '                placeholderText: "Поиск во вкладке"\n')
replace(keybinds_content, """        Timer {
            id: searchDebounce
            interval: 50
            repeat: false
            onTriggered: {
                mainFlickable.categories = mainFlickable.generateCategories(searchField.text);
            }
        }
""", """        DankTabBar {
            id: referenceTabs
            width: parent.width
            tabHeight: 34
            showIcons: false
            nextFocusTarget: searchField
            model: Reference.tabs
            onTabClicked: index => currentIndex = index
        }
""")
replace(keybinds_content, "height: parent.height - parent.spacing - 40",
        "height: Math.max(0, parent.height - header.height - referenceTabs.height - 2 * parent.spacing)")
replace(keybinds_content, "            property var rawBinds: KeybindsService.cheatsheet.binds || {}",
        """            property var rawBinds: Reference.tabs[referenceTabs.currentIndex].binds ?? KeybindsService.cheatsheet.binds ?? ({})
            onRawBindsChanged: contentY = 0
""")
replace(keybinds_content, '            property var categories: generateCategories("")',
        '            property var categories: generateCategories(searchField.text)')
replace(keybinds_content, """                const lowerQuery = query ? query.toLowerCase().trim() : "";
                const lowerQueryWords = query.split(/\\s+/);""",
        r"                const lowerQueryWords = query.toLowerCase().trim().split(/\s+/);")
replace(keybinds_content, """            Row {
                id: rowLayout""", """            StyledText {
                visible: searchField.text.trim().length > 0 && mainFlickable.categoryKeys.length === 0
                text: "Ничего не найдено"
                color: Theme.surfaceText
                opacity: 0.7
            }

            Row {
                id: rowLayout""")


replace("DMSShell.qml", "    DesktopWidgetLayer {}", "    CosmicCenter {}\n    KeyboardLayoutOSD {}\n\n    DesktopWidgetLayer {}")

# Задача 007: уменьшать отступ только у флага, сохраняя остальные виджеты.
replace("Modules/Plugins/BasePill.qml",
        '    readonly property real horizontalPadding: (barConfig?.removeWidgetPadding ?? false) ? 0 : Theme.snap((barConfig?.widgetPadding ?? 12) * (widgetThickness / 30), dpr)',
        '    property real horizontalPaddingOverride: -1\n    readonly property real horizontalPadding: (barConfig?.removeWidgetPadding ?? false) ? 0 : Theme.snap((horizontalPaddingOverride >= 0 ? horizontalPaddingOverride : (barConfig?.widgetPadding ?? 12)) * (widgetThickness / 30), dpr)')
replace("Modules/DankBar/Widgets/KeyboardLayoutName.qml", '    id: root\n',
        '    id: root\n    horizontalPaddingOverride: 6\n')

# Штатный виджет сохраняет переключение раскладки, подписи заменены флагами.
layout_path = root / "Modules/DankBar/Widgets/KeyboardLayoutName.qml"
layout_text = layout_path.read_text()
layout_text, count = re.subn(
    r'NumericText \{\n                    isMonospace: false\n.*?\n                    (anchors\.(?:horizontal|vertical)Center: parent\.(?:horizontal|vertical)Center)\n                \}',
    r'''Image {
                    source: Qt.resolvedUrl("../../../assets/flags/" + (root.currentLayout.toLowerCase().startsWith("ru") ? "ru" : "us") + ".svg")
                    width: 24
                    height: 16
                    fillMode: Image.PreserveAspectFit
                    \1
                }''', layout_text, flags=re.S)
if count != 2:
    raise RuntimeError("Изменилась структура виджета раскладки DMS")
layout_path.write_text(layout_text)
replace("Services/PopoutService.qml", "    property var controlCenterPopout: null", "    property var cosmicCenter: null\n    property var controlCenterPopout: null")
# Задача 063: яркость первой в разделе экранов и в штатных настройках DMS.
replace("Modules/Settings/DisplayConfigTab.qml", "            IncludeWarningBox {",
        "            DisplayBrightness { width: parent.width }\n\n            IncludeWarningBox {")
replace("Modules/DankBar/DankBarContent.qml",
        "isActive: PopoutService.controlCenterLoader?.item ? PopoutService.controlCenterLoader?.item.shouldBeVisible : false",
        "isActive: PopoutService.cosmicCenter ? PopoutService.cosmicCenter.shouldBeVisible : false")
replace("Modules/DankBar/DankBarContent.qml", """            onClicked: {
                topBarContent.openWidgetPopout({
                    loader: PopoutService.controlCenterLoader,""", """            onClicked: {
                if (PopoutService.cosmicCenter) {
                    PopoutService.cosmicCenter.toggle();
                    return;
                }
                topBarContent.openWidgetPopout({
                    loader: PopoutService.controlCenterLoader,""")

replace("Modals/Clipboard/ClipboardHistoryModal.qml",
        "modalWidth: ClipboardConstants.modalWidth",
        "modalWidth: Math.min(1120, screenWidth - 40)")
replace("Modals/Clipboard/ClipboardHistoryModal.qml",
        "modalHeight: ClipboardConstants.modalHeight",
        "modalHeight: Math.min(720, screenHeight - 80)")
replace("Modals/Clipboard/ClipboardContent.qml",
        "        id: listContainer\n",
        """        id: listContainer
        readonly property real detailWidth: parent.width >= 850 ? Math.min(510, parent.width * 0.46) : 0
""")
replace("Modals/Clipboard/ClipboardContent.qml",
        "        anchors.rightMargin: Theme.spacingM\n        anchors.bottomMargin: (modal.showKeyboardHints",
        "        anchors.rightMargin: Theme.spacingM + (detailWidth > 0 ? detailWidth + Theme.spacingM : 0)\n        anchors.bottomMargin: (modal.showKeyboardHints")
replace("Modals/Clipboard/ClipboardContent.qml",
        "    Loader {\n        id: keyboardHintsLoader",
        """    ClipboardDetail {
        anchors.top: listContainer.top
        anchors.right: parent.right
        anchors.rightMargin: Theme.spacingM
        anchors.bottom: listContainer.bottom
        width: listContainer.detailWidth
        visible: width > 0
        modal: clipboardContent.modal
        entry: {
            if (!visible) return null;
            const entries = modal.activeTab === "saved" ? modal.pinnedEntries : modal.unpinnedEntries;
            return entries[modal.selectedIndex] ?? null;
        }
    }

    Loader {
        id: keyboardHintsLoader""")
replace("Modals/Clipboard/ClipboardEntry.qml", """        onClicked: {
            if (SettingsData.clipboardClickToPaste) {
                pasteRequested();
            } else {
                copyRequested();
            }
        }""", """        onEntered: {
            ClipboardService.selectedIndex = root.itemIndex;
            ClipboardService.keyboardNavigationActive = true;
        }
        onClicked: {
            ClipboardService.selectedIndex = root.itemIndex;
            ClipboardService.keyboardNavigationActive = true;
            if (SettingsData.clipboardClickToPaste) pasteRequested();
            else copyRequested();
        }""")

# Кнопка на панели открывает то же широкое окно, что и Win + V.
bar_content = (root / "Modules/DankBar/DankBarContent.qml").read_text()
start = "            function openClipboardPopout(initialTab, mode) {"
end = "\n            onClipboardClicked:"
if bar_content.count(start) != 1 or bar_content.count(end) != 1:
    raise RuntimeError("Изменилась кнопка истории копирования DMS")
replace("Modules/DankBar/DankBarContent.qml",
        bar_content[bar_content.index(start):bar_content.index(end)], """            function openClipboardPopout(initialTab, mode) {
                const modal = PopoutService.clipboardHistoryModal;
                if (!modal) return;
                if (modal.shouldBeVisible && modal.activeTab === initialTab) {
                    modal.hide();
                } else {
                    modal.show();
                    modal.activeTab = initialTab || "recents";
                }
            }
""")
