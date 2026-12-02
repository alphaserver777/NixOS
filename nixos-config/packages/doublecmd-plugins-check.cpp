#include <QApplication>
#include <QImage>
#include <QWidget>
#include <QFile>
#include <dlfcn.h>
#include <cstdio>
#include <cstring>
#include "wlxplugin.h"

// Изолированная загрузка реальных WLX с тем же Qt5, что у Double Commander.
int main(int argc, char **argv) {
    QApplication app(argc, argv);
    if (argc != 3) return 2;
    QString root = argv[1], config = argv[2];
    QString picture = config + "/тест 'кавычки' $(ничего).png";
    QImage image(32, 24, QImage::Format_RGB32);
    image.fill(Qt::blue);
    if (!image.save(picture)) return 3;
    QString document = config + "/тест 'кавычки' $(ничего).csv";
    QFile csv(document);
    if (!csv.open(QIODevice::WriteOnly)) return 4;
    csv.write("name,value\nexample,42\n");
    csv.close();
    for (const char *name : {"qtimgview", "qmediaplayer_qt", "fileinfo_qt"}) {
        QByteArray path = (root + "/" + name + "/" + name + "_qt5.wlx").toUtf8();
        void *module = dlopen(path.constData(), RTLD_NOW | RTLD_LOCAL);
        if (!module) { fprintf(stderr, "%s\n", dlerror()); return 5; }
        auto setup = reinterpret_cast<void (*)(ListDefaultParamStruct*)>(dlsym(module, "ListSetDefaultParams"));
        auto load = reinterpret_cast<HWND (*)(HWND,char*,int)>(dlsym(module, "ListLoad"));
        auto close = reinterpret_cast<void (*)(HWND)>(dlsym(module, "ListCloseWindow"));
        if (!setup || !load || !close) return 6;
        ListDefaultParamStruct parameters{};
        parameters.size = sizeof(parameters);
        parameters.PluginInterfaceVersionHi = 2;
        snprintf(parameters.DefaultIniName, sizeof(parameters.DefaultIniName), "%s/wlx.ini", config.toUtf8().constData());
        setup(&parameters);
        // Медиапроигрыватель проверяется на загрузку; без звука и воспроизведения.
        if (strcmp(name, "qmediaplayer_qt") == 0) continue;
        QWidget parent;
        QByteArray filename = (strcmp(name, "qtimgview") == 0 ? picture : document).toUtf8();
        HWND child = load(reinterpret_cast<HWND>(&parent), filename.data(), lcp_fittowindow);
        if (!child) { fprintf(stderr, "ListLoad failed: %s\n", name); return 7; }
        close(child);
    }
    return 0;
}
