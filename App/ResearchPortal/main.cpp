#include "SetupChannel.h"
#include "PilotDataReader.h"
#include "PortalServer.h"
#ifdef NMSDK_PORTAL_COMPONENTS
#include "PortalContent.h"
#endif
#include <QCommandLineParser>
#include <QCoreApplication>
#include <QFile>
#include <QCryptographicHash>
#include <QJsonDocument>
#include <QJsonObject>
#include <QRegularExpression>
#include <cstdio>
#include <utility>

using namespace NMSDK::portal;

namespace {
bool addGuide(QHash<QByteArray, Resource>& resources)
{
    const auto data = resources.value("/guide.json").body;
    const auto manual = QJsonDocument::fromJson(data).object();
    const auto images = manual.value("figures").toObject();
    if (manual.value("version") != 1 || manual.value("language") != "ru" ||
        manual.value("pages").toObject().isEmpty() || images.isEmpty()) return false;
    const QRegularExpression name("\\A[a-zA-Z0-9_-]{1,60}\\z");
    for (auto it = images.constBegin(); it != images.constEnd(); ++it) {
        if (!name.match(it.key()).hasMatch()) return false;
        const auto key = "/guide/" + it.key().toLatin1() + ".png";
        QFile source(QStringLiteral(":") + QString::fromLatin1(key));
        if (!source.open(QIODevice::ReadOnly) || source.size() > 1024*1024) return false;
        const auto body = source.readAll();
        const auto actual = QCryptographicHash::hash(body,QCryptographicHash::Sha256).toHex();
        if (!body.startsWith("\x89PNG\r\n\x1a\n") ||
            it.value().toObject().value("sha256").toString() != QString::fromLatin1(actual)) return false;
        resources.insert(key,Resource{"image/png", body});
    }
    return true;
}
} // namespace

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    QCoreApplication::setApplicationName(QStringLiteral("NeuroModelerPortal"));
    QCommandLineParser parser;
    parser.setApplicationDescription(QStringLiteral("NeuroModeler local archive and tutorial\nPortal guide: #help/service-start/portal"));
    parser.addHelpOption();
    parser.addOption({QStringLiteral("port"), QStringLiteral("Local port, 0 to choose a free port."),
                      QStringLiteral("number"), QStringLiteral("18724")});
    parser.addOption({QStringLiteral("data-dir"), QStringLiteral("Approved pilot archive directory."),
                      QStringLiteral("folder"), QCoreApplication::applicationDirPath() + "/data"});
    parser.addOption({QStringLiteral("workspace"), QStringLiteral("Connect to a separate local dispatcher."),
                      QStringLiteral("absolute-directory")});
    QCommandLineOption managed("setup-session","Use private setup control pipes.");
    managed.setFlags(QCommandLineOption::HiddenFromHelp);
    parser.addOption(managed);
    parser.process(app);
    const bool controlled=parser.isSet(managed);
    if (controlled && !NMSDK::portal::SetupChannel::valid()) return 64;
    bool valid = false;
    const auto port = parser.value("port").toUShort(&valid);
    const auto workspace = parser.value("workspace");
    if (!valid || !parser.positionalArguments().isEmpty() || parser.values("workspace").size() > 1 ||
        (parser.isSet("workspace") && workspace.isEmpty())) parser.showHelp(2);

    PilotArchiveData archives;
    QString error;
    if (!PilotDataReader::readAll(parser.value("data-dir"), archives, error)) {
        std::fprintf(stderr, "%s\n", qPrintable(error));
        return 3;
    }
    QHash<QByteArray, Resource> resources;
#ifdef NMSDK_PORTAL_COMPONENTS
    if (!loadContent(resources, !workspace.isEmpty())) {
        std::fprintf(stderr, "Invalid portal components or unavailable workspace control\n");
        return 4;
    }
#else
    QHash<QByteArray, QByteArray> types = {
        {"/guide.json", "application/json"},
        {"/index.html", "text/html"}, {"/portal.css", "text/css"},
        {"/portal.js", "text/javascript"}, {"/plot.js", "text/javascript"},
        {"/course.js", "text/javascript"},
        {"/course-model.js", "text/javascript"},
        {"/course.css", "text/css"},
        {"/course.json", "application/json"},
        {"/course-starter.json", "application/json"},
        {"/course-proof.js", "text/javascript"},
        {"/course-developer.js", "text/javascript"},
        {"/network.js", "text/javascript"}, {"/network.css", "text/css"},
        {"/guide.js", "text/javascript"}, {"/guide.css", "text/css"},
        {"/research.js", "text/javascript"},
        {"/research.css", "text/css"},
        {"/ScienceCatalog.json", "application/json"},
        {"/ScienceDecisions.json", "application/json"},
        {"/components.js", "text/javascript"},
        {"/components.css", "text/css"},
        {"/components/ComponentGuide.json", "application/json"},
        {"/components/properties.json", "application/json"},
        {"/iris.js", "text/javascript"}, {"/iris.css", "text/css"}};
    if (!workspace.isEmpty()) types.insert("/dispatch.js", "text/javascript");
    for (auto it = types.cbegin(); it != types.cend(); ++it) {
        QFile file(QStringLiteral(":/portal") + QString::fromLatin1(it.key()));
        if (!file.open(QIODevice::ReadOnly) || !file.size()) {
            std::fprintf(stderr, "Missing embedded resource %s\n", it.key().constData());
            return 4;
        }
        auto body = file.readAll();
        if (!workspace.isEmpty() && it.key() == "/index.html") {
            if (body.count("data-dispatch=\"off\"") != 1) {
                std::fprintf(stderr, "Missing or ambiguous dispatcher marker\n");
                return 4;
            }
            body.replace("data-dispatch=\"off\"", "data-dispatch=\"on\"");
        }
        resources.insert(it.key(), Resource{it.value(), body});
    }
#endif
    resources.insert("/archive/Fig5.json", Resource{"application/json", archives.fig5});
    resources.insert("/archive/Iris2022.json", Resource{"application/json", archives.iris2022});
    if (!addGuide(resources)) {
        std::fprintf(stderr, "Invalid embedded manual\n");
        return 4;
    }
    PortalServer server(std::move(resources));
    if (!server.listen(port, workspace)) {
        std::fprintf(stderr, "Local portal failed: %s\n", qPrintable(server.errorString()));
        return 5;
    }
    NMSDK::portal::SetupChannel stop;
    if (controlled) stop.watch([&]{ server.close(); stop.reply(true); });
    std::printf("%s\n", server.url().toEncoded().constData());
    std::fflush(stdout);
    return app.exec();
}
