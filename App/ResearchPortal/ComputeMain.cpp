#include "ComputeConfig.h"
#include "SharedProject.h"
#include "ComputeProtocol.h"
#include "RunFiles.h"

#include <QCommandLineParser>
#include <QCoreApplication>
#include <QDir>
#include <QJsonDocument>
#include <QLockFile>
#include <QUuid>
#include <cstdio>

using namespace NMSDK::portal;

namespace {
int fail(const char* message)
{
    std::fprintf(stderr,"%s\n",message);
    return 2;
}

bool inside(const QString& path, const QString& base)
{
#ifdef Q_OS_WIN
    constexpr auto compare = Qt::CaseInsensitive;
#else
    constexpr auto compare = Qt::CaseSensitive;
#endif
    return path.compare(base,compare) == 0 || path.startsWith(base + '/',compare);
}

// An endpoint and a build can be reused for a different empty store. Retain
// the identity with the queues, across restarts and address changes.
bool workspaceIdentity(const QString& path, const QString& machine, const QString& project,
                       QByteArray& data, bool allowCreate)
{
    QFileInfo file(path);
    if (file.isSymbolicLink() || file.isJunction() || file.isShortcut()) return false;
    if (!file.exists()) {
        if (!allowCreate) return false;
        const auto id = QUuid::createUuid().toString(QUuid::WithoutBraces);
        const auto record = compact({{"version",1},{"workspaceId",id},{"machine",machine},{"project",project}});
        QString error;
        if (!atomicWrite(path,record,error)) return false;
    }
    data = readLimited(path,1024);
    const auto item = QJsonDocument::fromJson(data).object();
    return item.size() == 4 && item.value("version") == 1 && data == compact(item) &&
           item.value("machine") == machine && item.value("project") == project &&
           designer::validUuid(item.value("workspaceId"));
}

class ComputeService {
public:
    network::Service settings;
    QString engine, projectPath, markerPath, workspaceId;
    QByteArray marker;
    QJsonObject profile, project;
    network::SharedProject runs;

    QJsonObject receive(const QString& member, const QByteArray& data)
    {
        const auto call = QJsonDocument::fromJson(data).object();
        const auto query = call.value("query").toObject();
        const auto version = network::envelopeVersion(query);
        if (call.size() != 6 || call.value("version").toInt() != version || compact(call) != data ||
            !network::request(query) || query.value("action") == "listServers")
            return network::refuse("invalid_server_reply");
        if (member.isEmpty() || call.value("member") != member) return network::refuse("access_denied");
        if (readLimited(markerPath,1024) != marker || call.value("machine") != settings.machine || call.value("engineSha256") != profile.value("engineSha256") ||
            fileDigest(engine) != profile.value("engineSha256").toString())
            return network::refuse("server_changed");
        // Compare the entire normalized closure, never consume a remote path,
        // class registration command, program, or unverified XML.
        if (network::projectBundle(projectPath) != project) return network::refuse("project_changed");
        auto expected = project;
        QJsonObject received;
        if (version > 1) {
            const auto files = selectedFig5Files(project.value("files").toObject(),query.value("ns").toInt(),version == 3);
            if (files.isEmpty()) return network::refuse("project_changed");
            expected.insert("files",files);
            received = call.value("project").toObject().value("files").toObject();
        }
        if (call.value("project") != expected) return network::refuse("project_changed");
        const auto status = network::inspection(query,profile,member,settings.machine,digest(compact(project)),workspaceId);
        if (query.value("action") == "inspectServer") return status;
        if (query.value("binding") != status.value("binding")) return network::refuse("server_changed");
        if (!status.value("compatible").toBool()) return network::refuse("incompatible");
        auto result = runs.handle(member,query,received);
        if (result.value("ok").toBool()) {
            result.insert("server",status.value("server"));
            result.insert("binding",status.value("binding"));
        }
        if (!network::validReply(query,result)) return network::refuse(
            network::mutates(query) ? "outcome_unknown" : "invalid_server_reply");
        return result;
    }
};
} // namespace

int main(int argc, char** argv)
{
    QCoreApplication app(argc, argv);
    app.setApplicationName("NeuroModelerCompute");
    QCommandLineParser parser;
    parser.setApplicationDescription("NeuroModeler project compute server\nPortal guide: #help/service-start/compute");
    parser.addHelpOption();
    parser.addOption({"config","Absolute path to the service configuration.","file"});
    parser.addOption({"console","Absolute path to the approved console executable.","file"});
    parser.addOption({"fig5","Approved Fig5 input directory.","directory"});
    parser.addOption({"workspace","Existing private service directory.","directory"});
    parser.process(app);
    if (!parser.positionalArguments().isEmpty()) parser.showHelp(2);
    for (const auto* key : {"config","console","fig5","workspace"}) {
        const auto name = QDir::fromNativeSeparators(parser.value(key));
        if (parser.values(key).size() != 1 || !QDir::isAbsolutePath(name) || name.startsWith("//") ||
            !QFileInfo(name).isNativePath()) parser.showHelp(2);
    }
    ComputeService service;
    if (!network::serverSettings(parser.value("config"), service.settings))
        return fail("Invalid compute configuration");
    service.engine = QFileInfo(parser.value("console")).canonicalFilePath();
    if (!QFileInfo(service.engine).isFile() || !QFileInfo(service.engine).isExecutable())
        return fail("Missing console");
    service.projectPath = QDir(parser.value("fig5")).canonicalPath();
    const auto workspace = QDir(parser.value("workspace")).canonicalPath();
    if (service.projectPath.isEmpty() || workspace.isEmpty() || QDir(workspace).isRoot() ||
        inside(workspace, service.projectPath) || inside(service.projectPath, workspace) ||
        inside(service.engine, workspace)) return fail("Expected separate compute and Fig5 directories");
    QLockFile lock(workspace + "/compute.lock");
    lock.setStaleLockTime(0);
    if (!lock.tryLock(0)) return fail("Compute workspace is busy");
    service.project = network::projectBundle(service.projectPath);
    if (service.project.isEmpty()) return fail("Unrecognized Fig5 project");
    service.profile = network::inspectProfile(service.engine, workspace);
    if (service.profile.isEmpty()) return fail("Console registry check failed");
    const SharedFig5 context{{},service.settings.machine,digest(compact(service.project)),
                             digest(compact(service.profile)),service.profile.value("engineSha256").toString()};
    // Opening a queue can resume a worker. Verify an existing workspace
    // before touching any queue. A legacy store without a marker gets its
    // first identity only after all stored queues have been accepted.
    service.markerPath = workspace + "/project-identity.json";
    const QFileInfo marker(service.markerPath);
    const bool legacy = !marker.exists() && !marker.isSymbolicLink() && !marker.isJunction() && !marker.isShortcut();
    if (!legacy && !workspaceIdentity(service.markerPath,service.settings.machine,
                                      context.projectSha256,service.marker,false))
        return fail("Cannot verify compute workspace identity");
    QString error;
    if (!service.runs.open(workspace,service.engine,service.projectPath,context,error)) {
        if (!error.isEmpty()) std::fprintf(stderr,"Queue check failed: %s\n",qPrintable(error));
        return fail("Cannot open a project queue with the selected build");
    }
    if (legacy ? !workspaceIdentity(service.markerPath,service.settings.machine,context.projectSha256,service.marker,true)
               : readLimited(service.markerPath,1024) != service.marker)
        return fail("Cannot verify compute workspace identity");
    service.workspaceId = QJsonDocument::fromJson(service.marker).object().value("workspaceId").toString();
    network::Transport transport;
    const auto& cfg = service.settings;
    if (!transport.listen(cfg.identity, cfg.address, cfg.port, cfg.members,
                          [&service](const QString& member, const QByteArray& data, network::Answer reply) {
        reply(compact(service.receive(member,data)));
    })) return fail("Cannot open the configured compute endpoint");
    std::printf("READY %u\n", unsigned(transport.port()));
    std::fflush(stdout);
    return app.exec();
}
