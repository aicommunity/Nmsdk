#pragma once

#include <QJsonObject>
#include <QString>
#include <QThreadPool>
#include <functional>

namespace NMSDK::portal {

// Independent cold start of the fixed 2022 reconstruction. A separate local
// supervisor owns the console, even when both user interfaces are closed.
class IrisSeries final : public QObject {
public:
    IrisSeries(const QString& workspace, const QString& executable, const QString& profile,
               const QString& queue);
    void process(const QJsonObject& request, std::function<void(const QJsonObject&)> reply);
    static int supervise(const QString& folder, const QString& executable, const QString& requestHash);

    bool pending() const { return outstanding_!=0; }
private:
    QJsonObject handle(const QJsonObject& request);
    QJsonObject latest() const;
    QJsonObject submit(const QJsonObject& request);
    QJsonObject cancel(const QJsonObject& request);
    const QString root_, executable_, profile_, queue_;
    int outstanding_ = 0;
    // Join before releasing the workspace lock or destroying the reply context.
    QThreadPool pool_;
};

} // namespace NMSDK::portal
