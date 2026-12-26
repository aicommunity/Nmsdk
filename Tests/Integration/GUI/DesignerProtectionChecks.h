#pragma once
#include <QTest>
#include <QFileDialog>
#include <QMimeData>
#include <QMessageBox>
#include <QDropEvent>
#include <QSignalBlocker>
#include <QTreeWidgetItemIterator>

// Run only on a fresh Fig5 fixture. Do not exercise the failure path on a user project.
namespace designer_test {
inline void checkProject(UGEngineControlWidget& w,RDK::UApplication& app,const QString& out)
{
    const auto mode=qEnvironmentVariable("NMSDK_DESIGN_CHECK");
    const auto project=QDir(out).filePath("Bin/Configs/Test");
    const auto current=QString::fromLocal8Bit(app.GetProjectPath().c_str());
    QFile log(out+"events.txt");
    if(!log.open(QIODevice::WriteOnly))std::_Exit(2);
    auto check=[&](bool ok,const QString& text){
        log.write((QString(ok?"OK ":"FAIL ")+text+"\n").toUtf8());
        log.flush();
        if(!ok)std::_Exit(3);
    };
    check(app.GetProjectOpenFlag() && !QDir(project).canonicalPath().isEmpty() &&
          QDir(project).canonicalPath()==QDir(current).canonicalPath() &&
          QFileInfo::exists(out+"fixture.flag"),"isolated Fig5");
    w.showNormal();w.resize(1366,728);QTest::qWait(150);
    auto view=[&]()->UModernDiagramView*{
        for(auto* v:w.findChildren<QGraphicsView*>())
            if(auto* diagram=dynamic_cast<UModernDiagramView*>(v))
                if(diagram->isVisible())return diagram;
        return nullptr;
    };
    auto contains=[&](QString name){
        auto* v=view();
        if(v && v->scene())for(auto* item:v->scene()->items())
            if(auto* node=dynamic_cast<UModernDiagramNodeItem*>(item))
                if(node->nodeName==name)return true;
        return false;
    };
    check(contains("CSNM") && contains("IaF"),"original cells");
    if(mode=="reopen")check(contains("ArticleNeuron"),"saved cell in fresh process");
    else if(mode=="keys"){
        UQuickLinkDialog dialog(&w,"",&app);
        dialog.show();QTest::qWait(100);
        auto trees=dialog.findChildren<QTreeWidget*>();
        auto fields=dialog.findChildren<QLineEdit*>();
        check(trees.size()==2 && fields.size()==2,"link controls");
        auto select=[&](QString name){
            for(auto* tree:trees){
                tree->expandAll();
                for(QTreeWidgetItemIterator iter(tree);*iter;++iter){
                    auto* item=*iter;
                    if(item->parent() && item->text(0)+"."+item->text(1)==name){
                        tree->scrollToItem(item);
                        QTest::mouseClick(tree->viewport(),Qt::LeftButton,Qt::NoModifier,tree->visualItemRect(item).center());
                        return tree;
                    }
                }
            }
            return static_cast<QTreeWidget*>(nullptr);
        };
        check(select("PGenerator.Output")!=nullptr,"generator output");
        auto* inputs=select("IaF.Input");
        check(inputs && dialog.getSelectedInput()=="IaF.Input","mouse input");
        inputs->setFocus();
        for(int i=0;i<32 && inputs->currentItem() && inputs->currentItem()->text(0)!="CSNM";++i)
            QTest::keyClick(inputs,Qt::Key_Down);
        if(inputs->currentItem() && !inputs->currentItem()->parent())QTest::keyClick(inputs,Qt::Key_Down);
        check(dialog.getSelectedInput()=="CSNM.Input","keyboard input");
        inputs->currentItem()->parent()->setExpanded(false);
        check(dialog.getSelectedInput().isEmpty(),"collapsed input rejected");
        inputs->expandAll();
        check(select("CSNM.Input") && dialog.getSelectedInput()=="CSNM.Input","mouse and keyboard agree");
        for(auto* field:fields)field->setText("NO_SUCH_PROPERTY");
        static_cast<QDialog&>(dialog).accept();
        check(dialog.getSelectedInput().isEmpty() && dialog.getSelectedOutput().isEmpty() &&
              dialog.result()!=QDialog::Accepted && dialog.isVisible(),"filtered connection rejected");
    }else{
        auto* canvas=view()->viewport();
        const QPoint point(int(canvas->width()*.42),int(canvas->height()*.82));
        QMimeData mime;
        QByteArray payload;
        QDataStream stream(&payload,QIODevice::WriteOnly);
        stream<<QStringLiteral("NArticleNeuron");
        mime.setData("Component",payload);
        QDragEnterEvent enter(point,Qt::MoveAction,&mime,Qt::LeftButton,Qt::NoModifier);
        QApplication::sendEvent(canvas,&enter);
        QDragMoveEvent move(point,Qt::MoveAction,&mime,Qt::LeftButton,Qt::NoModifier);
        QApplication::sendEvent(canvas,&move);
        QDropEvent drop(point,Qt::MoveAction,&mime,Qt::LeftButton,Qt::NoModifier);
        QApplication::sendEvent(canvas,&drop);QTest::qWait(150);
        check(contains("ArticleNeuron"),"unsaved cell");
        auto read=[&]{
            QFile model(project+"/Model_00.xml");
            check(model.open(QFile::ReadOnly),"read model");
            return model.readAll();
        };
        const auto original=read();
        int prompts=0,errors=0,choosers=0;
        QTimer timer;
        QObject::connect(&timer,&QTimer::timeout,&w,[&]{
            QSignalBlocker block(&timer);
            auto* active=QApplication::activeModalWidget();
            if(auto* box=qobject_cast<QMessageBox*>(active)){
                if(box->button(QMessageBox::Save)){
                    ++prompts;
                    auto choice=mode=="discard"?QMessageBox::Discard:mode=="cancel"?QMessageBox::Cancel:QMessageBox::Save;
                    box->button(choice)->click();
                }else if(box->button(QMessageBox::No))box->button(QMessageBox::No)->click();
                else{++errors;box->reject();}
            }else if(auto* chooser=qobject_cast<QFileDialog*>(active)){
                ++choosers;
                chooser->reject();
            }
        });
        timer.start(80);
        auto invoke=[&](const char* id){
            auto* action=w.findChild<QAction*>(id);
            check(action && action->isEnabled(),id);
            action->trigger();QTest::qWait(80);
        };
        if(mode=="cancel"){
            QCoreApplication::setAttribute(Qt::AA_DontUseNativeDialogs);
            invoke("actionCreateSimple");
            check(choosers==1 && !prompts && app.GetProjectOpenFlag() && contains("ArticleNeuron") &&
                  read()==original,"folder cancellation keeps cell and original file");
        }
        const QString path=project+"/Parameters_00.xml";
        if(mode=="failed")
            check(QFile::rename(path,path+".orig") && QDir().mkdir(path),"simulate an unwritable parameter file");
        invoke("actionCloseConfig");
        check(prompts==1,"one explicit decision");
        if(mode=="failed"){
            check(app.GetProjectOpenFlag() && contains("ArticleNeuron") && errors==1,"save failure keeps edits");
            check(QDir().rmdir(path) && QFile::rename(path+".orig",path),"release fixture");
            invoke("actionCloseConfig");
            check(prompts==2 && !app.GetProjectOpenFlag(),"retry save succeeds");
        }else if(mode=="cancel")check(app.GetProjectOpenFlag() && contains("ArticleNeuron") &&
                                      read()==original && !errors,"close cancelled");
        else check(!app.GetProjectOpenFlag() && !errors && (read()==original)==(mode=="discard"),"explicit save or discard");
    }
    check(true,"PASS");
    std::_Exit(0);
}
}
