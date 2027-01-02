#pragma once

#include <QElapsedTimer>
#include <QJsonArray>
#include <QJsonObject>
#include <QLockFile>
#include <QObject>
#include <QProcess>
#include <QTimer>

#include "RunFiles.h"
#include "DesktopDirectory.h"
#include <optional>
#include <vector>

namespace NMSDK::portal {

// Provided by the authenticated compute service, never by the client.
struct SharedFig5 {
    QString member, machine, projectSha256, profileSha256, engineSha256;
};

// Single writer, on the dispatcher's event loop. A launched console is independent
// of the lifetime of the dispatcher, portal and all browser tabs.
class RunQueue final : public QObject {
public:
    RunQueue(QString workspace, QString executable, QString fig5, QJsonArray reference,
             std::optional<SharedFig5> shared = std::nullopt);
    bool open(QString& error, bool requireManualResume = false);
    bool safeToClose() const;
    QString fingerprint() const { return queueId(); }
    void handle(DesktopDirectory& desktops, const QJsonObject& command, DesktopDirectory::Reply reply);
    // The service checks ownership and approves the parent before a new submission.
    [[nodiscard]] QJsonObject sharedCommand(const QJsonObject& command, const QJsonObject& files = {});

private:
    void tick();
    void inspect(QJsonObject& row, QString& error);
    void recordError(QJsonObject& row, const QString& error);
    void validate(QJsonObject& row, const ExperimentRecord& job, QString& error);
    void launch(QJsonObject& row, const ExperimentRecord& job, QString& error);
    bool readRequest(const QJsonObject& row, ExperimentRecord& job, QString& error,
                     BackgroundReplay* replay = nullptr) const;
    bool approvalFor(const QJsonObject& row, QJsonObject& approval, QString& error) const;
    QJsonObject prepareReplay(const QJsonObject& request, Interface origin, QJsonObject& row) const;
    bool acceptReceipt(QJsonObject& row, const ExperimentRecord& job, QByteArray& trace, QString& error,
                       ExperimentRecord* verified = nullptr);
    bool persist(const QJsonArray& rows, const QJsonObject& commands, QString& error);
    bool replace(int index, const QJsonObject& row, QString& error);
    QString folder(const QJsonObject& row) const;
    QJsonObject result(int index);
    QJsonObject list() const;
    QString queueId() const;
    bool sameRequest(const QJsonObject& row, const ExperimentRecord& job, const QString& sha) const;
    void submitDesigner(DesktopDirectory& desktops, const QJsonObject& request, Interface origin,
                        DesktopDirectory::Reply reply);
    QJsonObject change(const QJsonObject& request, Interface origin, const QJsonObject& source = {},
                       const QJsonObject& files = {});
    struct Pending {
        QJsonObject request;
        Interface origin;
        std::vector<DesktopDirectory::Reply> replies;
    };
    QMap<QString,Pending> captures_;
    bool recheck_ = true;
    const QString workspace_, executable_, fig5_;
    const QJsonArray reference_;
    const std::optional<SharedFig5> shared_;
    QLockFile lock_;
    QTimer timer_;
    QProcess validator_;
    QElapsedTimer checking_;
    QJsonArray rows_;
    QJsonObject commands_;
    QString owner_, machine_, storageError_;
};

} // namespace NMSDK::portal
