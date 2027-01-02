// Read project descriptions with the desktop Markdown widget, without opening a project.
#include "UMarkdownViewerWidget.h"

#include <QApplication>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QTextBrowser>
#include <cstdio>

int main(int argc, char **argv)
{
    qputenv("QT_QPA_PLATFORM", "offscreen");
    QApplication app(argc, argv);
    if (app.arguments().size() != 2 || app.platformName() != "offscreen") return 2;
    QFile input(app.arguments().at(1));
    if (!input.open(QIODevice::ReadOnly)) return 3;
    const auto pages = QJsonDocument::fromJson(input.readAll()).array();
    if (pages.isEmpty()) return 4;
    UMarkdownViewerWidget viewer;
    auto *browser = viewer.findChild<QTextBrowser*>();
    if (!browser || !browser->isReadOnly()) return 5;
    int loaded = 0;
    QString last;
    QObject::connect(&viewer, &UMarkdownViewerWidget::documentLoaded, [&](const QString &file) {
        ++loaded;
        last = file;
    });
    viewer.show();
    int titles = 0;
    for (const auto &entry : pages) {
        const auto row = entry.toObject();
        const auto file = row.value("path").toString();
        const auto title = row.value("title").toString();
        viewer.clear();
        const int before = loaded;
        if (!viewer.loadMarkdownFromFile(file) || loaded != before + 1 || last != file) return 6;
        const auto text = browser->toPlainText().trimmed();
        if (text.isEmpty() || text.contains(QChar::ReplacementCharacter) ||
            (!title.isEmpty() && !text.startsWith(title))) {
            std::fprintf(stderr, "Unreadable project description %d\n", loaded);
            return 7;
        }
        if (!title.isEmpty()) ++titles;
    }
    const QJsonObject result{{"qt", QString::fromLatin1(qVersion())}, {"read", loaded}, {"titles", titles}};
    std::puts(QJsonDocument(result).toJson(QJsonDocument::Compact).constData());
    return 0;
}
