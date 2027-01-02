#pragma once

#include "NativeRecoveryChecks.h"
#include "NativeReplayChecks.h"
#include <QAction>
#include <QCheckBox>
#include <QDialog>
#include <QDir>
#include <QElapsedTimer>
#include <QFile>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLineEdit>
#include <QLabel>
#include <QPointer>
#include <QPushButton>
#include <QTableWidget>
#include <QTest>

namespace designer_test {

// Called only after liveEditor has checked the private offscreen Fig5 fixture.
// The GUI and portal processes communicate exclusively through the real queue.
template<class Check, class Wait, class Announce>
inline void nativeQueue(QWidget& window, const QDir& steps, Check check, Wait waitFor, Announce announce)
{
    const auto workspace = QDir::cleanPath(steps.absoluteFilePath("../../workspace"));
    check(QDir(workspace).canonicalPath() == workspace, "private workspace");
    auto* action = window.findChild<QAction*>("nmBackgroundQueue");
    check(action && action->isEnabled() && action->isVisible(), "queue action");
    // Exercise both label sets without changing settings on the workstation.
    if (steps.exists("russian.flag")) qputenv("NMSDK_TRAINING_LANGUAGE","ru");
    action->trigger();
    QTest::qWait(50);
    QPointer<QDialog> dialog = window.findChild<QDialog*>("nmQueueDialog");
    check(dialog && dialog->isVisible() && !dialog->isModal(), "nonmodal queue dialog");
    auto* path = dialog->findChild<QLineEdit*>("nmWorkspace");
    auto* paused = dialog->findChild<QCheckBox*>("nmPaused");
    auto* table = dialog->findChild<QTableWidget*>("nmRuns");
    check(path && path->isVisible() && path->isEnabled() && paused && table, "queue controls");
    const auto button = [&](const QString& name) {
        auto* b = dialog->findChild<QPushButton*>(name);
        if(!b) check(false, "missing button " + name);
        return b;
    };
    const auto click = [&](const QString& name) {
        auto* b = button(name);
        check(b->isEnabled() && b->isVisible(), "click " + name);
        QTest::mouseClick(b, Qt::LeftButton);
    };
    const auto text = [&](const char* property) { return dialog->property(property).toString(); };
    const auto state = [&] { return text("commandState"); };
    const auto online = [&] { return dialog->property("online").toBool(); };
    const auto await = [&](const QString& label, auto ready) {
        QElapsedTimer clock;
        clock.start();
        while(dialog && !ready() && clock.elapsed() < 15000) QTest::qWait(20);
        check(dialog && dialog->isVisible() && ready(), label +
              (dialog ? " (" + state() + " " + text("errorCode") + ")" : " (closed)"));
    };
    const auto record = [&](const QString& step) {
        QJsonObject data;
        for(const auto* name : {"online","commandState","acceptedId","errorCode","revision","amplitude"})
            data.insert(QString::fromLatin1(name), QJsonValue::fromVariant(dialog->property(name)));
        const auto bytes = QJsonDocument(data).toJson(QJsonDocument::Compact);
        QFile report(steps.filePath(step + ".json"));
        check(report.open(QIODevice::NewOnly | QIODevice::WriteOnly) &&
              report.write(bytes) == bytes.size() && report.flush(), "state " + step);
        check(dialog->grab().save(steps.filePath(step + ".png")), "dialog " + step);
    };
    const auto row = [&](const QString& id) -> QTableWidgetItem* {
        QTableWidgetItem* target = nullptr;
        for(int i = 0; i < table->rowCount(); ++i) {
            auto* item = table->item(i, 0);
            if(item && item->data(Qt::UserRole).toString() == id) {
                if(target) check(false, "duplicate queue row " + id);
                target = item;
            }
        }
        return target;
    };
    const auto status = [&](const QString& id) {
        const auto* item = row(id);
        return item ? item->data(Qt::UserRole + 1).toString() : QString();
    };
    const auto selectPaused = [&](const QString& step) {
        QFile file(steps.filePath(step + ".id"));
        check(file.open(QIODevice::ReadOnly), "read target " + step);
        const auto id = QString::fromLatin1(file.readAll());
        check(id.toULongLong() > 0 && QString::number(id.toULongLong()) == id, "valid run id");
        await("paused " + id, [&] { return online() && status(id) == "paused"; });
        auto* item = row(id);
        table->scrollToItem(item);
        const auto center = table->visualItemRect(item).center();
        check(table->viewport()->rect().contains(center), "visible run id");
        QTest::mouseClick(table->viewport(), Qt::LeftButton, Qt::NoModifier, center);
        check(row(id) && row(id)->isSelected(), "selected " + id);
        return id;
    };
    const auto prepare = [&](const QString& step, double value) {
        click("nmPrepare");
        await("prepared " + step, [&] { return state() == "confirm"; });
        if(!paused->isChecked()) QTest::keyClick(paused, Qt::Key_Space);
        check(paused->isChecked() && !text("revision").isEmpty() &&
              dialog->property("amplitude").toDouble() == value, "paused with live amplitude " + step);
        record(step);
    };

    path->setText(QDir::toNativeSeparators(workspace));
    click("nmConnect");
    await("queue connected", [&] { return online() && button("nmPrepare")->isEnabled(); });
    if (steps.exists("transfer.flag")) {
        QFile request(steps.filePath("transfer.json"));
        check(request.open(QIODevice::ReadOnly), "transfer reference");
        const auto ref = QJsonDocument::fromJson(request.readAll()).object();
        const auto id = ref.value("id").toString();
        const auto digest = ref.value("receiptSha256").toString();
        await("completed browser primary", [&] { return table->rowCount()==3 && status(id)=="completed"; });
        auto* item = row(id);
        check(item->text()==id && digest.size()==64 && item->data(Qt::UserRole+7).toString()==digest,
              "selected receipt in queue");
        table->scrollToItem(item);
        const auto center = table->visualItemRect(item).center();
        check(table->viewport()->rect().contains(center), "visible primary");
        QTest::mouseClick(table->viewport(), Qt::LeftButton, Qt::NoModifier, center);
        auto* pauseReplay = dialog->findChild<QCheckBox*>("nmReplayPaused");
        auto* notice = dialog->findChild<QLabel*>("nmQueueNotice");
        check(row(id) && row(id)->isSelected() && pauseReplay && pauseReplay->isVisible() &&
              pauseReplay->isEnabled() && notice, "review replay controls");
        if (!pauseReplay->isChecked()) QTest::keyClick(pauseReplay, Qt::Key_Space);
        click("nmReplay");
        check(state()=="replay" && notice->isVisible() && notice->text().contains(digest) &&
              notice->text().contains(id) && pauseReplay->isChecked(), "verify run and receipt before replay");
        record("31");
        click("nmConfirmReplay");
        await("paused replay", [&] {
            return state()=="accepted" && status(text("acceptedId"))=="paused" && table->rowCount()==4;
        });
        const auto key = text("acceptedId");
        auto* copy = row(key);
        check(key!=id && copy->data(Qt::UserRole+6).toString()==id &&
              copy->data(Qt::UserRole+9).toString()==digest, "replay of selected primary");
        record("32");
        announce("32-paused");
        waitFor("33-resumed");
        await("browser completed replay", [&] { return status(key)=="completed"; });
        check(row(key)->data(Qt::UserRole+8).toString()=="match" &&
              row(key)->data(Qt::UserRole+5).toInt()==2 && table->rowCount()==4, "matched two commands");
        record("33");
        check(true,"PASS");
        announce("33-verified");
        return;
    }
    if (steps.exists("course08.flag")) {
        auto* interactive = dialog->findChild<QCheckBox*>("nmInteractive");
        check(interactive && !interactive->isChecked(), "fixed mode");
        const auto verify = [&](const QString& id, const QString& origin, int ticks) {
            const auto* item = row(id);
            check(item && item->text() == id && item->data(Qt::UserRole+2).toString() == "fixed" &&
                  table->item(item->row(),1)->text() == origin &&
                  table->item(item->row(),2)->text() == "1" &&
                  table->item(item->row(),4)->text() == QString::number(ticks), "fixed row " + id);
        };
        // Same order as lesson 08: start in browser, resume in Qt, then reverse.
        const auto browser = QString::fromUtf8("Браузер");
        const auto desktop = QString::fromUtf8("Окно");
        const auto first = selectPaused("01");
        verify(first,browser,0);
        record("01");
        click("nmResume");
        await("resume accepted", [&] { return state() == "accepted"; });
        announce("01-resumed");
        waitFor("02-submit");
        await("browser run completed", [&] { return status(first) == "completed"; });
        verify(first,browser,3200);
        prepare("02",1.);
        click("nmConfirm");
        await("Qt submission accepted", [&] { return state() == "accepted"; });
        const auto second = text("acceptedId");
        check(!second.isEmpty() && second != first, "independent Qt run");
        await("Qt run paused", [&] { return status(second) == "paused"; });
        verify(second,desktop,0);
        record("03");
        announce("03-paused");
        waitFor("04-finished");
        await("browser resumed Qt run", [&] { return status(second) == "completed"; });
        check(status(first) == "completed" && table->rowCount() == 2, "two completed runs");
        verify(first,browser,3200);
        verify(second,desktop,3200);
        record("04");
        check(true,"PASS");
        announce("04-verified");
        return;
    }
    if (steps.exists("replay.flag")) {
        nativeReplay(dialog.data(),steps,workspace,check,waitFor,announce,click,await,record,row);
        return;
    }
    if (steps.exists("schedule.flag")) {
        auto* interactive = dialog->findChild<QCheckBox*>("nmInteractive");
        auto* tick = dialog->findChild<QLineEdit*>("nmStimulusTick");
        auto* value = dialog->findChild<QLineEdit*>("nmStimulusAmplitude");
        check(interactive && interactive->isEnabled() && !interactive->isChecked() && tick && value,
              "interactive controls available, fixed by default");
        QTest::keyClick(interactive, Qt::Key_Space);
        check(interactive->isChecked() && paused->isChecked() && !paused->isEnabled(),
              "interactive runs start paused");
        prepare("11", 1.);
        click("nmConfirm");
        await("interactive run accepted", [&] { return state() == "accepted"; });
        const auto key = text("acceptedId");
        await("interactive pause", [&] {
            return status(key) == "paused" && row(key)->isSelected() &&
                   row(key)->data(Qt::UserRole + 2).toString() == "interactive" && tick->isEnabled();
        });
        const auto checkCounts = [&](int expected, int applied) {
            for (const auto* label : {"nmScheduled", "nmConfirmed", "nmApplied"}) {
                auto* field = dialog->findChild<QLabel*>(label);
                check(field && field->isVisible() && field->property("value").isValid() &&
                      field->property("value").toInt() == (QString::fromLatin1(label) == "nmApplied" ? applied : expected),
                      QStringLiteral("count ") + label);
            }
        };
        checkCounts(0,0);
        tick->setText("3200");
        value->setText("0.25");
        check(!button("nmStimulate")->isEnabled(),"reject tick outside model");
        tick->setText("800");
        value->setText("1.125");
        check(!button("nmStimulate")->isEnabled(),"reject amplitude outside model");
        const auto apply = [&](int count, const QString& boundary, const QString& level) {
            tick->setText(boundary);
            value->setText(level);
            click("nmStimulate");
            await("worker confirmed command", [&] {
                return state()=="accepted" && text("acceptedId")==key && status(key)=="paused" &&
                       row(key)->data(Qt::UserRole+4).toInt()==count && tick->isEnabled();
            });
            checkCounts(count,0);
        };
        apply(1,"800","0,25");
        record("12");
        announce("12-first");
        waitFor("13-browser");
        await("two browser commands", [&] {
            return status(key)=="paused" && row(key)->data(Qt::UserRole+4).toInt()==3 && tick->isEnabled();
        });
        apply(4,"802","0.5");
        record("13");
        announce("13-fourth");
        waitFor("14-start");
        await("interactive completion", [&] { return online() && status(key)=="completed"; });
        checkCounts(4,4);
        check(!button("nmStimulate")->isEnabled(),"closed run read-only");
        record("14");
        announce("14-observed");
        waitFor("15-stop");
        const auto second = selectPaused("15");
        check(second!=key && tick->text().isEmpty() && value->text().isEmpty(),"draft scoped to run");
        checkCounts(0,0);
        click("nmCancel");
        await("interactive cancellation confirmation", [&] { return state()=="cancel"; });
        click("nmConfirmCancel");
        await("second run cancelled", [&] { return status(second)=="cancelled" && state()=="accepted"; });
        check(status(key)=="completed","preserved first result");
        record("15");
        check(true,"PASS");
        announce("15-cancelled");
        return;
    }
    prepare("01", 1.0);
    const auto old = text("revision");
    announce("01-prepared");
    waitFor("02-changed");
    check(state() == "confirm" && text("revision") == old, "confirmation retained original revision");
    click("nmConfirm");
    await("stale revision refused", [&] { return state() == "rejected"; });
    check(text("errorCode") == "revision_conflict" && table->rowCount() == 0, "no stale submission");
    record("02");
    announce("02-rejected");
    waitFor("03-submit");
    prepare("03", 0.5);
    check(text("revision") != old, "fresh revision");
    click("nmConfirm");
    await("submission accepted", [&] { return state() == "accepted"; });
    const auto first = text("acceptedId");
    check(!first.isEmpty(), "accepted run id");
    await("native run paused", [&] { return status(first) == "paused"; });
    record("04");
    announce("04-paused");
    waitFor("05-offline");
    await("connection lost", [&] { return !online(); });
    check(status(first) == "paused", "last known row retained");
    for(const auto* name : {"nmPrepare","nmConfirm","nmRetry","nmResume","nmPause","nmCancel","nmConfirmCancel"}) {
        auto* b = button(name);
        check(!b->isVisible() || !b->isEnabled(), QString("offline: ") + name);
    }
    record("05");
    announce("05-disconnected");
    waitFor("06-restart");
    await("same run after restart", [&] { return online() && status(first) == "paused"; });
    check(text("acceptedId") == first && table->rowCount() == 1, "same accepted id");
    record("06");
    announce("06-recovered");
    waitFor("07-complete");
    await("portal resumed native run", [&] { return status(first) == "completed"; });
    record("07");
    announce("07-observed");
    waitFor("08-resume");
    const auto second = selectPaused("08");
    click("nmResume");
    await("native resume accepted", [&] { return state() == "accepted" && status(second) == "completed"; });
    record("08");
    announce("08-completed");
    waitFor("09-review");
    const auto third = selectPaused("09");
    click("nmCancel");
    await("cancel requires confirmation", [&] { return state() == "cancel"; });
    record("09");
    click("nmReject");
    check(state() == "idle" && status(third) == "paused", "rejection left run paused");
    announce("09-kept");
    waitFor("10-cancel");
    check(selectPaused("09") == third, "same cancellation target");
    click("nmCancel");
    await("second confirmation", [&] { return state() == "cancel"; });
    click("nmConfirmCancel");
    await("cancelled in dialog", [&] { return state() == "accepted" && status(third) == "cancelled"; });
    check(status(first) == "completed" && status(second) == "completed" && table->rowCount() == 3,
          "only selected run cancelled");
    record("10");
    nativeRecovery(dialog.data(),steps,path,table,check,click,await);
    check(true, "PASS");
    announce("10-cancelled");
}

} // namespace designer_test
