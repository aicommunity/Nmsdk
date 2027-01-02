#pragma once

#include "../../../App/ResearchPortal/PortalBridge.h"
#include "../../../App/ResearchPortal/RunFiles.h"
#include <QAbstractItemDelegate>
#include <QCheckBox>
#include <QDialog>
#include <QDir>
#include <QFile>
#include <QFontMetrics>
#include <QHeaderView>
#include <QJsonArray>
#include <QJsonDocument>
#include <QLabel>
#include <QLineEdit>
#include <QLocalServer>
#include <QLocalSocket>
#include <QPointer>
#include <QPushButton>
#include <QSaveFile>
#include <QScrollArea>
#include <QScrollBar>
#include <QStyle>
#include <QStyleOptionViewItem>
#include <QTableWidget>
#include <QTest>

namespace designer_test {

// Measure the polished widgets at their actual size. A scrollable parent
// allows a tall label only if the whole label is reachable in its viewport.
inline QJsonObject replayLabelSize(QLabel* label,QScrollArea* scroll,bool allowHidden)
{
    if (!label) return {{"present",false},{"fits",false}};
    if (!label->isVisible()) return {{"present",true},{"visible",false},{"fits",allowHidden}};
    const auto metrics=label->fontMetrics();
    const int indent=label->indent()>=0 ? label->indent() :
        (label->frameWidth() ? metrics.horizontalAdvance(QLatin1Char('x'))/2 : 0);
    const auto area=label->contentsRect();
    const int width=area.width()-2*label->margin()-indent;
    const int height=area.height()-2*label->margin();
    const auto bounds=metrics.boundingRect(QRect(0,0,qMax(width,1),32767),
        Qt::AlignLeft|Qt::AlignTop|(label->wordWrap()?Qt::TextWordWrap:0),label->text());
    const int preferred=label->heightForWidth(label->width());
    bool fits=!label->text().isEmpty() && width>=bounds.width() && height>=bounds.height() &&
              label->height()>=preferred;
    QJsonObject result{{"present",true},{"visible",true},{"width",label->width()},
        {"height",label->height()},{"availableWidth",width},{"availableHeight",height},
        {"textWidth",bounds.width()},{"textHeight",bounds.height()},{"heightForWidth",preferred}};
    if (scroll) {
        auto* viewport=scroll->viewport();
        if (!scroll->isVisible() || !viewport->isAncestorOf(label)) fits=false;
        else {
            const auto offset=label->mapTo(viewport,QPoint(0,0));
            const auto* bar=scroll->verticalScrollBar();
            const bool enabled=scroll->verticalScrollBarPolicy()!=Qt::ScrollBarAlwaysOff;
            const int top=offset.y()+(enabled ? bar->value()-bar->minimum() : 0);
            const int bottom=offset.y()+label->height()-(enabled ? bar->maximum()-bar->value() : 0);
            result.insert("viewport",QJsonObject{{"width",viewport->width()},{"height",viewport->height()},
                {"x",offset.x()},{"y",offset.y()},{"scroll",bar->value()},{"maximum",bar->maximum()}});
            fits=fits && offset.x()>=0 && offset.x()+label->width()<=viewport->width() &&
                 viewport->height()>=metrics.height() && top>=0 && bottom<=viewport->height();
        }
    }
    result.insert("fits",fits);
    return result;
}

inline QJsonObject replayGeometry(QDialog* dialog,QTableWidget* table,const QString& step)
{
    QJsonArray headers,rows;
    QStringList errors;
    auto* head=table->horizontalHeader();
    auto* viewport=table->viewport();
    const int count=table->columnCount();
    if (!table->isVisible() || !head->isVisible() || count!=5) errors.append("table");
    for (int c=0;c<count;++c) {
        const auto text=table->model()->headerData(c,Qt::Horizontal).toString();
        const int advance=head->fontMetrics().horizontalAdvance(text);
        const int x=head->sectionViewportPosition(c),width=head->sectionSize(c);
        // sectionSizeHint includes the style's header margins and sort indicator.
        const int needed=qMax(advance,head->sectionSizeHint(c));
        const bool fits=!text.isEmpty() && !head->isSectionHidden(c) && x>=0 &&
                        x+width<=head->viewport()->width() && width>=needed &&
                        head->viewport()->height()>=head->fontMetrics().height();
        if (!fits) errors.append("header "+QString::number(c));
        headers.append(QJsonObject{{"text",text},{"x",x},{"width",width},{"required",needed},
                                  {"advance",advance},{"fits",fits}});
    }
    int whole=0;
    const int grid=table->showGrid()?1:0;
    for (int i=0;i<table->rowCount();++i) {
        const int y=table->rowViewportPosition(i),height=table->rowHeight(i);
        const bool visible=!table->isRowHidden(i) && height>0 && y>=0 && y+height<=viewport->height();
        if (visible) ++whole;
        QJsonObject rowSize{{"row",i},{"y",y},{"height",height},{"whole",visible}};
        for (const int c:{1,3,4}) {
            auto* item=table->item(i,c);
            if (!item) {errors.append("missing cell");continue;}
            QStyleOptionViewItem option;
            option.initFrom(table);
            option.widget=table;
            option.rect=QRect(); // Unconstrained, no wrapping or ellipsis.
            const auto index=table->model()->index(i,c);
            const auto hint=table->itemDelegate()->sizeHint(option,index);
            const auto font=item->data(Qt::FontRole).isValid()?item->font():table->font();
            const QFontMetrics metrics(font,table);
            int advance=0;
            const auto lines=item->text().split('\n');
            for (const auto& line:lines) advance=qMax(advance,metrics.horizontalAdvance(line));
            const int margin=table->style()->pixelMetric(QStyle::PM_FocusFrameHMargin,&option,table)+1;
            const int needed=qMax(advance+2*margin,hint.width());
            const int requiredHeight=metrics.height()+(int(lines.size())-1)*metrics.lineSpacing();
            const int width=table->columnWidth(c)-grid;
            const bool fits=advance>0 && width>=needed && height-grid>=requiredHeight;
            if (!fits) errors.append(QStringLiteral("cell %1,%2").arg(i).arg(c));
            rowSize.insert(c==1?"origin":c==3?"status":"ticks",QJsonObject{{"text",item->text()},
                {"width",width},{"advance",advance},{"margin",margin},{"hint",hint.width()},
                {"required",needed},{"requiredHeight",requiredHeight},{"fits",fits}});
        }
        rows.append(rowSize);
    }
    if (!whole) errors.append("no complete row");
    const auto description=replayLabelSize(dialog->findChild<QLabel*>("nmQueueDescription"),
                                           nullptr,step=="21" || step=="22");
    auto* scroll=dialog->findChild<QScrollArea*>("nmDetailsScroll");
    auto details=replayLabelSize(dialog->findChild<QLabel*>("nmRunDetails"),scroll,false);
    if (!description.value("fits").toBool()) errors.append("description");
    if (!scroll || !details.value("fits").toBool()) errors.append("details");
    return {{"step",step},{"width",dialog->width()},{"height",dialog->height()},
            {"viewportWidth",viewport->width()},{"viewportHeight",viewport->height()},
            {"headerHeight",head->viewport()->height()},{"headers",headers},{"rows",rows},
            {"wholeRows",whole},{"description",description},{"details",details},
            {"errors",QJsonArray::fromStringList(errors)},{"fits",errors.isEmpty()}};
}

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
    const auto capture=[&](const QString& name) {
        dialog->ensurePolished();
        QTest::qWait(35);
        record(name);
        const auto geometry=replayGeometry(dialog,table,name);
        // Persist both the PNG and the measurements before check() can exit.
        const auto pathName=steps.filePath(name+".json");
        QFile input(pathName);
        check(input.open(QIODevice::ReadOnly),"read capture "+name);
        auto data=QJsonDocument::fromJson(input.readAll()).object();
        input.close();
        data.insert("geometry",geometry);
        const auto bytes=QJsonDocument(data).toJson(QJsonDocument::Compact);
        QSaveFile output(pathName);
        check(output.open(QIODevice::WriteOnly) && output.write(bytes)==bytes.size() &&
              output.commit(),"save geometry "+name);
        check(geometry.value("fits").toBool(),"geometry "+name+" "+
              QString::fromUtf8(QJsonDocument(geometry.value("errors").toArray()).toJson(QJsonDocument::Compact)));
    };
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
    capture("21");
    click("nmConfirmReplay");
    await("lost reply acknowledged by queue only",[&]{return state()=="unknown" && online();});
    check(requests.size()==1 && path->isReadOnly() && !table->isEnabled() &&
          notice->text().contains(digest) && notice->text().contains(original),"same receipt pending");
    capture("22");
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
    capture("23");
    announce("23-paused");
    waitFor("24-resume");
    click("nmResume");
    await("snapshot replay complete",[&]{return state()=="accepted" && field(replayId,1)=="completed";});
    check(field(replayId,8)=="match" && field(replayId,10).isEmpty() && field(replayId,5)=="4" &&
          field(replayId,7).size()==64 && details->text().contains(field(replayId,7)) &&
          details->text().contains(digest) && !button("nmReplay")->isVisible(),"compare to primary, no replay chain");
    capture("24");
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
    capture("25");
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
    capture("26");
    click("nmCancel");
    click("nmConfirmCancel");
    await("browser replay cancelled",[&]{return state()=="accepted" && field(third,1)=="cancelled";});
    check(accepted()==third && field(third,8)=="unavailable" && field(third,7).isEmpty() &&
          !button("nmReplay")->isVisible(),"cancel retained original reference without completion claim");
    capture("27");
    dialog->hide();
    check(true,"PASS");
    announce("27-cancelled");
}

} // namespace designer_test
