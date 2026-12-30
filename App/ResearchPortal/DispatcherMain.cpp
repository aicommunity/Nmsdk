#include "RunQueue.h"
#include "IrisSeries.h"
#include "IrisProtocol.h"
#include "DesktopDirectory.h"
#include "DesignerOpening.h"
#include "DesignerOpening.protocol.h"
#include "LabCommand.protocol.h"
#include "PilotDataReader.h"

#include <QCommandLineParser>
#include <QCoreApplication>
#include <QDir>
#include <QJsonDocument>
#include <QLocalServer>
#include <QLocalSocket>
#include <QTimer>
#include <QPointer>
#include <cstdio>

using namespace NMSDK::portal;

namespace {
int fail(const QString& message)
{
    std::fprintf(stderr, "%s\n", qPrintable(message));
    return 1;
}

// A local connection represents exactly one command. Only the dispatcher can
// choose the executable and source project. Neither path travels through IPC.
void serve(QLocalSocket* client, RunQueue& queue, DesktopDirectory& desktops,
           DesignerOpening& openings, IrisSeries& irisRuns)
{
    client->setReadBufferSize(4097);
    QObject::connect(client,&QLocalSocket::disconnected,client,&QObject::deleteLater);
    QTimer::singleShot(5000,client,[client] {client->abort();});
    const auto receive = [&queue,&desktops,&openings,&irisRuns,client] {
        if (client->state() != QLocalSocket::ConnectedState) return;
        if (client->bytesAvailable() > 4096) {
            client->abort();
            return;
        }
        if (!client->canReadLine()) return;
        const auto line = client->readAll();
        const auto command = QJsonDocument::fromJson(line).object();
        if (line != compact(command) + '\n') {
            client->abort();
            return;
        }
        QObject::disconnect(client, &QLocalSocket::readyRead, client, nullptr);
        // Let the reader close after consuming LF. On Windows closing a named
        // pipe at write completion can discard an unread reply.
        const auto reply = [client = QPointer<QLocalSocket>(client)](const QJsonObject& result) {
            if (!client || client->state() != QLocalSocket::ConnectedState) return;
            const auto response = compact(result) + '\n';
            if (client->write(response) != response.size()) client->abort();
        };
        if (iris::request(command)) return reply(irisRuns.handle(command));
        if (opening::request(command)) {
            openings.handle(client,desktops,command,reply);
            return;
        }
        if (command.value("action") != "capture" && desktop::validCommand(command)) {
            desktops.request(client,command,reply);
            return;
        }
        if (command.size() == 1 && command.value("action") == "instances")
            return reply(desktops.list());
        queue.handle(desktops,command,reply);
    };
    QObject::connect(client,&QLocalSocket::readyRead,client,receive);
    receive();
}
} // namespace

int main(int argc, char** argv)
{
    QCoreApplication app(argc,argv);
    QCoreApplication::setApplicationName(QStringLiteral("NeuroModelerDispatcher"));
    const auto args=app.arguments();
    if (args.size()==5 && args.at(1)=="--supervise-iris2022")
        return IrisSeries::supervise(args.at(2),args.at(3),args.at(4));
    QCommandLineParser parser;
    parser.setApplicationDescription("NeuroModeler single-workspace background dispatcher");
    parser.addHelpOption();
    parser.addOption({"workspace","Local working directory containing queue and snapshots.","folder"});
    parser.addOption({"console","Absolute path to NeuroModelerConsole.","executable"});
    parser.addOption({"gui","Enable opening independent copies with this absolute NeuroModeler path.","executable"});
    parser.addOption({"iris2022","Enable independent runs of the approved Iris2022 profile.","folder"});
    parser.addOption({"fig5","Approved Fig5 input directory containing project.ini.","folder"});
    parser.addOption({"data-dir","Approved archive directory.","folder",
                      QCoreApplication::applicationDirPath() + "/data"});
    parser.process(app);
    if (!parser.positionalArguments().isEmpty()) parser.showHelp(2);
    for (const auto* key : {"workspace","console","fig5"}) {
        const auto value = QDir::fromNativeSeparators(parser.value(key));
        if (parser.values(key).size() != 1 || !QDir::isAbsolutePath(value) || value.startsWith("//"))
            parser.showHelp(2);
    }
    const auto executable = QFileInfo(parser.value("console"));
    if (!executable.isFile() || !executable.isExecutable()) return fail("Missing console executable");
    QString gui;
    if (parser.isSet("gui")) {
        const auto path=QDir::fromNativeSeparators(parser.value("gui"));
        const QFileInfo program(path);
        gui=program.canonicalFilePath();
        if (parser.values("gui").size()!=1 || !program.isAbsolute() || path.startsWith("//") ||
            !program.isFile() || !program.isExecutable() || !program.isNativePath() ||
            gui.isEmpty() || gui.startsWith("//") || program==executable)
            return fail("Invalid GUI executable");
    }
    const auto project = QDir(parser.value("fig5")).canonicalPath();
    if (project.isEmpty() || !QFileInfo::exists(project + "/project.ini")) return fail("Missing Fig5 project");
    const QDir folder(parser.value("workspace"));
    if (!folder.mkpath(".") || folder.isRoot()) return fail("Cannot open workspace");
    const auto workspace = folder.canonicalPath();
    if (workspace.isEmpty() || workspace == project || workspace.startsWith(project + "/"))
        return fail("Workspace must be separate from the source project");

    QString irisProfile;
    if (parser.isSet("iris2022")) {
        const auto path=QDir::fromNativeSeparators(parser.value("iris2022"));
        irisProfile=QDir(path).canonicalPath();
        if (parser.values("iris2022").size()!=1 || !QDir::isAbsolutePath(path) ||
            irisProfile.isEmpty() || path.startsWith("//") || irisProfile.startsWith("//") ||
            !QFileInfo(irisProfile).isDir() || workspace==irisProfile || workspace.startsWith(irisProfile+"/"))
            return fail("Invalid Iris2022 source");
    }
    PilotArchiveData archives;
    QString error;
    if (!PilotDataReader::readAll(parser.value("data-dir"), archives, error)) return fail(error);
    const auto reference = QJsonDocument::fromJson(archives.fig5).object().value("samples").toArray();
    if (reference.size() != 3200) return fail("Invalid reference");
    RunQueue queue(workspace,executable.canonicalFilePath(),project,reference);
    if (!queue.open(error)) return fail(error);

    IrisSeries irisRuns(workspace,executable.canonicalFilePath(),irisProfile,queue.fingerprint());
    DesktopDirectory desktops;
    DesignerOpening openings(workspace,gui,project);
    QLocalServer server;
    server.setSocketOptions(QLocalServer::UserAccessOption);
    const auto name = dispatcherName(workspace);
    // Only the holder of dispatcher.lock may retire its stale local endpoint.
    QLocalServer::removeServer(name);
    if (!server.listen(name)) return fail(server.errorString());
    QObject::connect(&server,&QLocalServer::newConnection,&app,[&] {
        while (auto* connection = server.nextPendingConnection()) serve(connection,queue,desktops,openings,irisRuns);
    });
    std::printf("READY\n");
    std::fflush(stdout);
    return app.exec();
}
