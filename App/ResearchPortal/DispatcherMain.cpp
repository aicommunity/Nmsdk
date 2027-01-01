#include "SetupChannel.h"
#include "RunQueue.h"
#include "ComputeClient.h"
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
bool inside(const QString& path,const QString& parent)
{
#ifdef Q_OS_WIN
    constexpr auto compare=Qt::CaseInsensitive;
#else
    constexpr auto compare=Qt::CaseSensitive;
#endif
    return path.compare(parent,compare)==0 || path.startsWith(parent+"/",compare);
}

int fail(const QString& message)
{
    std::fprintf(stderr, "%s\n", qPrintable(message));
    return 1;
}

// A local connection represents exactly one command. Only the dispatcher can
// choose the executable and source project. Neither path travels through IPC.
void serve(QLocalSocket* client, RunQueue& queue, DesktopDirectory& desktops,
           DesignerOpening& openings, IrisSeries& irisRuns, network::Client& computes)
{
    client->setReadBufferSize(4097);
    QObject::connect(client,&QLocalSocket::disconnected,client,&QObject::deleteLater);
    auto* expiry = new QTimer(client);
    expiry->setSingleShot(true);
    QObject::connect(expiry,&QTimer::timeout,client,[client] {client->abort();});
    expiry->start(5000);
    const auto receive = [&queue,&desktops,&openings,&irisRuns,&computes,client,expiry] {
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
        if (network::portalRequest(command)) {
            expiry->start(network::socketTimeoutMs);
            return computes.handle(command,reply);
        }
        if (iris::request(command)) {
            expiry->start(iris::socketLifetimeMs);
            return irisRuns.process(command,reply);
        }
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
    parser.setApplicationDescription("NeuroModeler single-workspace background dispatcher\nPortal guide: #help/service-start/dispatcher");
    parser.addHelpOption();
    parser.addOption({"workspace","Local working directory containing queue and snapshots.","folder"});
    parser.addOption({"console","Absolute path to NeuroModelerConsole.","executable"});
    parser.addOption({"gui","Enable opening independent copies with this absolute NeuroModeler path.","executable"});
    parser.addOption({"servers","Local configuration for explicitly selected compute servers.","file"});
    parser.addOption({"iris2022","Enable independent runs of the approved Iris2022 profile.","folder"});
    parser.addOption({"fig5","Approved Fig5 input directory containing project.ini.","folder"});
    parser.addOption({"data-dir","Approved archive directory.","folder",
                      QCoreApplication::applicationDirPath() + "/data"});
    QCommandLineOption managed("setup-session","Use private setup control pipes.");
    managed.setFlags(QCommandLineOption::HiddenFromHelp);
    parser.addOption(managed);
    parser.process(app);
    const bool controlled=parser.isSet(managed);
    if (controlled && !NMSDK::portal::SetupChannel::valid()) return 64;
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
    QString irisProfile;
    if (parser.isSet("iris2022")) {
        const auto path=QDir::fromNativeSeparators(parser.value("iris2022"));
        irisProfile=QDir(path).canonicalPath();
        if (parser.values("iris2022").size()!=1 || !QDir::isAbsolutePath(path) ||
            irisProfile.isEmpty() || path.startsWith("//") || irisProfile.startsWith("//") ||
            !QFileInfo(irisProfile).isDir() || QDir(irisProfile).isRoot())
            return fail("Invalid Iris2022 source");
    }
    // Validate the first existing ancestor before creating any directories.
    auto parent=QDir::cleanPath(folder.absolutePath());
    while (!QFileInfo::exists(parent)) {
        const auto next=QFileInfo(parent).absolutePath();
        if (next==parent) return fail("Cannot resolve workspace");
        parent=next;
    }
    parent=QDir(parent).canonicalPath();
    if (parent.isEmpty() || inside(parent,project) || (!irisProfile.isEmpty() && inside(parent,irisProfile)))
        return fail("Workspace must be separate from the source project");
    if (!folder.mkpath(".") || folder.isRoot()) return fail("Cannot open workspace");
    const auto workspace = folder.canonicalPath();
    if (workspace.isEmpty() || inside(workspace,project) ||
        (!irisProfile.isEmpty() && (inside(workspace,irisProfile) || inside(irisProfile,workspace))))
        return fail("Workspace must be separate from the source project");
    PilotArchiveData archives;
    QString error;
    if (!PilotDataReader::readAll(parser.value("data-dir"), archives, error)) return fail(error);
    const auto reference = QJsonDocument::fromJson(archives.fig5).object().value("samples").toArray();
    if (reference.size() != 3200) return fail("Invalid reference");
    network::Client computes;
    if (parser.isSet("servers") && (parser.values("servers").size() != 1 ||
        !computes.open(parser.value("servers"),project))) return fail("Invalid or unsupported compute server configuration");
    RunQueue queue(workspace,executable.canonicalFilePath(),project,reference);
    if (!queue.open(error,controlled)) {
        if (controlled && error=="Manual dispatcher start required") {
            std::puts("QUEUE_PENDING");
            std::fflush(stdout);
        }
        return fail(error);
    }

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
        while (auto* connection = server.nextPendingConnection()) serve(connection,queue,desktops,openings,irisRuns,computes);
    });
    SetupChannel stop;
    if (controlled) stop.watch([&]{
        if (!queue.safeToClose() || openings.opening() || irisRuns.pending()) return stop.reply(false);
        // Inspect Iris on its own thread. Recheck all writers on the event loop
        // before closing the endpoint, to include arrivals during the read.
        irisRuns.process({{"action","irisStatus"}},[&](const QJsonObject& response) {
            const auto state=response.value("run").toObject().value("state").toString();
            const auto idle=response.value("ok").toBool() && !iris::active(state) &&
                !irisRuns.pending() && !openings.opening() && queue.safeToClose();
            if (idle) server.close();
            stop.reply(idle);
        });
    });
    std::printf("READY\n");
    std::fflush(stdout);
    return app.exec();
}
