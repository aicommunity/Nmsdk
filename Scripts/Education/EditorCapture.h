#pragma once
#include "UComponentsListWidgetModern.h"
#include <QHelpEvent>
#include <QToolTip>
#include <QTextDocument>
#include <QFile>
#include <QDir>
#include <QTabWidget>
#include <QTreeWidgetItemIterator>

namespace EducationTest {
inline bool grabTip(const QDir& out, const QString& name)
{
    for(auto *w : QApplication::topLevelWidgets())
        if(w->isVisible() && w->windowType()==Qt::ToolTip)
            return w->grab().save(out.filePath(name+".png"));
    return false;
}

// Exercise the real delegates with a disposable Fig5 copy under the offscreen plugin.
inline int editorCheck(const QString& path)
{
    if(QApplication::platformName()!="offscreen") return 20;
    QDir out(path);
    QFile log(out.filePath("editor.txt"));
    if(!log.open(QIODevice::WriteOnly)) return 21;
    auto record=[&](QString text){ log.write(text.toUtf8()+"\n"); log.flush(); };
    UComponentsListWidgetModern *panel=nullptr;
    for(auto *widget: QApplication::allWidgets())
        if(auto *p=qobject_cast<UComponentsListWidgetModern*>(widget)) {
            panel=p;
            if(p->isVisible()) break;
        }
    if(!panel) return 22;
    auto *tabs=panel->findChild<QTabWidget*>("tabWidgetComponentInfo");
    auto *parameters=panel->findChild<QWidget*>("tabParameters");
    if(!tabs || !parameters) return 23;
    for(bool unified:{false,true}) {
        const QString mode=unified?"unified":"tabbed";
        panel->setPropertyListPresentation(unified?PropertyListPresentation::UnifiedGrouped:
                                                   PropertyListPresentation::Tabbed);
        if(!unified) tabs->setCurrentWidget(parameters);
        panel->componentSelectedFromScheme("CSNM");
        auto *tree=tabs->currentWidget()->findChild<QTreeWidget*>();
        if(!tree) return 24;
        record(mode+" "+tree->objectName()+" "+QString::number(tree->topLevelItemCount()));
        auto *label=panel->findChild<QLabel*>("labelComponentClassName");
        if(!label) return 38;
        record("class "+label->text());
        auto lookup=[&](QString name)->QTreeWidgetItem*{
            auto items=tree->findItems(name,Qt::MatchExactly|Qt::MatchRecursive,0);
            return items.size()==1?items.first():nullptr;
        };
        auto *gain=lookup("Gain");
        if(!gain) return 25;
        auto initial=gain->data(1,Qt::UserRole).toString();
        record("before "+initial);
        if(initial.toDouble()!=.3) return 26;
        tree->setCurrentItem(gain,1);
        tree->scrollToItem(gain,QAbstractItemView::PositionAtCenter);
        auto edit=[&](QString text){
            auto index=tree->currentIndex();
            auto *delegate=tree->itemDelegate(index);
            QStyleOptionViewItem option;
            option.rect=tree->visualRect(index);
            QScopedPointer<QWidget> editor(delegate->createEditor(tree->viewport(),option,index));
            auto *line=qobject_cast<QLineEdit*>(editor.data());
            if(!line) return false;
            delegate->setEditorData(line,index);
            line->setText(text);
            delegate->setModelData(line,tree->model(),index);
            return true;
        };
        if(!edit("0.125x")) return 27;
        record("message "+QToolTip::text());
        if(!QToolTip::text().contains("Gain") || !grabTip(out,mode+"-error")) return 28;
        if(gain->data(1,Qt::UserRole).toString()!=initial) return 29;
        panel->reloadPropertys(true);
        gain=lookup("Gain");
        if(!gain || gain->data(1,Qt::UserRole).toString()!=initial) return 30;
        record("rejected "+gain->text(1));
        tree->setCurrentItem(gain,1);
        if(!edit("0,125")) return 31;
        panel->reloadPropertys(true);
        gain=lookup("Gain");
        if(!gain || gain->data(1,Qt::UserRole).toString().toDouble()!=.125) return 32;
        record("accepted "+gain->text(1));
        tree->setCurrentItem(gain,1);
        if(!edit(initial)) return 33;
        auto *coord=lookup("Coord");
        if(!coord) return 39;
        const QString saved=coord->data(1,Qt::UserRole).toString();
        tree->setCurrentItem(coord,1);
        if(!edit("7 8 error") || !QToolTip::text().contains("Coord")) return 40;
        panel->reloadPropertys(true);
        coord=lookup("Coord");
        if(!coord || coord->data(1,Qt::UserRole).toString()!=saved) return 41;
        record("coord "+saved);
        tree->setColumnWidth(0,245);
        for(QString key:{"Mode","SynapseSites","Nd"}) {
            auto *item=lookup(key);
            if(!item) return 34;
            tree->setCurrentItem(item,0);
            tree->scrollToItem(item,QAbstractItemView::PositionAtCenter);
            auto point=tree->visualRect(tree->currentIndex()).center();
            QHelpEvent help(QEvent::ToolTip,point,tree->viewport()->mapToGlobal(point));
            QApplication::sendEvent(tree->viewport(),&help);
            QTextDocument doc;
            doc.setHtml(item->toolTip(0));
            record(key+" "+doc.toPlainText().replace('\n',' '));
            if(item->toolTip(0).isEmpty() || QToolTip::text()!=item->toolTip(0)) return 35;
            if(!grabTip(out,mode+"-"+key)) return 36;
        }
        if(!tree->grab().save(out.filePath(mode+".png"))) return 37;
        auto hints=[&](QTreeWidget *view){
            for(QTreeWidgetItemIterator it(view); *it; ++it) {
                if((*it)->childCount() || (*it)->toolTip(0).isEmpty()) continue;
                QTextDocument text;
                text.setHtml((*it)->toolTip(0));
                record("hint\t"+mode+"\t"+(*it)->text(0)+"\t"+text.toPlainText().simplified());
            }
        };
        hints(tree);
        if(!unified) {
            for(auto name:{"tabInputs","tabOutputs","tabState"}) {
                auto *page=panel->findChild<QWidget*>(name);
                if(!page) return 42;
                tabs->setCurrentWidget(page);
                panel->reloadPropertys(true);
                auto *view=page->findChild<QTreeWidget*>();
                if(!view) return 43;
                hints(view);
            }
        }
    }
    return 0;
}
}
