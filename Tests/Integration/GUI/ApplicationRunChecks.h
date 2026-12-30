#pragma once

#include "UGuiShellController.h"
#include <QAction>
#include <QApplication>
#include <QCheckBox>
#include <QClipboard>
#include <QComboBox>
#include <QDialog>
#include <QDir>
#include <QElapsedTimer>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QMessageBox>
#include <QLabel>
#include <QLineEdit>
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
    if (steps.exists("schedule.flag") || steps.exists("replay.flag")) {
        const auto count = [&]{ return run().value("stimuli").toArray().size(); };
        const auto counters = [&](int planned, int applied) {
            const auto matches = [&](const char* name, int n) {
                auto* field=dialog->findChild<QLabel*>(name);
                return field && field->isVisible() && field->property("value").isValid() &&
                       field->property("value").toInt()==n;
            };
            check(run().value("mode")=="interactive" && count()==planned &&
                  run().value("applied").toInt(-1)==applied && run().value("unconfirmed").toInt(-1)==0 &&
                  matches("nmApplicationScheduled",planned) && matches("nmApplicationApplied",applied),
                  "interactive counters match the application run");
            auto* changes=dialog->findChild<QComboBox*>("nmApplicationChanges");
            check(changes && changes->count()==planned,"visible stimulus list length");
            const auto events=run().value("stimuli").toArray();
            for (int i=0; i<planned; ++i)
                check(changes->itemData(i).toString()==events.at(i).toObject().value("command").toString(),
                      "stimulus identity in receipt order");
        };
        const auto add = [&](int tick, const QString& value, double amplitude) {
            const auto prior=run();
            const int size=int(count());
            auto* form=dialog->findChild<QWidget*>("nmApplicationStimulus");
            auto* when=dialog->findChild<QLineEdit*>("nmApplicationTick");
            auto* level=dialog->findChild<QLineEdit*>("nmApplicationAmplitude");
            auto* submit=dialog->findChild<QPushButton*>("nmApplicationStimulate");
            check(form && form->isVisible() && when && when->isVisible() && level && level->isVisible() &&
                  submit && submit->isVisible() && phase()=="paused" && !ticks(),"editable schedule at zero");
            if (!size) {
                when->setText("3200");
                level->setText(value);
                check(!submit->isEnabled(),"tick 3200 is outside the experiment");
                when->setText(QString::number(tick));
                level->setText("1.125");
                check(!submit->isEnabled() && run()==prior,"invalid amplitude blocked");
                level->setText(value);
            }
            check(when->text()==QString::number(tick) && level->text()==value,"reviewed native fields");
            click("Stimulate");
            await("stimulus accepted",[&]{ return count()==size+1; });
            const auto event=run().value("stimuli").toArray().last().toObject();
            check(when->text().isEmpty() && level->text().isEmpty() && run().value("actor")=="window" &&
                  event.value("command")==run().value("command") && event.value("actor")=="window" &&
                  event.value("tick").toInt(-1)==tick && event.value("amplitude").toDouble()==amplitude &&
                  run().value("control")!=prior.value("control"),"one native command, draft cleared");
            counters(size+1,0);
        };
        const auto signature=window.projectSignature();
        if (steps.exists("replay.flag")) {
            const auto follow = [&](const QString& name) {
                await(name,[&]{ return steps.exists(name); },170000);
            };
            const auto restored = [&] {
                check(window.projectSignature()==signature && !window.hasUnsavedModelChanges(),
                      "original Designer model restored");
            };
            const auto noEditing = [&] {
                auto* send=dialog->findChild<QPushButton*>("nmApplicationStimulate");
                check(send && (!send->isVisible() || !send->isEnabled()),"immutable replay schedule");
            };
            auto* replay=dialog->findChild<QPushButton*>("nmApplicationReplay");
            check(replay && (!replay->isVisible() || !replay->isEnabled()),"no initial replay");
            announce("20-open");
            for (const int first:{21,25}) {
                const bool interactive=first==25;
                const auto id=[&](int step){ return QString::number(first+step); };
                if (interactive) {
                    follow("25-first");
                    add(800,"0.25",.25);
                    record("25-first",false);
                    announce("25-first-added");
                    follow("25-last");
                    counters(3,0);
                    dialog->findChild<QLineEdit*>("nmApplicationTick")->setText("802");
                    dialog->findChild<QLineEdit*>("nmApplicationAmplitude")->setText("0.5");
                    add(802,"0.5",.5);
                    record("25-last",false);
                    announce("25-last-added");
                }
                follow(id(0)+"-source");
                const auto original=run();
                check(phase()=="completed" && ticks()==3200 && !original.contains("replayOf") &&
                      original.value("receiptSha256").toString().size()==64,"completed primary receipt");
                restored();
                if (interactive) counters(4,4);
                check(replay->isVisible() && !replay->isEnabled(),"refresh required before replay");
                record(id(0));
                QString details;
                for (const QString name:{"Folder","Reference","Close","Refresh","Replay","Start"}) {
                    const auto* button=dialog->findChild<QPushButton*>("nmApplication"+name);
                    if (!button || !button->isVisible()) {
                        details+=" missing "+name;
                        continue;
                    }
                    const int text=button->fontMetrics().horizontalAdvance(button->text());
                    if (button->width()<qMax(button->minimumWidth(),text+20) ||
                        !dialog->rect().contains(button->geometry()))
                        details+=QString(" %1 width=%2 glyphs=%3 minimum=%4 x=%5 dialog=%6")
                            .arg(name).arg(button->width()).arg(text).arg(button->minimumWidth())
                            .arg(button->x()).arg(dialog->width());
                }
                check(details.isEmpty(),"action labels fit the result window"+details);
                if (QGuiApplication::platformName()=="offscreen") {
                    click("Reference");
                    const auto reference=QJsonDocument::fromJson(QGuiApplication::clipboard()->text().toUtf8()).object();
                    check(reference.size()==2 && reference.value("replayOf")==original.value("runId") &&
                          reference.value("originalReceiptSha256")==original.value("receiptSha256"),
                          "private reference pins the full receipt");
                }
                click("Refresh");
                const auto again=[&]{click("Replay");};
                answer(again,QMessageBox::Cancel);
                check(run()==original && replay->isEnabled(),"declined replay did not reset");
                answer(again,QMessageBox::Yes);
                const auto linked=[&] {
                    const auto item=run();
                    check(item.value("runId")!=original.value("runId") &&
                          item.value("replayOf")==original.value("runId") &&
                          item.value("originalReceiptSha256")==original.value("receiptSha256") &&
                          item.value("mode")==original.value("mode") &&
                          item.value("stimuli")==original.value("stimuli"),"replay attached to primary");
                };
                const auto pausedReplay=[&](const QString& actor) {
                    await("replay pause",[&]{return phase()=="paused" && !ticks() && visible();});
                    linked();
                    check(run().value("initiatedBy")==actor && run().value("comparison")=="pending" &&
                          run().value("firstDifference")=="" && !run().contains("receiptSha256") &&
                          dialog->isModal(),"paused replay identity and modal protection");
                    if (interactive) { counters(4,0); noEditing(); }
                };
                pausedReplay("window");
                record(id(1));
                announce(id(1)+"-paused");
                const auto completed=[&](const QString& key,const QString& actor) {
                    follow(key+"-observe");
                    linked();
                    check(phase()=="completed" && ticks()==3200 && run().value("comparison")=="match" &&
                          run().value("firstDifference")=="" && run().value("actor")==actor &&
                          run().value("receiptSha256").toString().size()==64 &&
                          run().value("receiptSha256")!=original.value("receiptSha256"),
                          "completed replay has its own receipt");
                    check(!replay->isVisible() || !replay->isEnabled(),"cannot replay a replay");
                    if (interactive) counters(4,4);
                    restored();
                    record(key);
                    announce(key+"-checked");
                };
                completed(id(2),"browser");
                follow(id(3)+"-resume");
                pausedReplay("browser");
                click("Resume");
                await("Qt resumed replay",[&]{return phase()=="running";});
                record(id(3)+"-running",false);
                announce(id(3)+"-running");
                completed(id(3),"window");
            }
            follow("29-cancel");
            check(phase()=="paused" && ticks()==0 && run().value("comparison")=="pending" &&
                  run().value("initiatedBy")=="browser","last replay starts paused");
            counters(4,0);
            noEditing();
            click("Resume");
            await("replay reached first pulse",[&]{return phase()=="running" && ticks()>=808;},60000);
            click("Pause");
            check(phase()=="paused" && ticks()>=808 && ticks()<3200,"partial replay paused by Qt");
            counters(4,4);
            noEditing();
            const auto boundary=run();
            record("29-partial",false);
            answer([&]{ click("Cancel"); },QMessageBox::Yes);
            await("partial replay cancelled",[&]{return phase()=="cancelled";});
            check(run().value("runId")==boundary.value("runId") &&
                  run().value("ticks")==boundary.value("ticks") && run().value("comparison")=="unavailable" &&
                  run().value("firstDifference")=="" && !run().contains("receiptSha256"),
                  "cancelled prefix cannot certify numerical agreement");
            restored();
            record("29");
            check(true,"PASS");
            announce("29-finished");
            return;
        }
        auto* mode=dialog->findChild<QCheckBox*>("nmApplicationInteractive");
        check(mode && mode->isVisible() && mode->isEnabled() && !mode->isChecked(),"interactive mode opt-in");
        QTest::mouseClick(mode,Qt::LeftButton,Qt::NoModifier,QPoint(7,mode->height()/2));
        check(mode->isChecked(),"interactive mode selected");
        answer(start,QMessageBox::Yes);
        await("interactive window paused",[&]{return phase()=="paused" && ticks()==0;});
        check(dialog->isModal() && run().value("initiatedBy")=="window","native start and modal protection");
        counters(0,0);
        record("11");
        announce("11-launched");

        waitFor("12-add");
        add(800,"0,25",.25);
        auto* when=dialog->findChild<QLineEdit*>("nmApplicationTick");
        auto* level=dialog->findChild<QLineEdit*>("nmApplicationAmplitude");
        when->setText("802");
        level->setText("0.5");
        record("12");
        announce("12-added");

        await("portal edits",[&]{return steps.exists("13-add");},120000);
        counters(3,0);
        auto* submit=dialog->findChild<QPushButton*>("nmApplicationStimulate");
        check(submit && !submit->isEnabled() && when->text()=="802" && level->text()=="0.5",
              "stale native input preserved and blocked");
        const auto before=run();
        click("Review");
        check(before==run(),"review alone did not submit the stale draft");
        add(802,"0.5",.5);
        record("13");
        announce("13-added");
        await("portal resumed and finished",[&]{return phase()=="completed" && ticks()==3200;},130000);
        counters(4,4);
        check(window.projectSignature()==signature && !window.hasUnsavedModelChanges(),
              "in-window execution restored the original signature");
        record("14");
        check(dialog->close(),"closed completed interactive dialog");
        announce("14-completed");

        await("portal reset",[&]{return steps.exists("15-review");},120000);
        await("browser start reopened paused dialog",[&]{
            return visible() && phase()=="paused" && ticks()==0 && run().value("initiatedBy")=="browser";
        });
        counters(1,0);
        const auto kept=run();
        const auto unsaved=window.projectSignature();
        check(window.hasUnsavedModelChanges() && unsaved!=signature,"unsaved browser edit remains in Designer");
        answer([&]{ click("Cancel"); },QMessageBox::Cancel);
        check(kept==run(),"declining cancellation preserved pending command and boundary");
        record("15");
        announce("15-kept");

        waitFor("16-cancel");
        answer([&]{ click("Cancel"); },QMessageBox::Yes);
        await("interactive cancellation",[&]{return phase()=="cancelled" && ticks()==0;});
        counters(1,0);
        check(run().value("runId")==kept.value("runId") && run().value("actor")=="window" &&
              run().value("stimuli")==kept.value("stimuli") && window.hasUnsavedModelChanges() &&
              window.projectSignature()==unsaved,"cancellation kept unsaved project and skipped future change");
        record("16");
        check(true,"PASS");
        announce("16-finished");
        return;
    }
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
