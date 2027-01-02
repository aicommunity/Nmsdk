#pragma once

#include "../../../App/ResearchPortal/RunFiles.h"
#include <QDialog>
#include <QDir>
#include <QJsonDocument>
#include <QLabel>
#include <QLineEdit>
#include <QLocalServer>
#include <QLocalSocket>
#include <QPushButton>
#include <QTableWidget>
#include <QTest>

namespace designer_test {

// After the real three-run scenario, exercise faults against a separate
// disposable IPC endpoint. This fixture has no access to the actual queue.
template<class Check, class Click, class Wait>
inline void nativeRecovery(QDialog* dialog,const QDir& steps,QLineEdit* path,QTableWidget* table,
                           Check check,Click click,Wait wait)
{
    using namespace NMSDK::portal;
    const auto folder=steps.filePath("isolated-replies");
    check(QDir().mkdir(folder),"create isolated endpoint directory");
    bool finished=false;
    QString machine="73";
    QList<QByteArray> commands;
    QLocalServer peer;
    peer.setSocketOptions(QLocalServer::UserAccessOption);
    check(peer.listen(dispatcherName(folder)),"listen on isolated endpoint");
    QObject::connect(&peer,&QLocalServer::newConnection,&peer,[&] {
        while (auto* socket=peer.nextPendingConnection()) {
            QObject::connect(socket,&QLocalSocket::disconnected,socket,&QObject::deleteLater);
            const auto read=[&,socket] {
                if (!socket->canReadLine()) return;
                const auto bytes=socket->readLine();
                const auto command=QJsonDocument::fromJson(bytes).object();
                const auto run=[](const QString& id,bool complete) {
                    QJsonObject row{{"id",id},{"created","2026-01-03T12:00:00.000Z"},
                                       {"experiment","neuron:variant:Fig5"},{"diagnostic",""},
                                       {"ticks",complete?3200:0},{"targetTicks",3200},
                                       {"state",complete?"completed":"paused"}};
                    if (complete) row.insert("receiptSha256",QString(64,QLatin1Char('a')));
                    return row;
                };
                if (command.value("action")=="windowList") {
                    socket->write(compact({{"ok",true},{"owner","72"},{"machine",machine},
                        {"runs",QJsonArray{run("501",finished),run("502",false)}}})+'\n');
                    return;
                }
                check(command.value("action")=="window" && command.value("owner")=="72" &&
                      command.value("machine")=="73","command bound to original queue");
                const auto inner=command.value("request").toObject();
                check(inner.value("id")=="502" && inner.value("action")=="resume",
                      "no late cancellation, exact resume target");
                commands.append(bytes);
                if (commands.size()==1) socket->abort();
                else socket->write(compact({{"ok",true},{"id","502"}})+'\n');
            };
            QObject::connect(socket,&QLocalSocket::readyRead,&peer,read);
            read();
        }
    });
    const auto state=[&] {return dialog->property("commandState").toString();};
    const auto online=[&] {return dialog->property("online").toBool();};
    path->setText(QDir::toNativeSeparators(folder));
    click("nmConnect");
    wait("isolated queue ready",[&]{return online() && table->rowCount()==2;});
    const auto select=[&](const QString& id) {
        for (int i=0;i<table->rowCount();++i)
            if (table->item(i,0)->data(Qt::UserRole).toString()==id) {
                table->setCurrentCell(i,0);
                table->selectRow(i);
                return;
            }
        check(false,"missing isolated run");
    };
    select("501");
    click("nmCancel");
    check(state()=="cancel","confirmation before simulated completion");
    finished=true;
    wait("withdraw late confirmation",[&]{return state()=="idle";});
    check(commands.isEmpty() && !dialog->findChild<QPushButton*>("nmConfirmCancel")->isVisible(),
          "no late control sent");
    select("502");
    click("nmResume");
    wait("dropped reply and reconnected",[&]{return state()=="unknown" && online();});
    check(commands.size()==1 && path->isReadOnly() && !table->isEnabled() &&
          dialog->findChild<QLabel*>("nmQueueNotice")->text().contains("502"),
          "lost reply stays bound to run 502");
    click("nmRetry");
    wait("matching retry acknowledged",[&]{return state()=="accepted";});
    check(commands.size()==2 && commands.first()==commands.last() &&
          dialog->property("acceptedId").toString()=="502","same command after lost reply");
    machine="74";
    wait("workspace identity changed",[&]{return !online();});
    check(!dialog->findChild<QPushButton*>("nmPrepare")->isEnabled() &&
          !dialog->findChild<QPushButton*>("nmResume")->isEnabled() && commands.size()==2,
          "no automatic controls in replacement queue");
    dialog->hide();
}
} // namespace designer_test
