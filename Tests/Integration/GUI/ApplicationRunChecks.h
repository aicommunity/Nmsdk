#pragma once

#include "UGuiShellController.h"
#include <QAction>
#include <QApplication>
#include <QDialog>
#include <QDir>
#include <QElapsedTimer>
#include <QFile>
#include <QJsonDocument>
#include <QJsonObject>
#include <QMessageBox>
#include <QLabel>
#include <QPointer>
#include <QPushButton>
#include <QTest>
#include <QTimer>

namespace designer_test {

// The offscreen fixture drives the same controls as the user. Files synchronize
// the two test clients only. The product transports every command itself.
template<class Check, class Wait, class Announce>
inline void applicationRun(UGEngineControlWidget& window, const QDir& steps, Check check,
                           Wait waitFor, Announce announce)
{
    const auto root = qEnvironmentVariable("NMSDK_PORTAL_APPLICATION_RUNS");
    check(!root.isEmpty() && QDir(root).canonicalPath() ==
          QDir::cleanPath(steps.absoluteFilePath("../ApplicationRuns")), "private application results");
    auto* action = window.findChild<QAction*>("nmApplicationRun");
    check(action && action->isEnabled() && action->isVisible(), "application run action");
    action->trigger();
    QPointer<QDialog> dialog;
    const auto visible = [&] {
        if (!dialog || !dialog->isVisible())
            dialog = window.findChild<QDialog*>("nmApplicationDialog");
        return dialog && dialog->isVisible();
    };
    const auto run = [&] { return dialog ? dialog->property("run").toJsonObject() : QJsonObject(); };
    const auto phase = [&] { return run().value("phase").toString(); };
    const auto ticks = [&] { return run().value("ticks").toInt(-1); };
    const auto error = [&] { return dialog ? dialog->property("errorCode").toString() : QString(); };
    const auto await = [&](const QString& name, auto ready, int timeout = 10000) {
        QElapsedTimer timer;
        timer.start();
        while (!ready() && phase() != "failed" && timer.elapsed() < timeout) QTest::qWait(10);
        check(ready(), name + " (" + phase() + " " + QString::number(ticks()) + " " + error() + ")");
    };
    const auto click = [&](const QString& name) {
        auto* button = dialog ? dialog->findChild<QPushButton*>("nmApplication" + name) : nullptr;
        check(button && button->isVisible() && button->isEnabled(), "click " + name);
        QTest::mouseClick(button,Qt::LeftButton);
    };
    const auto answer = [&](auto invoke, QMessageBox::StandardButton choice) {
        // The confirmation may run a nested event loop inside the action.
        QTimer responder;
        bool answered = false;
        QObject::connect(&responder,&QTimer::timeout,&window,[&] {
            auto* box = QApplication::activeModalWidget();
            if (!box || box->objectName()!="nmApplicationConfirm" || !box->isVisible()) return;
            auto* yes = box->findChild<QPushButton*>("nmConfirmYes");
            auto* back = box->findChild<QPushButton*>("nmConfirmBack");
            auto* button = choice==QMessageBox::Yes ? yes : back;
            check(!answered && yes && back && back->isDefault() && !yes->isDefault() &&
                  button->isEnabled(), "explicit action or safe default");
            answered = true;
            QTest::mouseClick(button,Qt::LeftButton);
        });
        responder.start(10);
        invoke();
        await("confirmation answered",[&] {
            auto* widget=QApplication::activeModalWidget();
            return answered && (!widget || widget->objectName()!="nmApplicationConfirm");
        });
    };
    const auto record = [&](const QString& id, bool capture=true) {
        if (capture) check(visible(), "application dialog " + id);
        const QJsonObject info{{"run",run()},{"errorCode",error()}};
        const auto bytes = QJsonDocument(info).toJson(QJsonDocument::Compact);
        QFile report(steps.filePath(id + ".json"));
        check(report.open(QIODevice::NewOnly | QIODevice::WriteOnly) &&
              report.write(bytes)==bytes.size() && report.flush(), "state " + id);
        if (capture) {
            check(dialog->grab().save(steps.filePath(id + ".png")), "capture " + id);
            for (auto* field:dialog->findChildren<QLabel*>(QString(),Qt::FindDirectChildrenOnly)) {
                if (field->isVisible() && field->wordWrap())
                    check(field->height()>=field->heightForWidth(field->width()),
                          "all lines visible " + field->objectName() + " " + id);
            }
        }
    };
    const auto start = [&] { click("Start"); };
    await("nonmodal application dialog",[&] { return visible() && !dialog->isModal(); });
    const bool russian = qEnvironmentVariable("NMSDK_TRAINING_LANGUAGE")=="ru";
    check(dialog->windowTitle().contains(russian ? QStringLiteral("Проектировщик")
                                                 : QStringLiteral("Designer")), "dialog language");
    answer(start,QMessageBox::Cancel);
    check(run().isEmpty(),"declined reset did not start a run");
    record("01");
    announce("01-open");

    waitFor("02-edited");
    answer(start,QMessageBox::Yes);
    await("outdated model refused",[&] { return error()=="revision_conflict" && run().isEmpty(); });
    record("02");
    click("Refresh");
    announce("02-refused");

    waitFor("03-start");
    answer(start,QMessageBox::Yes);
    await("window started paused",[&] { return phase()=="paused" && ticks()==0; });
    check(dialog->windowModality()==Qt::ApplicationModal,"project protected during calculation");
    const auto first = run();
    check(first.value("initiatedBy")=="window" && first.value("source").toObject()
          .value("amplitude").toDouble()==0.5,"fresh window inputs");
    auto* shell = window.shellController();
    check(shell && !shell->isExiting(),"active Designer shell");
    answer([&] { dialog->close(); },QMessageBox::Cancel);
    check(visible() && run()==first,"declined dialog close during pause");
    window.hide();
    QTest::qWait(20);
    check(!window.isVisible(),"hidden Designer host");
    answer([&] { shell->requestApplicationExit(); },QMessageBox::Cancel);
    check(!shell->isExiting() && !window.isVisible() && run()==first,"exit declined from hidden Designer");
    window.showNormal();
    QTest::qWait(20);
    check(window.isVisible() && run()==first, "restored paused Designer");
    record("03");
    announce("03-paused");

    waitFor("04-resume");
    await("paused from portal",[&] { return phase()=="paused" && ticks()>0 && ticks()<3200; });
    record("04");
    click("Resume");
    await("resumed from window",[&] { return phase()=="running"; });
    record("05");
    announce("05-running");
    await("window completed",[&] { return phase()=="completed" && ticks()==3200; },130000);
    record("06");
    check(dialog->close(),"closed completed run dialog");
    announce("06-completed");

    waitFor("07-continue");
    await("portal reopened run dialog",[&] {
        return visible() && phase()=="paused" && ticks()==0 && run().value("initiatedBy")=="browser";
    });
    record("07");
    click("Resume");
    await("passed first pulse",[&] { return phase()=="running" && ticks()>=808; },60000);
    click("Pause");
    await("window paused",[&] { return phase()=="paused" && ticks()>=808 && ticks()<3200; });
    const auto partial = run();
    answer([&] { click("Cancel"); },QMessageBox::Cancel);
    check(run()==partial,"declined cancellation kept the exact paused run");
    record("08");
    announce("08-kept");

    waitFor("09-cancelled");
    await("portal cancelled",[&] { return phase()=="cancelled"; });
    check(ticks()==partial.value("ticks").toInt() && run().value("runId")==partial.value("runId"),
          "cancelled at selected boundary");
    record("09");
    announce("09-complete");

    // Let the real Designer exit through the shell, without a second prompt
    // about unsaved changes. Python checks the receipt after this process exits.
    waitFor("10-exit");
    await("last portal reset",[&] {
        return visible() && phase()=="paused" && ticks()==0 &&
               run().value("runId")!=partial.value("runId") && run().value("initiatedBy")=="browser";
    });
    const auto last = run();
    check(!window.hasUnsavedModelChanges() && last.value("source").toObject().value("dirty")==false,
          "exit with original project and no pending changes");
    record("10");
    window.hide();
    QTest::qWait(20);
    check(!window.isVisible() && !shell->isExiting() && run()==last, "hidden host paused for exit");
    answer([&] { shell->requestApplicationExit(); },QMessageBox::Yes);
    check(shell->isExiting() && phase()=="cancelled" && ticks()==0 &&
          run().value("runId")==last.value("runId") && run().value("actor")=="window",
          "confirmed exit from hidden Designer cancelled the paused run");
    record("exit",false);
    check(true,"PASS");
}

} // namespace designer_test
