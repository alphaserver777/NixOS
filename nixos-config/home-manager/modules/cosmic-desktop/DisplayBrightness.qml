import QtQuick
import qs.Common
import qs.Services
import qs.Widgets
import qs.Modules.ControlCenter.Widgets

StyledRect {
    id: root
    readonly property var screens: (DisplayService.devices || []).filter(
        device => device.class === "backlight" || device.class === "ddc")
    height: content.implicitHeight + Theme.spacingL * 2
    radius: Theme.cornerRadius
    color: Theme.floatingWindowNestedSurface
    border.color: Theme.outlineMedium
    border.width: Theme.layerOutlineWidth

    Column {
        id: content
        x: Theme.spacingL
        y: Theme.spacingL
        width: parent.width - Theme.spacingL * 2
        spacing: Theme.spacingM

        Row {
            width: parent.width
            spacing: Theme.spacingM
            DankIcon {
                name: "brightness_medium"
                size: Theme.iconSize
                color: Theme.primary
                anchors.verticalCenter: parent.verticalCenter
            }
            StyledText {
                text: "Яркость экранов"
                font.pixelSize: Theme.fontSizeLarge
                font.weight: Font.Medium
                color: Theme.surfaceText
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width - Theme.iconSize - refresh.width - Theme.spacingM * 2
                elide: Text.ElideRight
            }
            DankActionButton {
                id: refresh
                iconName: "refresh"
                tooltipText: "Найти экраны заново"
                onClicked: DisplayService.rescanDevices()
            }
        }

        Repeater {
            model: root.screens
            delegate: Column {
                required property var modelData
                width: content.width
                spacing: Theme.spacingXS
                Row {
                    width: parent.width
                    spacing: Theme.spacingS
                    StyledText {
                        width: parent.width - currentValue.width - Theme.spacingS
                        text: modelData.class === "backlight" ? "Встроенный экран" :
                            modelData.name.replace(/^ddc:/, "Монитор ")
                        font.pixelSize: Theme.fontSizeMedium
                        color: Theme.surfaceText
                        elide: Text.ElideRight
                    }
                    StyledText {
                        id: currentValue
                        text: {
                            DisplayService.brightnessVersion;
                            const value = Math.round(DisplayService.getDeviceBrightness(modelData.name));
                            const unit = DisplayService.brightnessUnit(modelData);
                            return unit ? value + unit : value + " / " + DisplayService.brightnessMaximum(modelData);
                        }
                        font.pixelSize: Theme.fontSizeMedium
                        color: Theme.primary
                    }
                }
                BrightnessSliderRow {
                    width: parent.width
                    deviceName: modelData.name
                    sliderTrackColor: Theme.outline
                    sliderTrackOpacity: 0.5
                }
            }
        }

        StyledText {
            width: parent.width
            text: root.screens.length === 0 ?
                "Управление яркостью не обнаружено. Для внешнего монитора включите DDC/CI в его меню и нажмите обновление." :
                "Внешние мониторы появляются здесь, если поддерживают DDC/CI."
            font.pixelSize: Theme.fontSizeSmall
            color: Theme.surfaceVariantText
            wrapMode: Text.WordWrap
        }
    }
}
