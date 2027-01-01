#include "ComputeClient.h"
#include "RunFiles.h"
#include <QJsonDocument>
#include <QNetworkInterface>

namespace NMSDK::portal::network {
namespace {
QString reason(Failure failure)
{
    switch (failure) {
    case Failure::None: return {};
    case Failure::Timeout: return "server_timeout";
    case Failure::Identity: return "server_identity";
    case Failure::Protocol: return "invalid_server_reply";
    case Failure::Unavailable: return "server_unavailable";
    }
    return "server_unavailable";
}

// Fail closed if there is no usable local interface to compare with.
// An external address does not establish physical machine identity.
bool externalAddress(const QHostAddress& address)
{
    bool ipv4 = false;
    const auto mapped = address.toIPv4Address(&ipv4);
    if (address.isNull() || address.isLoopback() || (ipv4 && (mapped >> 24) == 127)) return false;
    bool usable = false;
    for (const auto& local : QNetworkInterface::allAddresses()) {
        if (address.isEqual(local,QHostAddress::TolerantConversion)) return false;
        if (!local.isNull() && !local.isLoopback() && local.protocol() == address.protocol()) usable = true;
    }
    return usable;
}

bool matchesInspection(const QJsonObject& command, const QJsonObject& response,
                       const Peer& peer, const QString& project)
{
    const auto missing = response.value("missing").toArray();
    QJsonObject classes;
    for (const auto* key : {"NArticleNeuron","NPGenerator","UStatisticDoubleMatrix"})
        classes.insert(key, !missing.contains(key));
    const QJsonObject profile{{"version",1},{"classes",classes},{"engineSha256",peer.engine},
                              {"qt",response.value("qt")},{"platform",response.value("platform")}};
    return response == inspection(command, profile, peer.member, peer.machine, project,
                                  response.value("workspaceId").toString());
}
} // namespace

bool Client::open(const QString& path, const QString& project)
{
    inspected_.clear();
    project_ = project;
    Identity identity;
    return clientSettings(path, identity, peers_, directory_) && transport_.client(identity);
}

void Client::handle(const QJsonObject& command, Reply reply)
{
    if (command.value("action") == "listServers") return reply(directory_);
    const auto target = peers_.constFind(command.value("server").toString());
    if (target == peers_.constEnd()) return reply(refuse("unknown_server"));
    const auto peer = target.value();
    if (command.value("action") == "courseServer") {
        const bool remote = externalAddress(peer.destination.address);
        return handle({{"action","inspectServer"},{"server",command.value("server")}},
                      [reply,peer,remote](QJsonObject result) {
            if (result.value("ok") == true)
                result.insert("externalAddress",remote && externalAddress(peer.destination.address));
            reply(result);
        });
    }
    // A submitted run belongs to the checked server revision. Editing the
    // workstation copy must not prevent a lookup, pause, resume or download.
    // Always read the current files for an inspection or a new submission.
    const auto server = command.value("server").toString();
    const auto action = command.value("action");
    const auto pinned = inspected_.constFind(server);
    const bool bound = pinned != inspected_.constEnd() && command.value("binding") == pinned->binding;
    const bool existing = bound && action != "projectStart" && action != "inspectServer";
    const auto project = existing ? pinned->bundle : projectBundle(project_);
    if (bound && action == "projectStart" && project != pinned->bundle)
        return reply(refuse("local_project_changed"));
    if (project.isEmpty()) return reply(refuse("project_changed"));
    const auto version = envelopeVersion(command);
    auto payload = project;
    if (version > 1) {
        const auto files = selectedFig5Files(project.value("files").toObject(),command.value("ns").toInt(),version == 3);
        if (files.isEmpty()) return reply(refuse("project_changed"));
        payload.insert("files",files);
    }
    const auto data = compact({{"version",version},{"machine",peer.machine},{"member",peer.member},
                               {"engineSha256",peer.engine},{"project",payload},{"query",command}});
    transport_.send(peer.destination, data, [this,reply,command,peer,project,server](Failure failure, QByteArray body, bool sent) {
        const auto uncertain = sent && mutates(command);
        if (failure != Failure::None) return reply(refuse(uncertain ? QStringLiteral("outcome_unknown") : reason(failure)));
        const auto response = QJsonDocument::fromJson(body).object();
        if (body != compact(response) || !validReply(command, response))
            return reply(refuse(uncertain ? "outcome_unknown" : "invalid_server_reply"));
        if (command.value("action") == "inspectServer" && response.value("ok") == true) {
            if (!matchesInspection(command, response, peer, digest(compact(project))))
                return reply(refuse("server_changed"));
            if (response.value("compatible") == true)
                inspected_.insert(server,InspectedProject{response.value("binding").toString(),project});
            else
                inspected_.remove(server);
        }
        reply(response);
    });
}
} // namespace NMSDK::portal::network
