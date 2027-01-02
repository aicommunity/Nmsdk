#include "../../../App/LauncherProfile.h"
#include <QCoreApplication>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QProcess>
#include <QLibrary>
#include <QThread>
#include <iostream>

struct Application {
    std::string directory;
    const std::string& GetWorkDirectory() const { return directory; }
    void SetWorkDirectory(const std::string& name) { directory=name; }
};
static bool write(const QString& path,const QByteArray& data) {
    QFile f(path);
    return f.open(QIODevice::WriteOnly|QIODevice::NewOnly) && f.write(data)==data.size() && f.flush();
}

int main(int argc,char** argv) {
    QCoreApplication app(argc,argv);
    auto args = app.arguments().mid(1);
    auto exe = app.applicationFilePath();
#ifndef Q_OS_WIN
    if (args.value(0)=="--child") {
        QLibrary desk("libProbeDesk.so"), portal("libProbePortal.so");
        if (!desk.load() || !portal.load()) return 9;
        auto good=[](QLibrary& library,const char* key){
            auto value=reinterpret_cast<int(*)()>(library.resolve(key));
            return value && value()==73;
        };
        if (!good(desk,"ProbeDesk") || !good(portal,"ProbePortal") ||
            !write("child.path",qgetenv("LD_LIBRARY_PATH")) || !write("child.exe",exe.toUtf8())) return 10;
    }
#endif
    if (args.value(0)=="--child") {
        if (!write("child.ready","ready")) return 5;
        for (int k=0;k<1200 && !QFileInfo::exists("child.finish");++k) QThread::msleep(25);
        if (!QFileInfo::exists("child.finish") || !write("child.done","done")) return 6;
        return 0;
    }
    if (args.value(0)=="--spawn") {
#ifndef Q_OS_WIN
        exe=QDir::cleanPath(app.applicationDirPath()+"/../../Bin/Platform/Linux/NeuroModelerConsole");
#endif
        if (!QProcess::startDetached(exe,QStringList{"--child"},QDir::currentPath())) return 7;
        if (!write("primary.done","done")) return 8;
        return 23;
    }
    if (args.value(0)=="--exit") return 37;
    Application mock;
    if (args.contains("--own-workdir")) mock.directory = "chosen-by-app/";
    QString ini = QFileInfo(exe).completeBaseName()+".ini";
    QString log = app.applicationDirPath()+"/EventsLog/";
    const bool desktop = QFileInfo(exe).completeBaseName()=="NeuroModeler" ||
                         QFileInfo(exe).completeBaseName()=="NeuroModelerConsole";
    if (desktop && !NMSDK::launcher::apply(mock,ini,log)) return 16;
    const QString work=QString::fromLocal8Bit(mock.directory.c_str());
    const QJsonObject result{{"program",exe},{"arguments",QJsonArray::fromStringList(args)},
        {"cwd",QDir::currentPath()},{"work",work},{"ini",ini},{"log",log},{"qt",qVersion()},{"libraries",QString::fromUtf8(qgetenv("LD_LIBRARY_PATH"))}};
    std::cout << QJsonDocument(result).toJson(QJsonDocument::Compact).constData() << '\n';
    return 0;
}
