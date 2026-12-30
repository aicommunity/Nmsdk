#include "DesignerOpening.h"
#include "DesignerOpening.protocol.h"
#include "RunFiles.h"

#include <QDateTime>
#include <QDir>
#include <QJsonDocument>
#include <QProcess>
#include <QRunnable>
#include <utility>

namespace NMSDK::portal {
namespace {
constexpr qint64 startupMs=20000;
constexpr qint64 maxReceiptBytes=1024;

bool directory(const QString& path)
{
    const QFileInfo f(path);
    return f.isDir() && !f.isSymbolicLink() && !f.isJunction() && !f.isShortcut();
}

QJsonObject error(const QString& code)
{
    return {{"ok",false},{"error",code}};
}

QJsonObject status(const QString& command,const QString& phase)
{
    return {{"ok",true},{"command",command},{"phase",phase}};
}

bool save(const QString& path,const QJsonObject& receipt)
{
    QString message;
    const auto bytes=compact(receipt);
    return atomicWrite(path,bytes,message) && readLimited(path,maxReceiptBytes)==bytes;
}

bool valid(const QJsonObject& receipt,const QString& command)
{
    const auto created=receipt.value("created").toString();
    const auto pid=receipt.value("pid").toString();
    const auto issue=receipt.value("error").toString();
    return receipt.size()==6 && receipt.value("version")==1 && receipt.value("command")==command &&
        designer::validUuid(receipt.value("opening")) && receipt.value("opening")!=command &&
        created.toLongLong()>0 && QString::number(created.toLongLong())==created &&
        receipt.value("error").isString() && receipt.value("pid").isString() &&
        (pid.isEmpty() ? (issue.isEmpty() || issue=="open_failed" || issue=="storage_failed" ||
                          issue=="invalid_source") : (designer::validId(pid) && issue.isEmpty()));
}

void launch(const QString& key,const QString& folder,const QString& path,
            const QString& project,const QString& executable)
{
    const auto marker=QUuid::createUuid().toString(QUuid::WithoutBraces);
    QJsonObject record{{"version",1},{"command",key},{"opening",marker},
        {"created",QString::number(QDateTime::currentMSecsSinceEpoch())},{"pid",""},{"error",""}};
    const auto reject=[&](const QString& reason) {
        record["error"]=reason;
        save(path,record);
    };
    const auto copy=folder+"/Fig5";
    QString code;
    if (!copyOriginalFig5(project,copy,code)) return reject(code);

    // Persist intent before creating the process. A failure to save its PID
    // afterwards leaves the command in doubt. Never repeat the side effect.
    if (!save(path,record)) return;
    QProcess gui;
    gui.setProgram(executable);
    gui.setArguments({"--portal-open",marker,"--scenario","designer","--config",copy+"/project.ini"});
    gui.setWorkingDirectory(folder);
    gui.setStandardInputFile(QProcess::nullDevice());
    gui.setStandardOutputFile(folder+"/gui.log");
    gui.setStandardErrorFile(folder+"/gui-error.log");
    qint64 pid=0;
    if (!gui.startDetached(&pid)) return reject("open_failed");
    if (pid<=0) return;
    record["pid"]=QString::number(pid);
    save(path,record);
}
} // namespace

DesignerOpening::DesignerOpening(const QString& workspace,const QString& executable,const QString& project)
    : root_(workspace+"/designers"), executable_(executable), project_(project)
{
    pool_.setMaxThreadCount(2);
}

void DesignerOpening::handle(QObject* client,const DesktopDirectory& desktops,const QJsonObject& command,
                             DesktopDirectory::Reply reply)
{
    if (!opening::request(command)) return reply(error("open_unavailable"));
    const auto key=command.value("command").toString();
    if (pending_.contains(key)) return reply(status(key,"starting"));
    const auto folder=root_+"/"+key;
    const auto path=folder+"/status.json";
    const bool read=command.value("action")=="openStatus";
    if (QFileInfo::exists(root_) && !directory(root_)) return reply(error("storage_failed"));
    if (QFileInfo::exists(folder)) {
        // Never reconstruct a new launch from a missing or damaged receipt.
        if (!directory(folder)) return reply(error("storage_failed"));
        const auto bytes=readLimited(path,maxReceiptBytes);
        const auto record=QJsonDocument::fromJson(bytes).object();
        if (!valid(record,key) || bytes!=compact(record)) return reply(error("storage_failed"));
        const auto issue=record.value("error").toString();
        if (!issue.isEmpty()) return reply(error(issue));
        const auto pid=record.value("pid").toString();
        if (pid.isEmpty()) return reply(status(key,"unconfirmed"));
        const auto created=record.value("created").toString().toLongLong();
        desktops.confirmOpening(client,pid,record.value("opening").toString(),
            [reply=std::move(reply),key,pid,created](const QString& id) {
                if (id.isEmpty()) {
                    const auto elapsed=QDateTime::currentMSecsSinceEpoch()-created;
                    return reply(status(key,elapsed>=0 && elapsed<startupMs ? "starting" : "unconfirmed"));
                }
                auto response=status(key,"ready");
                response.insert("id",id);
                response.insert("pid",pid);
                reply(response);
            });
        return;
    }
    if (read) return reply(error("open_missing"));
    if (executable_.isEmpty()) return reply(error("gui_disabled"));
    if (!desktops.available()) return reply(error("open_unavailable"));
    if (desktops.full(int(pending_.size()))) return reply(error("open_limit"));
    if ((!directory(root_) && !QDir().mkdir(root_)) || !directory(root_) ||
        !QDir().mkdir(folder) || !directory(folder)) return reply(error("storage_failed"));

    // The directory, not the HTTP connection, owns the command. Do not
    // stall other requests during the verified copy or detached launch.
    pending_.insert(key);
    pool_.start(QRunnable::create([this,key,folder,path,project=project_,program=executable_] {
        launch(key,folder,path,project,program);
        QMetaObject::invokeMethod(this,[this,key]{ pending_.remove(key); },Qt::QueuedConnection);
    }));
    reply(status(key,"starting"));
}

} // namespace NMSDK::portal
