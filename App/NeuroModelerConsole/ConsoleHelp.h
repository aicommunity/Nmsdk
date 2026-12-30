#pragma once

#include <QCommandLineParser>
#include <QCoreApplication>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLocale>
#include <QRegularExpression>
#include <QUrl>
#include <iostream>
#ifdef Q_OS_WIN
#include <qt_windows.h>
#endif

namespace console_help {

inline void print(const QString& text)
{
#ifdef Q_OS_WIN
    // Do not change the user's console code page. Redirected output is UTF-8.
    const auto handle = GetStdHandle(STD_OUTPUT_HANDLE);
    DWORD mode = 0, written = 0;
    if (GetConsoleMode(handle, &mode) &&
        WriteConsoleW(handle, text.utf16(), static_cast<DWORD>(text.size()), &written, nullptr))
        return;
#endif
    std::cout << text.toUtf8().constData() << std::flush;
}

inline QString fragment(const QDir& root, const QString& key)
{
    // The local index may select an anchor, never the path or URL.
    QFile file(root.filePath(QStringLiteral("console-keys.json")));
    if (!QFileInfo(file).isFile() || !file.open(QIODevice::ReadOnly) || file.size() > 16384)
        return {};
    const auto object = QJsonDocument::fromJson(file.read(16385)).object();
    const auto entry = object.value(key).toString();
    const auto match = QRegularExpression(QStringLiteral("^console[.]html#([a-z][a-z0-9-]*)\\z")).match(entry);
    return match.captured(1);
}

inline void show(const QCommandLineParser& parser)
{
    const auto setting = qEnvironmentVariable("NMSDK_TRAINING_LANGUAGE");
    const bool russian = setting == QStringLiteral("ru") ||
        (setting.isEmpty() && QLocale::system().language() == QLocale::Russian);
    const QString preferred = russian ? QStringLiteral("ru") : QStringLiteral("en");
    QString key = QStringLiteral("--help");
    for (const auto& name : parser.optionNames()) {
        if (name == QStringLiteral("help") || name == QStringLiteral("help-all") ||
            name == QStringLiteral("h") || name == QStringLiteral("?")) continue;
        key = (name.size() == 1 ? QStringLiteral("-") : QStringLiteral("--")) + name;
        break;
    }
    const QDir app(QCoreApplication::applicationDirPath());
    // Follow UHelpWindow's installed layouts. Never take a page from the caller's working directory.
    const QStringList layouts{QStringLiteral("../../Help"), QStringLiteral("../Bin/Help"),
        QStringLiteral("../Help"), QStringLiteral("Bin/Help"), QStringLiteral("Help"),
        QStringLiteral("../Docs/Help")};
    const QStringList languages{preferred, russian ? QStringLiteral("en") : QStringLiteral("ru")};
    for (const auto& relative : layouts) {
        const QDir root(QDir::cleanPath(app.absoluteFilePath(relative)));
        for (const auto& language : languages) {
            const QFileInfo page(root.filePath(language + QStringLiteral("/console.html")));
            if (!page.isFile() || !page.isReadable()) continue;
            auto url = QUrl::fromLocalFile(page.absoluteFilePath());
            url.setFragment(fragment(root, key));
            const QString title = russian ? QStringLiteral("Откройте в браузере местную справку") :
                                            QStringLiteral("Open the local guide in a browser");
            print(title + QStringLiteral(" [") + language + QStringLiteral("]\n") +
                  url.toString(QUrl::FullyEncoded) + QStringLiteral("\n\n"));
            return;
        }
    }
    print(russian ? QStringLiteral("Файл справки console.html не найден рядом с программой.\n\n") :
                    QStringLiteral("The console.html guide is missing from this installation.\n\n"));
}

inline void beforeProcess(QCommandLineParser& parser)
{
    const auto args = QCoreApplication::arguments();
    if (!args.contains(QStringLiteral("--help")) && !args.contains(QStringLiteral("--help-all")) &&
        !args.contains(QStringLiteral("-h")) && !args.contains(QStringLiteral("-?"))) return;
    if (!parser.parse(args)) return;
    const auto names = parser.optionNames();
    if (names.contains(QStringLiteral("version")) || names.contains(QStringLiteral("v"))) return;
    if (names.contains(QStringLiteral("help")) || names.contains(QStringLiteral("help-all")) ||
        names.contains(QStringLiteral("h")) || names.contains(QStringLiteral("?")))
        show(parser);
    // Qt still handles its own help, extra Qt options, parse errors and exit status.
}

} // namespace console_help
