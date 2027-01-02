#pragma once
#include "LauncherProfileLayout.h"
#include <QCoreApplication>
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QString>
#include <filesystem>
#ifdef Q_OS_WIN
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

namespace NMSDK::launcher {
namespace fs = std::filesystem;
inline fs::path path(const QString& name) {
#ifdef Q_OS_WIN
    return fs::path(name.toStdWString());
#else
    return fs::u8path(name.toUtf8().constData());
#endif
}
inline bool ordinary(const QString& name, bool directory) {
    std::error_code ec;
    auto file = path(name);
    auto type = fs::symlink_status(file,ec).type();
    if (ec || type != (directory ? fs::file_type::directory : fs::file_type::regular)) return false;
#ifdef Q_OS_WIN
    auto a = GetFileAttributesW(file.c_str());
    if (a == INVALID_FILE_ATTRIBUTES || (a & FILE_ATTRIBUTE_REPARSE_POINT)) return false;
#endif
    return directory || (fs::hard_link_count(file,ec)==1 && !ec);
}
inline bool directory(QString name) {
    for (;;) {
        if (!ordinary(name,true)) return false;
        const QString parent = QFileInfo(name).absolutePath();
        if (parent == name) return true;
        name = parent;
    }
}
inline QByteArray bounded(const QString& name, qint64 limit) {
    QFile f(name);
    if (!ordinary(name,false) || !f.open(QIODevice::ReadOnly) || f.size()>limit) return {};
    return f.read(limit);
}

// Never read redirection paths from a project, current working directory, environment,
// or marker. Every name below is derived solely from the application executable.
template<class Application>
bool apply(Application& app, QString& ini, QString& log) {
    // A dispatcher may have selected an explicit work directory. Offscreen Qt
    // settings alone do not redirect RDK history, logs or the diagram cache.
    if (!app.GetWorkDirectory().empty()) return true;
    const auto binary = QCoreApplication::applicationDirPath();
    const auto runtime = QDir::cleanPath(binary + "/../../..");
    const auto root = QDir::cleanPath(runtime + "/../..");
    const auto tag = QFileInfo(runtime).fileName();
    const auto platform = QFileInfo(binary).fileName();
    const auto marker = runtime + "/.nm-runtime";
    const auto info = QFileInfo(marker);
    const bool mirror = runtime == root+"/Runtime/"+tag && binary == runtime+"/Bin/Platform/"+platform;
    if (!info.exists() && !info.isSymLink()) return !mirror; // A lost marker must not re-enable local writes.
#ifdef Q_OS_WIN
    const auto os = QStringLiteral("Win");
#else
    const auto os = QStringLiteral("Linux");
#endif
    if (!mirror ||
        (platform!=os && platform!="Developer-"+os) || tag.size()!=65 ||
        !(tag.endsWith('b') || tag.endsWith('d')) || (platform!=os && !tag.endsWith('d')) ||
        !directory(binary) || bounded(root+"/.nm-user-root",64)!="NeuroModeler.Personal.1\n" ||
        bounded(marker,128)!="NeuroModeler.Runtime.1\n"+tag.toUtf8()+"\n") return false;
    const auto manifest = bounded(runtime+"/layout.json",16*1024*1024);
    if (manifest.isEmpty() || QCryptographicHash::hash(manifest,QCryptographicHash::Sha256).toHex()!=tag.left(64).toLatin1())
        return false;
    const auto settings = root+"/Profile/Platform/"+platform;
    const auto iniFile = binary+"/"+ini;
    const auto logs = root+"/Profile/EventsLog/"+platform;
    if (!directory(settings) || !directory(logs) || !directory(root+"/Profile/Configs") || !ordinary(iniFile,false))
        return false;
    for (const auto& value : {settings,iniFile,logs}) {
        if (QString::fromLocal8Bit(value.toLocal8Bit()) != value) return false;
    }
    if (bounded(iniFile,256*1024).toStdString() != profileIni((runtime+"/Bin").toLocal8Bit().toStdString()))
        return false;
    // Match UApplication::SaveProjectsHistory, which strips the final four
    // characters of the binary name on both platforms. Also protect the ordinary
    // stem on Linux should that naming convention be corrected.
    const QFileInfo program(QCoreApplication::applicationFilePath());
    auto legacy = program.fileName();
    if (legacy.size()>4) legacy.chop(4);
    for (const auto& stem : {legacy,program.completeBaseName()}) {
        const auto history = settings+"/"+stem+".projecthist";
        const QFileInfo item(history);
        if ((item.exists() || item.isSymLink()) && !ordinary(history,false)) return false;
    }
    const auto workLog = settings+"/EventsLog";
    if ((QFileInfo::exists(workLog) || QFileInfo(workLog).isSymLink()) && !directory(workLog)) return false;
    app.SetWorkDirectory((settings+"/").toLocal8Bit().constData());
    ini = iniFile;
    log = logs+"/";
    return true;
}
}
