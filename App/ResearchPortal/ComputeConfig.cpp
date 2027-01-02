#include "ComputeConfig.h"
#include "ComputeProtocol.h"
#include "RunFiles.h"

#include <QDir>
#include <QJsonDocument>
#include <QProcess>
#include <QTemporaryDir>

namespace NMSDK::portal::network {
namespace {
int fields(const QJsonValue& value)
{
    int count = 0;
    if (value.isObject()) {
        const auto obj = value.toObject();
        count = obj.size();
        for (auto v : obj) count += fields(v);
    } else if (value.isArray()) {
        for (auto v : value.toArray()) count += fields(v);
    }
    return count;
}

QJsonObject settings(const QString& file, Identity& identity)
{
    if (!QDir::isAbsolutePath(file)) return {};
    const auto bytes = readLimited(file, 64*1024);
    const auto root = QJsonDocument::fromJson(bytes).object();
    const auto local = root.value("identity").toObject();
    if (root.value("version").toInt() != 1 || local.size() != 3) return {};
    // Reject duplicate keys that the Qt JSON reader would otherwise collapse,
    // including duplicates inside individual member and endpoint descriptors.
    int keys = 0;
    bool quoted = false, escaped = false;
    for (const char c : bytes) {
        if (escaped) escaped = false;
        else if (c == '\\' && quoted) escaped = true;
        else if (c == '"') quoted = !quoted;
        else if (!quoted && c == ':') ++keys;
    }
    if (fields(root) != keys) return {};
    identity = {local.value("authority").toString(), local.value("certificate").toString(),
                local.value("key").toString()};
    return root;
}

bool endpoint(const QJsonObject& value, QHostAddress& address, quint16& port, bool ephemeral)
{
    const auto host = value.value("address").toString();
    const auto number = value.value("port").toInt(-1);
    if (!address.setAddress(host) || address.toString() != host ||
        number < (ephemeral ? 0 : 1) || number > 65535 ||
        address == QHostAddress::AnyIPv4 || address == QHostAddress::AnyIPv6 ||
        address.isMulticast() || !address.scopeId().isEmpty() || address == QHostAddress::Broadcast) return false;
    port = quint16(number);
    return true;
}
} // namespace

bool clientSettings(const QString& path, Identity& identity, QHash<QString,Peer>& peers, QJsonObject& directory)
{
    const auto root = settings(path, identity);
    const auto servers = root.value("servers").toArray();
    if (root.size() != 3 || servers.isEmpty() || servers.size() > 32) return false;
    QJsonArray rows;
    for (const auto& entry : servers) {
        const auto item = entry.toObject();
        const auto key = item.value("id").toString();
        const auto pin = item.value("certificateSha256").toString();
        Peer peer;
        peer.machine = item.value("machine").toString();
        peer.member = item.value("member").toString();
        peer.engine = item.value("engineSha256").toString();
        if (item.size() != 8 || peers.contains(key) || !validNumber(peer.machine) ||
            !validNumber(peer.member) || !sha256(peer.engine) || !sha256(pin) ||
            !endpoint(item, peer.destination.address, peer.destination.port, false)) return false;
        peer.destination.certificateSha256 = pin.toLatin1();
        peers.insert(key, peer);
        rows.append(QJsonObject{{"id",key},{"title",item.value("title")}});
    }
    directory = {{"ok",true},{"servers",rows}};
    return validReply({{"action","listServers"}}, directory);
}

bool serverSettings(const QString& path, Service& service)
{
    const auto root = settings(path, service.identity);
    const auto members = root.value("members").toArray();
    service.machine = root.value("machine").toString();
    if (root.size() != 6 || !validNumber(service.machine) || members.isEmpty() || members.size() > 64 ||
        !endpoint(root, service.address, service.port, true)) return false;
    for (const auto& value : members) {
        const auto item = value.toObject();
        const auto pin = item.value("certificateSha256").toString();
        const auto member = item.value("member").toString();
        // One person may use more than one explicitly provisioned certificate.
        if (item.size() != 2 || !validNumber(member) || !sha256(pin) ||
            service.members.contains(pin.toLatin1())) return false;
        service.members.insert(pin.toLatin1(), member);
    }
    return true;
}

QJsonObject projectBundle(const QString& folder)
{
    const auto files = portableFig5(folder);
    if (files.isEmpty()) return {};
    return {{"version",1},{"experiment","project:variant:Fig5Segments"},{"files",files},
            {"classes",QJsonArray{"NArticleNeuron","NPGenerator","UStatisticDoubleMatrix"}},
            {"frequencyHz",8000},{"ticks",3200},{"allowedNs",QJsonArray{2,3}}};
}

QJsonObject inspectProfile(const QString& program, const QString& workspace)
{
    QTemporaryDir dir(workspace + "/registration-XXXXXX");
    const auto engine = fileDigest(program);
    if (!dir.isValid() || engine.isEmpty()) return {};
    QProcess probe;
    probe.setWorkingDirectory(dir.path());
    probe.setStandardInputFile(QProcess::nullDevice());
    probe.setStandardOutputFile(QProcess::nullDevice());
    probe.setStandardErrorFile(QProcess::nullDevice());
    probe.start(program, {"--portal-capabilities", dir.path()});
    if (!probe.waitForStarted(5000) || !probe.waitForFinished(30000) ||
        probe.exitStatus() != QProcess::NormalExit || probe.exitCode() != 0) {
        if (probe.state() != QProcess::NotRunning) {
            probe.kill();
            probe.waitForFinished(5000);
        }
        return {};
    }
    const auto bytes = readLimited(dir.filePath("capabilities.json"), 4096);
    auto profile = QJsonDocument::fromJson(bytes).object();
    const auto classes = profile.value("classes").toObject();
    if (bytes != compact(profile) || profile.size() != 3 || profile.value("version").toInt() != 1 ||
        profile.value("engineSha256") != engine || engine != fileDigest(program) || classes.size() != 3)
        return {};
    for (const auto* key : {"NArticleNeuron","NPGenerator","UStatisticDoubleMatrix"})
        if (!classes.value(key).isBool()) return {};
#ifdef Q_OS_WIN
    profile.insert("platform","Windows");
#elif defined(Q_OS_LINUX)
    profile.insert("platform","Linux");
#else
    return {};
#endif
    profile.insert("qt",QString::fromLatin1(qVersion()));
    return profile;
}

QJsonObject inspection(const QJsonObject& query, const QJsonObject& profile, const QString& member,
                       const QString& machine, const QString& project, const QString& workspaceId)
{
    const auto classes = profile.value("classes").toObject();
    QJsonArray missing;
    for (auto i = classes.constBegin(); i != classes.constEnd(); ++i)
        if (!i.value().toBool()) missing.append(i.key());
    const auto profileId = digest(compact(profile));
    const auto binding = digest(compact({{"project",project},{"profile",profileId},{"machine",machine},
                                         {"member",member},{"workspaceId",workspaceId},{"server",query.value("server")}}));
    return {{"ok",true},{"server",query.value("server")},{"member",member},{"machine",machine},
            {"profileSha256",profileId},{"engineSha256",profile.value("engineSha256")},
            {"projectSha256",project},{"workspaceId",workspaceId},{"binding",binding},{"compatible",missing.isEmpty()},
            {"missing",missing},{"platform",profile.value("platform")},{"qt",profile.value("qt")}};
}
} // namespace NMSDK::portal::network
