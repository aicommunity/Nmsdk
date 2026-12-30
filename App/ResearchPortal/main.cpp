#include "PilotDataReader.h"
#include "PortalServer.h"
#include <QCommandLineParser>
#include <QCoreApplication>
#include <QFile>
#include <cstdio>
#include <utility>

using namespace NMSDK::portal;

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    QCoreApplication::setApplicationName(QStringLiteral("NeuroModelerPortal"));
    QCommandLineParser parser;
    parser.setApplicationDescription(QStringLiteral("NeuroModeler local archive and tutorial"));
    parser.addHelpOption();
    parser.addOption({QStringLiteral("port"), QStringLiteral("Local port, 0 to choose a free port."),
                      QStringLiteral("number"), QStringLiteral("18724")});
    parser.addOption({QStringLiteral("data-dir"), QStringLiteral("Approved pilot archive directory."),
                      QStringLiteral("folder"), QCoreApplication::applicationDirPath() + "/data"});
    parser.addOption({QStringLiteral("workspace"), QStringLiteral("Connect to a separate local dispatcher."),
                      QStringLiteral("absolute-directory")});
    parser.process(app);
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
    QHash<QByteArray, QByteArray> types = {
        {"/index.html", "text/html"}, {"/portal.css", "text/css"},
        {"/portal.js", "text/javascript"}, {"/plot.js", "text/javascript"},
        {"/network.js", "text/javascript"}, {"/network.css", "text/css"},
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
    resources.insert("/archive/Fig5.json", Resource{"application/json", archives.fig5});
    resources.insert("/archive/Iris2022.json", Resource{"application/json", archives.iris2022});
    PortalServer server(std::move(resources));
    if (!server.listen(port, workspace)) {
        std::fprintf(stderr, "Local portal failed: %s\n", qPrintable(server.errorString()));
        return 5;
    }
    std::printf("%s\n", server.url().toEncoded().constData());
    std::fflush(stdout);
    return app.exec();
}
