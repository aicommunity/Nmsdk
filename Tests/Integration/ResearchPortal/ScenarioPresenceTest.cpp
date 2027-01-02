#include "ScenarioLauncher.h"

#include <QJsonArray>
#include <QJsonObject>
#include <QSettings>
#include <QTemporaryDir>
#include <cstdio>
#include <initializer_list>
#include <memory>
#include <stdexcept>
#include <string>

namespace {
using scenarios::ScenarioController;

#define VERIFY(expr) do { if (!(expr)) throw std::runtime_error( \
    std::string("line ") + std::to_string(__LINE__) + ": " #expr); } while (false)

struct Probe {
    explicit Probe(const QString& name) : id(name) {}
    QString id;
    QPointer<QMainWindow> window;
    int created = 0, attempts = 0, suspensions = 0, exitChecks = 0;
    bool rejectNext = false, allowExit = true, switchingObserved = true;
    bool tryNestedExit = false, lockedDuringReview = false, nestedRejected = false;
    const qint64 pid = QCoreApplication::applicationPid();
};

class Fixture final : public scenarios::IScenario {
public:
    Fixture(ScenarioController& controller, Probe& probe) : controller_(controller), probe_(probe)
    {
        ++probe_.created;
        probe_.window = &window_;
        window_.setObjectName(probe_.id);
    }

    QMainWindow* mainWindow() override { return &window_; }

    bool activate(const scenarios::ScenarioContext&) override
    {
        ++probe_.attempts;
        // Record observations inside the QAction callback. Check them after Qt returns.
        probe_.switchingObserved &= controller_.isSwitching() &&
            controller_.windowSnapshot().value("switching").toBool();
        if (probe_.rejectNext) {
            probe_.rejectNext = false;
            return false;
        }
        window_.showNormal();
        return true;
    }

    void suspend() override { ++probe_.suspensions; window_.hide(); }
    bool canExit() override
    {
        ++probe_.exitChecks;
        probe_.lockedDuringReview = controller_.isSwitching() &&
            controller_.windowSnapshot().value("switching").toBool();
        if (probe_.tryNestedExit) {
            probe_.tryNestedExit = false;
            probe_.nestedRejected = !controller_.canExit() && !controller_.start("neuron-lab");
        }
        return probe_.allowExit;
    }

private:
    ScenarioController& controller_;
    Probe& probe_;
    QMainWindow window_;
};

void checkWindows(ScenarioController& controller, const Probe& active,
                  std::initializer_list<const Probe*> activated)
{
    QApplication::processEvents();
    const auto snapshot = controller.windowSnapshot();
    VERIFY(!controller.isSwitching() && snapshot.value("switching").isBool());
    VERIFY(!snapshot.value("switching").toBool());
    VERIFY(snapshot.value("active").toString() == active.id);
    VERIFY(controller.activeWindow() == active.window.data());
    const auto windows = snapshot.value("windows").toArray();
    VERIFY(windows.size() == static_cast<int>(activated.size()));
    for (const auto* probe : activated) {
        VERIFY(probe->created == 1 && probe->window && probe->attempts > 0);
        VERIFY(probe->pid == QCoreApplication::applicationPid() && probe->pid == active.pid);
        VERIFY(probe->window->thread() == qApp->thread() && probe->window->isWindow());
        VERIFY(probe->switchingObserved);
        VERIFY(probe->window->isVisible() == (probe == &active));
        const QJsonObject expected{{"scenario", probe->id}, {"visible", probe->window->isVisible()},
                                   {"minimized", probe->window->isMinimized()}};
        VERIFY(windows.contains(expected));
    }
}

void switchViaMenu(const Probe& from, const Probe& to)
{
    VERIFY(from.window && from.window->isVisible());
    auto* menu = from.window->findChild<QMenu*>("scenarioMenu");
    VERIFY(menu);
    const auto actions = menu->findChildren<QAction*>(QStringLiteral("switch-") + to.id);
    VERIFY(actions.size() == 1 && actions.front()->isEnabled());
    actions.front()->trigger();
}

void exercise()
{
    Probe designer{"designer"}, lab{"neuron-lab"}, training{"structural-training"};
    ScenarioController controller;
    for (auto* probe : {&designer, &lab, &training}) {
        controller.registry.add({probe->id, probe->id, {}, {}, probe->id}, [&controller, probe] {
            return std::make_unique<Fixture>(controller, *probe);
        });
    }
    VERIFY(designer.pid > 0 && !controller.activeWindow());
    VERIFY(controller.windowSnapshot().value("windows").toArray().isEmpty());
    VERIFY(controller.start(designer.id));
    checkWindows(controller, designer, {&designer});
    VERIFY(!lab.created && !training.created);

    // A constructed window whose activation failed must not become a registered window.
    lab.rejectNext = true;
    VERIFY(!controller.start(lab.id));
    VERIFY(lab.created == 1 && lab.attempts == 1 && lab.switchingObserved);
    VERIFY(lab.window && !lab.window->isVisible());
    VERIFY(designer.suspensions == 1 && designer.attempts == 2);
    checkWindows(controller, designer, {&designer});

    switchViaMenu(designer, lab);
    VERIFY(lab.attempts == 2);
    checkWindows(controller, lab, {&designer, &lab});
    // A hidden window can be minimized independently of the active window.
    designer.window->setWindowState(Qt::WindowMinimized);
    VERIFY(designer.window->isMinimized());
    checkWindows(controller, lab, {&designer, &lab});
    switchViaMenu(lab, designer);
    checkWindows(controller, designer, {&designer, &lab});
    VERIFY(!designer.window->isMinimized());
    const int attempts = designer.attempts;
    VERIFY(controller.start(designer.id));
    VERIFY(designer.attempts == attempts);
    checkWindows(controller, designer, {&designer, &lab});

    switchViaMenu(designer, training);
    checkWindows(controller, training, {&designer, &lab, &training});
    switchViaMenu(training, lab);
    VERIFY(lab.attempts == 3);
    checkWindows(controller, lab, {&designer, &lab, &training});
    switchViaMenu(lab, designer);
    checkWindows(controller, designer, {&designer, &lab, &training});
    training.allowExit = false;
    VERIFY(!training.window->isVisible() && !controller.canExit());
    VERIFY(training.exitChecks == 1 && training.lockedDuringReview && lab.exitChecks == 0);
    checkWindows(controller, designer, {&designer, &lab, &training});
    training.allowExit = true;
    designer.allowExit = false;
    VERIFY(!controller.canExit() && designer.lockedDuringReview && lab.exitChecks == 0);
    designer.allowExit = true;
    lab.tryNestedExit = true;
    lab.allowExit = false;
    VERIFY(!controller.canExit() && lab.exitChecks == 1 && lab.nestedRejected && lab.lockedDuringReview);
    checkWindows(controller, designer, {&designer, &lab, &training});
    lab.allowExit = true;
    VERIFY(controller.canExit() && lab.exitChecks == 2 && training.exitChecks == 3);
    checkWindows(controller, designer, {&designer, &lab, &training});
}
} // namespace

int main(int argc, char** argv)
{
    try {
        VERIFY(qputenv("QT_QPA_PLATFORM", "offscreen"));
        VERIFY(qputenv("NMSDK_TRAINING_LANGUAGE", "en"));
        QTemporaryDir profile;
        VERIFY(profile.isValid());
        QSettings::setDefaultFormat(QSettings::IniFormat);
        QSettings::setPath(QSettings::IniFormat, QSettings::UserScope, profile.filePath("user"));
        QSettings::setPath(QSettings::IniFormat, QSettings::SystemScope, profile.filePath("system"));
        QApplication app(argc, argv);
        VERIFY(app.platformName() == "offscreen");
        app.setQuitOnLastWindowClosed(false);
        app.setProperty("uiTestIni", profile.filePath("ui-test.ini"));
        exercise();
        std::printf("ScenarioPresenceTest OK (Qt %s, one process, three windows)\n", qVersion());
        return 0;
    } catch (const std::exception& error) {
        std::fprintf(stderr, "ScenarioPresenceTest failed: %s\n", error.what());
        return 1;
    }
}
