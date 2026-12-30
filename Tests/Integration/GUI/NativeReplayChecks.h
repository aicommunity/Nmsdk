#pragma once

#include "../../../App/ResearchPortal/PortalBridge.h"
#include "../../../App/ResearchPortal/RunFiles.h"
#include <QCheckBox>
#include <QDialog>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QLabel>
#include <QLineEdit>
#include <QLocalServer>
#include <QLocalSocket>
#include <QPointer>
#include <QPushButton>
#include <QTableWidget>
#include <QTest>

namespace designer_test {

// Relay real window commands to the real dispatcher. The deliberately lost
// response is dropped only after its successful acknowledgement. For two
// negative UI cases alter one returned row, never the underlying archive.
template<class Check,class Wait,class Announce,class Click,class Await,class Record,class Row>
inline void nativeReplay(QDialog* dialog,const QDir& steps,const QString& workspace,
                         Check check,Wait waitFor,Announce announce,Click click,
                         Await await,Record record,Row row)
{
    using namespace NMSDK::portal;
    auto* table=dialog->findChild<QTableWidget*>("nmRuns");
    auto* path=dialog->findChild<QLineEdit*>("nmWorkspace");
    auto* paused=dialog->findChild<QCheckBox*>("nmReplayPaused");
    auto* notice=dialog->findChild<QLabel*>("nmQueueNotice");
    auto* details=dialog->findChild<QLabel*>("nmRunDetails");
    const auto button=[&](const char* name) {
        auto* b=dialog->findChild<QPushButton*>(name);
        if (!b) check(false,QString("missing replay control ")+name);
        return b;
    };
    check(table && path && paused && notice && details,"replay controls");
    const auto state=[&] { return dialog->property("commandState").toString(); };
    const auto online=[&] { return dialog->property("online").toBool(); };
    const auto accepted=[&] { return dialog->property("acceptedId").toString(); };
    const auto field=[&](const QString& id,int role) {
        const auto* item=row(id);
        return item ? item->data(Qt::UserRole+role).toString() : QString();
    };
    const auto target=[&](const QString& name) {
        QFile file(steps.filePath(name+".json"));
        check(file.open(QIODevice::ReadOnly),"read "+name);
        return QJsonDocument::fromJson(file.readAll()).object();
    };
    const auto snapshot=target("primary");
    const auto paper=target("paper");
    const auto original=snapshot.value("id").toString();
    const auto digest=snapshot.value("receiptSha256").toString();
    const auto fixed=paper.value("id").toString();
    const auto otherDigest=paper.value("receiptSha256").toString();
    const auto select=[&](const QString& id,const QString& expected) {
        await("real row "+id,[&]{return online() && field(id,1)==expected && table->isEnabled();});
        auto* item=row(id);
        table->scrollToItem(item);
        const auto center=table->visualItemRect(item).center();
        check(table->viewport()->rect().contains(center),"visible replay target");
        QTest::mouseClick(table->viewport(),Qt::LeftButton,Qt::NoModifier,center);
        check(row(id) && row(id)->isSelected(),"exact replay selection");
    };

    const auto folder=steps.filePath("replay-relay");
    check(QDir().mkdir(folder),"private relay directory");
    const auto endpoint=dispatcherName(workspace);
    QList<QByteArray> requests;
    QString replayId;
    bool stale=false, damaged=false;
    QLocalServer peer;
    peer.setSocketOptions(QLocalServer::UserAccessOption);
    check(peer.listen(dispatcherName(folder)),"listen on replay relay");
    QObject::connect(&peer,&QLocalServer::newConnection,&peer,[&] {
        while (auto* socket=peer.nextPendingConnection()) {
            QObject::connect(socket,&QLocalSocket::disconnected,socket,&QObject::deleteLater);
            const auto forward=[&,socket] {
                if (!socket->canReadLine()) return;
                const auto bytes=socket->readLine().trimmed();
                const auto message=QJsonDocument::fromJson(bytes).object();
                const auto request=message.value("request").toObject();
                const bool list=message.value("action")=="windowList";
                check(list || message.value("action")=="window","native IPC envelope");
                dispatch(&peer,endpoint,bytes,[&,bytes,request,list,client=QPointer<QLocalSocket>(socket)]
                         (const QByteArray& status,const QByteArray& answer) {
                    if (!client || client->state()!=QLocalSocket::ConnectedState) return;
                    auto reply=QJsonDocument::fromJson(answer).object();
                    check(status=="200 OK" && reply.value("ok")==true,"real dispatcher acknowledged request");
                    if (list && (stale || damaged)) {
                        auto runs=reply.value("runs").toArray();
                        for (int i=0;i<runs.size();++i) {
                            auto item=runs.at(i).toObject();
                            if (item.value("id")!=original) continue;
                            if (damaged) {
                                item.remove("receiptSha256");
                                item.insert("state","failed");
                            } else {
                                item.insert("receiptSha256",otherDigest);
                            }
                            runs.replace(i,item);
                        }
                        reply.insert("runs",runs);
                    }
                    if (request.value("action")=="replay") {
                        requests.append(bytes);
                        const auto id=reply.value("id").toString();
                        if (requests.size()==1) {
                            check(request.size()==5 && request.value("replayOf")==original &&
                                  request.value("originalReceiptSha256")==digest && request.value("paused")==true &&
                                  !id.isEmpty() && id!=original,"real paused replay accepted before lost reply");
                            replayId=id;
                            client->abort();
                            return;
                        }
                        if (requests.size()==2)
                            check(requests.first()==bytes && id==replayId,"byte-identical retry, same run");
                        else
                            check(requests.size()==3 && request.value("replayOf")==fixed &&
                                  request.value("originalReceiptSha256")==otherDigest && request.value("paused")==false,
                                  "real unpaused published replay");
                    }
                    client->write(compact(reply)+'\n');
                });
            };
            QObject::connect(socket,&QLocalSocket::readyRead,&peer,forward);
            forward();
        }
    });
    path->setText(QDir::toNativeSeparators(folder));
    click("nmConnect");
    select(original,"completed");
    check(field(original,7)==digest && details->text().contains(digest) && paused->isVisible() &&
          !paused->isChecked() && digest!=otherDigest,"Qt displays independently hashed primary receipt");
    QTest::keyClick(paused,Qt::Key_Space);
    click("nmReplay");
    check(state()=="replay" && notice->text().contains(digest) && !table->isEnabled(),"review exact receipt");
    stale=true;
    await("changed receipt invalidates confirmation",[&]{return state()=="rejected" && field(original,7)==otherDigest;});
    check(dialog->property("errorCode")=="replay_changed" && requests.isEmpty(),"no stale command");
    stale=false;
    await("original receipt restored",[&]{return online() && field(original,7)==digest;});
    click("nmReplay");
    check(paused->isChecked() && !paused->isEnabled(),"pinned paused option");
    record("21");
    click("nmConfirmReplay");
    await("lost reply acknowledged by queue only",[&]{return state()=="unknown" && online();});
    check(requests.size()==1 && path->isReadOnly() && !table->isEnabled() &&
          notice->text().contains(digest) && notice->text().contains(original),"same receipt pending");
    record("22");
    click("nmRetry");
    await("precise paused replay selected",[&]{
        return state()=="accepted" && accepted()==replayId && field(replayId,1)=="paused" &&
               row(replayId)->isSelected() && button("nmResume")->isEnabled();
    });
    check(requests.size()==2 && table->rowCount()==3 && field(replayId,6)==original &&
          field(replayId,8)=="pending" && field(replayId,9)==digest && field(replayId,7).isEmpty(),
          "one paused replay with original linkage");
    check(field(replayId,3)=="4" && field(replayId,4)=="4" && field(replayId,5)=="0" &&
          !button("nmStimulate")->isVisible() && !button("nmStimulate")->isEnabled() &&
          !button("nmReplay")->isVisible() && details->text().contains(digest),"replay schedule read-only");
    record("23");
    announce("23-paused");
    waitFor("24-resume");
    click("nmResume");
    await("snapshot replay complete",[&]{return state()=="accepted" && field(replayId,1)=="completed";});
    check(field(replayId,8)=="match" && field(replayId,10).isEmpty() && field(replayId,5)=="4" &&
          field(replayId,7).size()==64 && details->text().contains(field(replayId,7)) &&
          details->text().contains(digest) && !button("nmReplay")->isVisible(),"compare to primary, no replay chain");
    record("24");
    select(fixed,"completed");
    if (paused->isChecked()) QTest::keyClick(paused,Qt::Key_Space);
    click("nmReplay");
    check(state()=="replay" && notice->text().contains(otherDigest),"published receipt selected");
    click("nmConfirmReplay");
    await("published replay complete",[&]{
        return state()=="accepted" && accepted()!=replayId && field(accepted(),1)=="completed";
    });
    check(field(accepted(),6)==fixed && field(accepted(),9)==otherDigest && field(accepted(),8)=="match" &&
          field(accepted(),2)=="fixed" && requests.size()==3,"fixed replay, primary preserved");
    record("25");
    announce("25-completed");
    waitFor("26-cancel");
    const auto third=target("browser").value("id").toString();
    select(third,"paused");
    damaged=true;
    await("injected failed primary does not hide live replay",[&]{
        return online() && field(original,1)=="failed" && field(third,1)=="paused" &&
               button("nmCancel")->isEnabled();
    });
    check(field(third,6)==original && row(third)->isSelected(),"browser replay remains addressable");
    record("26");
    click("nmCancel");
    click("nmConfirmCancel");
    await("browser replay cancelled",[&]{return state()=="accepted" && field(third,1)=="cancelled";});
    check(accepted()==third && field(third,8)=="unavailable" && field(third,7).isEmpty() &&
          !button("nmReplay")->isVisible(),"cancel retained original reference without completion claim");
    record("27");
    dialog->hide();
    check(true,"PASS");
    announce("27-cancelled");
}

} // namespace designer_test
