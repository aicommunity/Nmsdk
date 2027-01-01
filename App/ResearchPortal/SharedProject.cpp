#include "SharedProject.h"
#include "RunFiles.h"
#include "ComputeProtocol.h"
#include <QDir>
#include <QFileInfo>
#include <algorithm>
#include <vector>

namespace NMSDK::portal::network {
namespace {
constexpr int maxOwners = 64;
constexpr int pageSize = 50;
const auto storage = "storage_failed";

bool ownedDirectory(const QString& path)
{
    const QFileInfo item(path);
    return item.isDir() && !item.isSymbolicLink() && !item.isJunction() && !item.isShortcut();
}
} // namespace

bool SharedProject::open(const QString& workspace, const QString& engine, const QString& project,
                         const SharedFig5& identity, QString& error)
{
    workspace_ = workspace + "/owners";
    engine_ = engine;
    project_ = project;
    identity_ = identity;
    // Do not create a queue on inspection. Resume all existing queues even
    // when an owner has since lost access to this machine.
    if (!QFileInfo::exists(workspace_)) return true;
    if (!ownedDirectory(workspace_)) return false;
    const auto entries = QDir(workspace_).entryList(QDir::AllEntries | QDir::Hidden |
                                                    QDir::System | QDir::NoDotAndDotDot);
    if (entries.size() > maxOwners) return false;
    for (const auto& owner : entries)
        if (!validNumber(owner) || !queue(owner, error)) return false;
    return true;
}

RunQueue* SharedProject::queue(const QString& owner, QString& error)
{
    const auto found = queues_.find(owner);
    if (found != queues_.end()) return found->second.get();
    if (!validNumber(owner) || queues_.size() >= maxOwners) return nullptr;
    const auto path = workspace_ + '/' + owner;
    if (!QDir().mkpath(workspace_) || !ownedDirectory(workspace_) ||
        !QDir().mkpath(path) || !ownedDirectory(path)) return nullptr;
    auto bound = identity_;
    bound.member = owner;
    auto result = std::make_unique<RunQueue>(path, engine_, project_, QJsonArray{}, bound);
    if (!result->open(error)) return nullptr;
    return queues_.emplace(owner,std::move(result)).first->second.get();
}

QJsonObject SharedProject::list(int offset)
{
    std::vector<QJsonObject> all;
    for (const auto& pair : queues_) {
        const auto result = pair.second->sharedCommand({{"action","list"}});
        if (!result.value("ok").toBool()) return refuse(storage);
        for (const auto& entry : result.value("runs").toArray()) {
            auto row = entry.toObject();
            row.remove("submission");
            row.remove("command");
            row.insert("owner",pair.first);
            all.push_back(std::move(row));
        }
    }
    std::sort(all.begin(),all.end(),[](const QJsonObject& a,const QJsonObject& b) {
        for (const auto* key : {"created","owner","id"})
            if (a.value(key) != b.value(key)) return a.value(key).toString() > b.value(key).toString();
        return false;
    });
    QJsonArray page;
    const auto total = int(all.size());
    for (int i=offset; i<qMin(offset+pageSize,total); ++i) page.append(all[i]);
    return {{"ok",true},{"total",total},{"offset",offset},{"runs",page}};
}

QJsonObject SharedProject::submit(const QString& member, const QJsonObject& query, const QJsonObject& files)
{
    const auto id = query.value("command");
    const auto local = queues_.find(member);
    bool delivered = false;
    if (local != queues_.end()) {
        const auto saved = local->second->sharedCommand({{"action","lookup"},{"command",id}});
        if (!saved.value("ok").toBool() && saved.value("error") != "unknown_command") return saved;
        delivered = saved.value("ok").toBool();
    }
    const auto parent = query.value("parentRun").toString();
    if (!delivered && !parent.isEmpty()) {
        const auto source = queues_.find(query.value("parentOwner").toString());
        if (source == queues_.end()) return refuse("parent_changed");
        const auto verified = source->second->sharedCommand({{"action","result"},{"id",parent}});
        if (!verified.value("ok").toBool() || verified.value("ns") != query.value("ns") ||
            verified.value("receiptSha256") != query.value("parentReceiptSha256")) return refuse("parent_changed");
    }
    QJsonObject command{{"action","submit"},{"experiment","project:variant:Fig5Segments"}};
    for (const auto* key : {"command","paused","ns","parentOwner","parentRun","parentReceiptSha256"})
        command.insert(key,query.value(key));
    QString error;
    if (query.contains("transfer") != !files.isEmpty()) return refuse("project_changed");
    if (!files.isEmpty()) {
        const auto hash = digest(compact(files));
        if (hash != fig5FileDigest(query.value("ns").toInt(),query.value("transfer") == "nested"))
            return refuse("project_changed");
        command.insert("filesSha256",hash);
    }
    auto* target = queue(member,error);
    // Even an acknowledged UUID must match the entire original submission.
    return target ? target->sharedCommand(command,files) : refuse(storage);
}

QJsonObject SharedProject::handle(const QString& member, const QJsonObject& query, const QJsonObject& files)
{
    if (!validNumber(member) || !request(query) || !query.contains("binding")) return refuse("invalid_command");
    const auto action = query.value("action");
    if (action == "projectStart") return submit(member,query,files);
    if (action == "projectRuns") return list(query.value("offset").toInt());
    const auto id = query.value("id");
    const auto owner = query.value("owner").toString();
    if (action == "projectResult" || action == "projectSnapshot") {
        const auto source = queues_.find(owner);
        if (source == queues_.end()) return refuse("unknown_run");
        const auto read = action == "projectResult" ? "result" : "snapshot";
        auto result = source->second->sharedCommand({{"action",read},{"id",id}});
        if (!result.value("ok").toBool()) return result;
        if (result.value("receiptSha256") != query.value("receiptSha256")) return refuse("result_unavailable");
        result.insert("owner",owner);
        return result;
    }
    const auto mine = queues_.find(member);
    if (action == "projectLookup") {
        if (mine == queues_.end()) return refuse("unknown_command");
        return mine->second->sharedCommand({{"action","lookup"},{"command",query.value("command")}});
    }
    if (member != owner) return refuse("access_denied");
    if (mine == queues_.end()) return refuse("unknown_run");
    const auto operation = action == "projectResume" ? "resume" : action == "projectPause" ? "pause" : "cancel";
    return mine->second->sharedCommand({{"action",operation},{"id",id},{"command",query.value("command")}});
}
} // namespace NMSDK::portal::network
