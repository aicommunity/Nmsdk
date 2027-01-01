#pragma once

#include <QCoreApplication>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QLibraryInfo>
#include <QStringList>
#include <QVersionNumber>

#ifdef Q_OS_WIN
#include <qt_windows.h>
#endif

namespace DeploymentChecks {

inline QString programName()
{
#ifdef Q_OS_WIN
    return QStringLiteral("NeuroModeler.exe");
#else
    return QStringLiteral("NeuroModeler");
#endif
}

inline QString platformPlugin(const QString& platform)
{
#ifdef Q_OS_WIN
    if (platform == QStringLiteral("windows"))
        return QStringLiteral("platforms/qwindows.dll");
#elif defined(Q_OS_LINUX)
    if (platform == QStringLiteral("xcb"))
        return QStringLiteral("platforms/libqxcb.so");
    if (platform == QStringLiteral("wayland"))
        return QStringLiteral("platforms/libqwayland-generic.so");
    if (platform == QStringLiteral("wayland-egl"))
        return QStringLiteral("platforms/libqwayland-egl.so");
#endif
    return {};
}

inline QStringList requiredPlugins()
{
#ifdef Q_OS_WIN
    return {platformPlugin(QStringLiteral("windows")), QStringLiteral("styles/qwindowsvistastyle.dll"),
            QStringLiteral("imageformats/qjpeg.dll"), QStringLiteral("imageformats/qgif.dll"),
            QStringLiteral("iconengines/qsvgicon.dll")};
#elif defined(Q_OS_LINUX)
    return {platformPlugin(QStringLiteral("xcb")), QStringLiteral("imageformats/libqjpeg.so"),
            QStringLiteral("imageformats/libqgif.so"), QStringLiteral("iconengines/libqsvgicon.so")};
#else
    return {};
#endif
}

// Check the actual platform module, even when a system installation offers
// another plugin with the same file name.
inline bool moduleLoaded(const QFileInfo& plugin)
{
    if (!plugin.isFile() || plugin.isSymLink())
        return false;
#ifdef Q_OS_WIN
    const auto name = plugin.fileName().toStdWString();
    HMODULE handle = GetModuleHandleW(name.c_str());
    if (!handle)
        return false;
    wchar_t path[32768];
    const DWORD n = GetModuleFileNameW(handle, path, 32768);
    return n && n < 32768 && QFileInfo(QString::fromWCharArray(path, int(n))) == plugin;
#elif defined(Q_OS_LINUX)
    QFile maps(QStringLiteral("/proc/self/maps"));
    if (!maps.open(QIODevice::ReadOnly))
        return false;
    const QByteArray suffix = QByteArray(" ") + QFile::encodeName(plugin.canonicalFilePath());
    for (const auto& entry : maps.readAll().split('\n')) {
        if (entry.endsWith(suffix))
            return true;
    }
#endif
    return false;
}

} // namespace DeploymentChecks
