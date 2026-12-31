#pragma once

#include "UComponentPropertyChanger.h"
#include "UGEngineControlWidget.h"
#include "UHelpWindow.h"
#include "UPropertyXMLWidget.h"
#include <QContextMenuEvent>
#include <QDialog>
#include <QMenu>
#include <QSignalSpy>
#include <QTimer>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLineEdit>
#include <QListWidget>
#include <QPointer>
#include <QTest>
#include <QTextBrowser>
#include <QToolButton>
#include <QToolTip>
#include <QTreeWidgetItemIterator>

namespace designer_test {

template<class Check>
inline void componentHelp(UGEngineControlWidget& w,const QDir& steps,UComponentPropertyChanger* changer,
                          QTreeWidget* tree,Check check)
{
    const auto language=qEnvironmentVariable("NMSDK_TRAINING_LANGUAGE");
    const auto manual=QDir(steps.filePath("Help"));
    QFile reference(steps.filePath("topics.json"));
    check((language=="ru" || language=="en") && manual.exists("ru/components/ComponentGuide.json") &&
          manual.exists("ru/components/properties.json") && reference.open(QIODevice::ReadOnly),
          "isolated Russian components in "+language);
    const auto topics=QJsonDocument::fromJson(reference.readAll()).array();
    check(topics.size()==5,"component cases");
    qApp->setProperty("localManualRoot",manual.canonicalPath());
    auto* list=changer->componentsList;
    auto* button=changer->findChild<QToolButton*>("componentGuideButton");
    check(button && button->isVisible(),"reference button visible");
    const auto select=[&](const QString& name){
        for(QTreeWidgetItemIterator it(tree);*it;++it){
            if((*it)->text(0)!=name)continue;
            tree->setCurrentItem(*it,1,QItemSelectionModel::ClearAndSelect);
            tree->scrollToItem(*it);
            tree->setFocus();
            return;
        }
        check(false,"missing property "+name);
    };
    select("Amplitude");
    QTest::keyClick(tree,Qt::Key_F1,Qt::ControlModifier);
    check(!w.findChild<QDialog*>("componentGuide"),"modified F1 stays untouched");
    QTest::keyClick(tree,Qt::Key_F1);
    QTest::qWait(35);
    auto* view=changer->findChild<QDialog*>("componentGuide");
    check(view && view->isVisible() && !view->isModal(),"nonmodal component guide");
    check(language=="en" ? view->windowTitle().contains("Russian") :
          view->windowTitle().contains(QStringLiteral("Справочник")),"reference language");
    auto* types=view->findChild<QListWidget*>("componentGuideTypes");
    auto* fields=view->findChild<QListWidget*>("componentGuideFields");
    auto* search=view->findChild<QLineEdit*>("componentGuideSearch");
    auto* details=view->findChild<QTextBrowser*>("componentGuideDetails");
    check(types && types->count()==325 && fields && search && details && !details->openLinks() &&
          !details->openExternalLinks(),"all 325 types, no external links");
    QJsonArray observed;
    const auto inspect=[&](int index){
        const auto row=topics.at(index).toObject();
        QTest::qWait(25);
        check(view->isVisible() && view->grab().save(steps.filePath(QString("component-0%1.png").arg(index+1))),
              "capture "+row.value("registered").toString());
        check(changer->findChildren<QDialog*>("componentGuide").size()==1 &&
              types->currentItem() && fields->currentItem() &&
              types->currentItem()->data(Qt::UserRole).toString()==row.value("library").toString() &&
              types->currentItem()->data(Qt::UserRole+1).toString()==row.value("registered").toString() &&
              fields->currentItem()->text()==row.value("property").toString(),
              "selected "+row.value("registered").toString()+"."+row.value("property").toString());
        observed.append(details->toPlainText());
    };
    inspect(0);
    view->hide();
    w.activateWindow();
    QTest::qWait(25);

    // F1 must not commit an unfinished edit by transferring focus to the guide.
    select("Amplitude");
    list->propertyEditValue();
    QTest::qWait(30);
    QPointer<QLineEdit> editor=tree->viewport()->findChild<QLineEdit*>();
    check(editor && editor->isVisible(),"inline editor");
    editor->selectAll();
    QTest::keyClicks(editor.data(),"0.625");
    QTest::keyClick(editor.data(),Qt::Key_F1);
    QTest::qWait(30);
    check(!view->isVisible() && QToolTip::isVisible() && QToolTip::text().contains("NPGenerator") &&
          QToolTip::text().contains("Amplitude") && details->toPlainText()==observed.at(0).toString(),
          "F1 from the inline editor shows an Amplitude preview");
    check(editor && editor->isVisible() && editor->hasFocus() && editor->text()=="0.625",
          "F1 preserves the inline draft: "+(editor ? editor->text() : QString("closed"))+
          " value="+tree->currentItem()->data(1,Qt::UserRole).toString()+
          " dirty="+QString::number(w.hasUnsavedModelChanges()));
    check(tree->currentItem()->data(1,Qt::UserRole).toDouble()==1 && !w.hasUnsavedModelChanges(),
          "F1 preserves the inline draft and model");
    QTest::keyClick(editor.data(),Qt::Key_Escape);
    QTest::qWait(30);
    check((!editor || !editor->isVisible()) && tree->currentItem()->data(1,Qt::UserRole).toDouble()==1 &&
          !w.hasUnsavedModelChanges(),"Escape discards the draft");

    list->componentSelectedFromScheme("CSNM");
    list->openTabN(0);
    QTest::qWait(110);
    select("Gain");
    QTest::keyClick(tree,Qt::Key_F1);
    inspect(1);
    for(int index=2;index<topics.size();++index){
        const auto row=topics.at(index).toObject();
        search->setFocus();
        search->selectAll();
        QTest::keyClicks(search,(row.value("library").toString()+" "+
                                  row.value("registered").toString()+"."+
                                  row.value("property").toString()).toLower());
        inspect(index);
    }
    search->setText("UnknownLibrary NArticleNeuron Gain");
    check(!types->count() && !fields->count() && !details->toPlainText().contains("NArticleNeuron"),
          "no fallback to another library");
    search->setText("BasicLib");
    check(types->count()>0,"library search");
    for(int row=0;row<types->count();++row)
        if(types->item(row)->data(Qt::UserRole).toString()!="BasicLib")
            check(false,"BasicLib excludes CvBasicLib");
    view->hide();
    w.activateWindow();
    QTest::qWait(25);
    list->setComponentTreeEmbedded(true);
    auto* nodes=list->findChild<UComponentListTreeWidgetModern*>();
    check(nodes && nodes->isVisible() && nodes->currentItem(),"component tree visible");
    nodes->setCurrentItem(nodes->currentItem(),0,QItemSelectionModel::ClearAndSelect);
    QTest::keyClick(nodes,Qt::Key_F1);
    check(view->isVisible() && types->currentItem() && types->currentItem()->data(Qt::UserRole+1)=="NArticleNeuron" &&
          !fields->currentItem(),"component F1 ignores previously selected field");
    view->hide();
    list->setComponentTreeEmbedded(false);
    list->componentSelectedFromScheme("PGenerator");
    list->openTabN(0);
    QTest::qWait(110);
    select("Amplitude");
    button->click();
    check(view->isVisible() && details->toPlainText()==observed.at(0).toString(),
          "component button and F1 agree");
    delete view;

    // The test owns this disposable copy. Incomplete data must not display
    // the previous selection or borrow a property from another class.
    const auto file=manual.filePath("ru/components/properties.json");
    check(QFile::rename(file,file+".held"),"withhold one dictionary");
    button->click();
    auto* missing=changer->findChild<QDialog*>("componentGuide");
    auto* empty=missing ? missing->findChild<QListWidget*>("componentGuideTypes") : nullptr;
    auto* notice=missing ? missing->findChild<QTextBrowser*>("componentGuideDetails") : nullptr;
    check(missing && missing->isVisible() && empty && !empty->count() && notice &&
          !notice->toPlainText().isEmpty() && !notice->toPlainText().contains("NPGenerator"),
          "incomplete catalogue gives a diagnostic");
    missing->hide();
    check(QFile::rename(file+".held",file),"restore the disposable copy");
    // The row, menu and XML window have different F1 destinations. Exercise
    // the real ActionsContextMenu instead of constructing a surrogate menu.
    w.activateWindow();
    QTest::qWait(25);
    const auto article=[&](const QString& anchor,const QString& name){
        QTest::qWait(25);
        auto* guide=w.findChild<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        auto* browser=guide ? guide->findChild<QTextBrowser*>() : nullptr;
        const auto expected=QFileInfo(manual.filePath(language+"/component-property-editor.html"));
        check(guide && guide->isVisible() && browser && browser->source().isLocalFile() &&
              expected.isFile() && expected.canonicalFilePath()==QFileInfo(browser->source().toLocalFile()).canonicalFilePath() &&
              browser->source().fragment()==anchor && !browser->toPlainText().trimmed().isEmpty(),
              "inspector article "+name+" "+anchor);
        if(name=="xml-window" || name=="menu-edit")
            check(guide->grab().save(steps.filePath("inspector-"+name+".png")),"capture "+name);
        guide->hide();
        w.activateWindow();
        QTest::qWait(25);
    };
    tree->clearSelection();
    tree->setFocus();
    QTest::keyClick(tree,Qt::Key_F1);
    article({},"no-selection");
    check(!missing->isVisible(),"no stale component on empty selection");
    QAction* showXml=nullptr;
    for(const auto& anchor:QStringList{"edit","xml","clipboard"}){
        select("Amplitude");
        auto* item=tree->currentItem();
        const auto pt=tree->visualItemRect(item).center();
        QAction* action=nullptr;
        for(auto* candidate:tree->actions())
            if(candidate->property("helpTopic")=="component-property-editor.html#"+anchor){
                action=candidate;
                break;
            }
        check(action && action->isEnabled() && action->isVisible(),"inspector action "+anchor);
        if(anchor=="xml")showXml=action;
        QSignalSpy spy(action,&QAction::triggered);
        bool sent=false;
        QTimer::singleShot(25,tree,[&]{
            auto* menu=qobject_cast<QMenu*>(QApplication::activePopupWidget());
            check(menu && menu->isVisible() && menu->actions().contains(action),"inspector menu "+anchor);
            menu->setActiveAction(action);
            check(menu->activeAction()==action,"highlighted "+anchor);
            sent=true;
            QTest::keyClick(menu,Qt::Key_F1);
        });
        QContextMenuEvent event(QContextMenuEvent::Mouse,pt,tree->viewport()->mapToGlobal(pt));
        QApplication::sendEvent(tree->viewport(),&event);
        check(sent && spy.isEmpty() && !QApplication::activePopupWidget(),"menu did not execute "+anchor);
        article(anchor,"menu-"+anchor);
    }
    check(showXml && !list->findChild<UPropertyXMLWidget*>(),"XML was not opened by F1");
    showXml->trigger();
    QTest::qWait(25);
    auto* xml=list->findChild<UPropertyXMLWidget*>();
    check(xml && xml->isVisible(),"XML opened on explicit request");
    QTest::keyClick(xml,Qt::Key_F1);
    article("xml","xml-window");
    check(xml->isVisible(),"XML stays open");
    xml->reject();
    check(!w.hasUnsavedModelChanges(),"inspector commands unchanged");
    QFile output(steps.filePath("component-help.json"));
    const auto text=QJsonDocument(observed).toJson();
    check(output.open(QIODevice::WriteOnly|QIODevice::NewOnly) && output.write(text)==text.size(),
          "reference text collected");
}

} // namespace designer_test
