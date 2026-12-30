#include "ComputeClient.h"
#include "RunFiles.h"
#include <QJsonDocument>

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
    const auto project = projectBundle(project_);
    if (project.isEmpty()) return reply(refuse("project_changed"));
    const auto projectId = digest(compact(project));
    const auto data = compact({{"version",1},{"machine",peer.machine},{"member",peer.member},
                               {"engineSha256",peer.engine},{"project",project},{"query",command}});
    transport_.send(peer.destination, data, [reply,command,peer,projectId](Failure failure, QByteArray body, bool sent) {
        const auto uncertain = sent && mutates(command);
        if (failure != Failure::None) return reply(refuse(uncertain ? QStringLiteral("outcome_unknown") : reason(failure)));
        const auto response = QJsonDocument::fromJson(body).object();
        if (body != compact(response) || !validReply(command, response))
            return reply(refuse(uncertain ? "outcome_unknown" : "invalid_server_reply"));
        if (command.value("action") == "inspectServer" && !validError(response) &&
            !matchesInspection(command, response, peer, projectId))
            return reply(refuse("server_changed"));
        reply(response);
    });
}
} // namespace NMSDK::portal::network
