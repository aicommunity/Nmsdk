#pragma once
#include "UComponentsListWidgetModern.h"
#include <QHelpEvent>
#include <QDialogButtonBox>
#include <QPlainTextEdit>
#include <QTimer>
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

// Invoke the same modal dialog as the inspector's Edit command.
inline int matrixCheck(UComponentsListWidgetModern* panel, QTabWidget* tabs, QWidget* parameters,
                       const QDir& out, QFile& log, bool unified)
{
    panel->setPropertyListPresentation(unified ? PropertyListPresentation::UnifiedGrouped :
                                                PropertyListPresentation::Tabbed);
    if(!unified) tabs->setCurrentWidget(parameters);
    panel->componentSelectedFromScheme("MatrixSource");
    if(!unified) tabs->setCurrentWidget(parameters);
    panel->reloadPropertys(true);
    auto *tree=tabs->currentWidget()->findChild<QTreeWidget*>();
    if(!tree) return 50;
    auto read=[&]() -> QString {
        auto items=tree->findItems("DoubleMatrix",Qt::MatchExactly|Qt::MatchRecursive,0);
        if(items.size()!=1) return {};
        tree->setCurrentItem(items.first(),1);
        tree->scrollToItem(items.first(),QAbstractItemView::PositionAtCenter);
        return items.first()->data(1,Qt::UserRole).toString();
    };
    const QString initial=read();
    if(initial.count('\n')!=1) {
        log.write(tree->objectName().toUtf8()+"\n");
        for(QTreeWidgetItemIterator it(tree); *it; ++it)
            log.write((*it)->text(0).toUtf8()+"="+(*it)->data(1,Qt::UserRole).toString().toUtf8()+"\n");
        return 51;
    }
    const QString good=qEnvironmentVariable("NMSDK_EDUCATION_MATRIX_VALUE");
    if(good.isEmpty()) return 52;
    const QStringList edits={"1 2\n3 4","8 9\n10 error","8 9\n10","8 9\n10 1e9999",good};
    for(int i=0;i<edits.size();++i) {
        const QString before=read();
        if(before!=initial) return 53;
        QTimer timer;
        timer.setSingleShot(true);
        bool visited=false;
        QObject::connect(&timer,&QTimer::timeout,&timer,[&]() {
            auto *dialog=qobject_cast<QDialog*>(QApplication::activeModalWidget());
            if(!dialog) return;
            auto *edit=dialog->findChild<QPlainTextEdit*>();
            auto *box=dialog->findChild<QDialogButtonBox*>();
            if(!edit || !box || edit->toPlainText()!=before) { dialog->reject(); return; }
            auto *button=box->button(i==0 ? QDialogButtonBox::Cancel : QDialogButtonBox::Ok);
            if(!button) { dialog->reject(); return; }
            edit->setPlainText(edits.at(i));
            if(!dialog->grab().save(out.filePath(QString("matrix-%1.png").arg(i)))) {
                dialog->reject(); return;
            }
            visited=true;
            button->click();
        });
        timer.start(80);
        panel->propertyEditValue();
        if(!visited) return 54;
        if(i>0 && i<4) {
            if(!QToolTip::text().contains("DoubleMatrix") ||
               !grabTip(out,QString("rejected-%1").arg(i))) return 55;
        }
        panel->reloadPropertys(true);
        const QString after=read();
        log.write((QString::number(i)+"\t"+before.simplified()+"\t"+after.simplified()+"\n").toUtf8());
        log.flush();
        if(after.count('\n')!=1 || (i<4 && after!=initial)) return 56;
    }
    return 0;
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
    if(qEnvironmentVariableIsSet("NMSDK_EDUCATION_MATRIX_VALUE"))
        return matrixCheck(panel,tabs,parameters,out,log,qEnvironmentVariableIsSet("NMSDK_EDUCATION_UNIFIED"));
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
