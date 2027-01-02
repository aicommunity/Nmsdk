#pragma once
#include <QTest>
#include <QDialogButtonBox>
#include <QTemporaryDir>
#include "ProjectFileChecks.h"
#include "UGuiShellController.h"
#include "UWatch.h"
#include "UProjectDescriptionWindow.h"
#include "../../../Rdk/Core/Application/ProjectFileSet.h"
#include "../../../Rdk/Core/Application/ProjectDisk.h"
#include "../../../Rdk/GUI/Qt/ProjectSettingsWriter.h"
#include "UModernDiagramWidget.h"
#include <QInputDialog>
#include <QCheckBox>
#include <QMenu>
#include <QFileDialog>
#include <QMimeData>
#include <QMessageBox>
#include <QDropEvent>
#include <QSignalBlocker>
#include <QTreeWidgetItemIterator>
#include "DesignerAddressChecks.h"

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
    auto add=[&](QString type,double x,double y){
        check(view()!=nullptr,"visible diagram");
        auto* canvas=view()->viewport();
        const QPoint point(int(canvas->width()*x),int(canvas->height()*y));
        QMimeData mime;
        QByteArray payload;
        QDataStream stream(&payload,QIODevice::WriteOnly);
        stream<<type;
        mime.setData("Component",payload);
        QDragEnterEvent enter(point,Qt::MoveAction,&mime,Qt::LeftButton,Qt::NoModifier);
        QApplication::sendEvent(canvas,&enter);
        QDragMoveEvent move(point,Qt::MoveAction,&mime,Qt::LeftButton,Qt::NoModifier);
        QApplication::sendEvent(canvas,&move);
        QDropEvent drop(point,Qt::MoveAction,&mime,Qt::LeftButton,Qt::NoModifier);
        QApplication::sendEvent(canvas,&drop);QTest::qWait(150);
        check(drop.isAccepted(),"drop "+type);
    };
    if(mode=="chain" || mode=="renamed"){
        const auto base=QDir(out).canonicalPath()+"/";
        const auto destination=QDir::fromNativeSeparators(QString::fromLocal8Bit(app.GetDefaultConfigsDirectory().c_str()));
        check(!app.GetProjectOpenFlag() && QFileInfo::exists(out+"fixture.flag") &&
              QDir::cleanPath(destination).startsWith(base),"private workspace");
        w.showNormal();w.resize(1366,728);QTest::qWait(150);
        QTimer timer;
        QObject::connect(&timer,&QTimer::timeout,&w,[&]{
            if(auto* box=qobject_cast<QMessageBox*>(QApplication::activeModalWidget())){
                if(box->button(QMessageBox::Yes) && box->text().contains("Autocreate"))
                    box->button(QMessageBox::Yes)->click();
                else{log.write(box->text().toUtf8());log.flush();box->reject();}
            }
        });
        timer.start(125);
        auto action=[&](QString name){
            auto* command=w.findChild<QAction*>("action"+name);
            check(command && command->isEnabled(),name);
            command->trigger();
            QTest::qWait(150);
        };
        action("CreateSimple");
        check(app.GetProjectOpenFlag(),"empty project created");
        add("NPGenerator",.13,.37);
        add("NArticleNeuron",.49,.18);
        add("NArticleNeuron",.75,.71);
        auto command=[&](QString name,QString text){
            auto* v=view();
            UModernDiagramNodeItem* target=nullptr;
            for(auto* item:v->scene()->items())
                if(auto* node=dynamic_cast<UModernDiagramNodeItem*>(item))
                    if(node->nodeName==name)target=node;
            check(target!=nullptr,"target "+name);
            const QPointF center=target->sceneBoundingRect().center();
            v->centerOn(center);
            QTest::mouseClick(v->viewport(),Qt::RightButton,Qt::NoModifier,
                              v->mapFromScene(center));
            QTest::qWait(120);
            auto* menu=qobject_cast<QMenu*>(QApplication::activePopupWidget());
            QAction* found=nullptr;
            if(menu)for(auto* a:menu->actions())if(a->text().startsWith(text))found=a;
            check(found && found->isEnabled(),text);
            auto* diagram=w.findChild<UModernDiagramWidget*>();
            check(diagram && diagram->isAncestorOf(v),"diagram owner");
            // A timer can rebuild the scene while the context menu is open.
            diagram->clearDiagram();
            check(!contains(name),"scene items removed during popup");
            diagram->updateScheme(true);
            check(contains(name),"target still exists after redraw");
            menu->hide();
            return found;
        };
        QString first="ArticleNeuron",second="ArticleNeuron2";
        if(mode=="renamed"){
            auto rename=[&](QString from,QString to){
                auto* a=command(from,"Rename");
                QTimer::singleShot(100,&w,[&]{
                    auto* d=qobject_cast<QInputDialog*>(QApplication::activeModalWidget());
                    check(d!=nullptr,"rename field");
                    d->setTextValue(to);d->accept();
                });
                a->trigger();QTest::qWait(100);
                check(contains(to),"renamed "+to);
            };
            rename(first,"DendriteA");rename(second,"DendriteB");
            first="DendriteA";second="DendriteB";
        }
        auto link=[&](QString source,QString target){
            const auto port=source+(source=="PGenerator"?".Output":".Signal");
            auto* a=command(source,"Quick Link");
            QTimer::singleShot(120,&w,[&]{
                auto* d=qobject_cast<UQuickLinkDialog*>(QApplication::activeModalWidget());
                check(d!=nullptr,"link dialog");
                for(auto* tree:d->findChildren<QTreeWidget*>()){
                    tree->expandAll();
                    for(QTreeWidgetItemIterator it(tree);*it;++it){
                        auto* row=*it;
                        const auto path=row->text(0)+"."+row->text(1);
                        if(path!=port && path!=target+".Input")continue;
                        tree->scrollToItem(row);
                        QTest::mouseClick(tree->viewport(),Qt::LeftButton,Qt::NoModifier,tree->visualItemRect(row).center());
                    }
                }
                check(d->getSelectedOutput()==port && d->getSelectedInput()==target+".Input",
                      source+" to "+target);
                if(source==first){
                    bool explained=false;
                    for(auto* label:d->findChildren<QLabel*>())
                        explained|=label->text().contains("Output size 1 × 1");
                    check(explained,"visible single-channel width");
                }
                d->accept();check(!d->isVisible(),"compatible");
            });
            a->trigger();QTest::qWait(130);
        };
        link("PGenerator",first);
        link(first,second);
        int edges=0;
        for(auto* i:view()->scene()->items())if(dynamic_cast<UModernDiagramLinkItem*>(i))++edges;
        check(edges==2,"two links");
        action("SaveConfig");action("Step");
        w.grab().save(out+"chain.png");
        check(true,"PASS");
        std::_Exit(0);
    }
    check(app.GetProjectOpenFlag() && !QDir(project).canonicalPath().isEmpty() &&
          QDir(project).canonicalPath()==QDir(current).canonicalPath() &&
          QFileInfo::exists(out+"fixture.flag"),"isolated Fig5");
    w.showNormal();w.resize(1366,728);QTest::qWait(150);
    check(contains("CSNM") && contains("IaF"),"original cells");
#ifdef NMSDK_GUI_PRESENCE
    if(mode=="address"){
        checkAddresses(w,app,project,check);
        check(true,"PASS");
        std::_Exit(0);
    }
#endif
    if(mode=="description"){
        const auto text=QStringLiteral("# Fig5\nИзменённая амплитуда\n");
        QFile readme(project+"/README.md");
        auto read=[&]{
            check(readme.open(QIODevice::ReadOnly),"open README for verification");
            const auto bytes=readme.readAll();
            readme.close();
            return bytes;
        };
        auto replace=[&](const QByteArray& bytes){
            check(readme.open(QIODevice::WriteOnly|QIODevice::Truncate) && readme.write(bytes)==bytes.size(),
                  "external README change on disposable copy");
            readme.close();
        };
        const auto original=read();
        const auto source=app.GetProjectConfig().ProjectDescription;
        const auto signature=w.property("savedProjectSignature").toByteArray();
        auto* action=w.findChild<QAction*>("actionProjectDescription");
        check(action && action->isEnabled(),"description command enabled");
        action->trigger();
        QTest::qWait(100);
        auto* dialog=w.findChild<UProjectDescriptionWindow*>();
        auto* edit=dialog?dialog->findChild<QPlainTextEdit*>():nullptr;
        check(edit && dialog->isVisible(),"open description editor");
        auto invoke=[&](const char* name){
            check(QMetaObject::invokeMethod(dialog,name,Qt::DirectConnection),name);
        };
        invoke("toggleEditMode");
        edit->setPlainText(text);
        invoke("toggleEditMode");
        check(dialog->hasUnsavedChanges() && !edit->isVisible(),"preview unsaved text");
        int warnings=0,questions=0;
        QTimer timer;
        QObject::connect(&timer,&QTimer::timeout,&w,[&]{
            if(auto* box=qobject_cast<QMessageBox*>(QApplication::activeModalWidget())){
                if(box->button(QMessageBox::Yes) && box->button(QMessageBox::Cancel)){
                    ++questions;
                    check(box->defaultButton()==box->button(QMessageBox::Cancel),"safe default for autosave");
                    box->button(questions==2?QMessageBox::Yes:QMessageBox::Cancel)->click();
                }else{
                    ++warnings;
                    box->reject();
                }
            }
        });
        timer.start(60);
        replace("other author\n");
        invoke("saveReadme");
        dialog->AUpdateInterface();
        check(warnings==1 && dialog->hasUnsavedChanges() && edit->toPlainText()==text &&
              read()=="other author\n" && app.GetProjectConfig().ProjectDescription==source &&
              RDK::project_files::lastSaveStatus(app)=="disk_conflict","external edit and draft preserved");
        replace(original);
        invoke("saveReadme");
        check(warnings==1 && read()==text.toUtf8() && !dialog->hasUnsavedChanges() &&
              app.GetProjectConfig().ProjectDescription==text.toUtf8().toStdString() &&
              w.property("savedProjectSignature").toByteArray()==signature,"only README acknowledged");
        check(dialog->close(),"close clean editor");
        auto config=app.GetProjectConfig();
        config.ProjectAutoSaveFlag=true;
        check(app.SetProjectConfig(config) && app.SaveProjectConfig() && w.shellController(),
              "enable autosave on isolated project");
        replace("external revision\n");
        auto* autosave=w.findChild<QCheckBox*>("checkBoxAutosaveProject");
        check(autosave!=nullptr,"autosave control");
        const auto ini=[&]{
            QFile xml(project+"/project.ini");
            check(xml.open(QIODevice::ReadOnly),"read configuration");
            return xml.readAll();
        };
        const auto originalIni=ini();
        autosave->setChecked(true);
        autosave->setChecked(false);
        check(questions==1 && autosave->isChecked() && app.GetProjectConfig().ProjectAutoSaveFlag,
              "cancel keeps autosave enabled");
        autosave->setChecked(false);
        check(questions==2 && !autosave->isChecked() && !app.GetProjectConfig().ProjectAutoSaveFlag &&
              ini()==originalIni && read()=="external revision\n","explicit opt-out changes memory only");
        check(app.SetProjectConfig(config),"restore autosave to exercise exit");
        autosave->setChecked(true);
        auto* change=w.findChild<QAction*>("switch-neuron-lab");
        check(change && change->isEnabled(),"laboratory available in mode menu");
        change->trigger();
        QTest::qWait(100);
        QPointer<QWidget> lab;
        for(auto* window:QApplication::topLevelWidgets()){
            auto* labAction=window->findChild<QAction*>("switch-neuron-lab");
            if(window->isVisible() && labAction && labAction->isChecked())lab=window;
        }
        check(lab && !w.isVisible(),"active laboratory and hidden Designer");
        lab->close();
        check(warnings==2 && !w.shellController()->isExiting() && app.GetProjectOpenFlag() &&
              RDK::project_files::lastSaveStatus(app)=="disk_conflict" && read()=="external revision\n",
              "hidden Designer cancels exit after an autosave conflict");
        // Return to the application loop. A queued quit would skip the retry.
        log.close();
        QTimer::singleShot(150,&w,[&w,&app,lab,project,text,out]{
            QFile events(out+"events.txt");
            if(!events.open(QIODevice::Append))std::_Exit(2);
            auto verify=[&](bool ok,const QByteArray& message){
                events.write((ok?"OK ":"FAIL ")+message+"\n");
                events.flush();
                if(!ok)std::_Exit(3);
            };
            QFile file(project+"/README.md");
            verify(lab && lab->isVisible() && !w.isVisible() && app.GetProjectOpenFlag() &&
                   file.open(QIODevice::ReadOnly) && file.readAll()=="external revision\n",
                   "laboratory stays responsive after the conflict");
            file.close();
            const auto accepted=text.toUtf8();
            verify(file.open(QIODevice::Truncate|QIODevice::WriteOnly) && file.write(accepted)==accepted.size(),
                   "restore accepted revision on disposable copy");
            file.close();
            lab->close();
            verify(w.shellController()->isExiting() && !app.GetProjectOpenFlag() &&
                   file.open(QIODevice::ReadOnly) && file.readAll()==accepted,
                   "retry from the laboratory preserves the accepted description");
            verify(true,"PASS");
        });
        return;
    }
    if(mode=="snapshot" || mode=="copy-reopen"){
        auto* watch=w.findChild<UWatch*>();
        check(watch && watch->watchTabCount()==2,"two Watch tabs");
        auto* tab=watch->watchTabAt(0);
        const auto inspect=[&]{
            QStringList properties;
            for(int i=0;i<watch->watchTabCount();++i){
                const auto doc=watch->watchTabAt(i)->capturePlotDocument();
                for(const auto& panel:doc.panels)
                    for(const auto& series:panel.series){
                        const auto& prop=series.binding.y.prop;
                        properties.push_back(prop.component+"."+prop.property);
                    }
            }
            properties.sort();
            check(properties==QStringList({"CSNM.Output","IaF.Output","PGenerator.Output"}),
                  "Fig5 live Watch bindings "+properties.join(", "));
            const auto doc=tab->capturePlotDocument();
            check(!doc.panels.empty() && doc.panels.front().title=="Snapshot panel","edited Watch title");
        };
        if(mode=="copy-reopen"){
            inspect();
            check(w.confirmProjectChange(),"reopened copy is clean");
            check(true,"PASS");
            std::_Exit(0);
        }
        check(!app.GetProjectConfig().ProjectAutoSaveFlag && tab &&
              tab->renamePanel(0,"Snapshot panel"),"pending Watch edit");
        const auto signature=w.property("savedProjectSignature").toByteArray();
        const auto profile=[]{
            auto prefs=NMSDK::Gui::preferences();
            prefs.sync();
            QVariantMap values;
            for(const auto& key:prefs.allKeys())values.insert(key,prefs.value(key));
            return values;
        };
        const auto preferences=profile();
        const auto original=[&]{
            QMap<QString,QByteArray> files;
            for(const auto& name:QDir(project).entryList(QDir::Files|QDir::Hidden)){
                QFile f(project+"/"+name);
                check(f.open(QIODevice::ReadOnly),"read "+name);
                files.insert(name,f.readAll());
            }
            return files;
        };
        const auto before=original();
        const auto next=out+"Bin/Configs/Independent";
        const auto path=next+"/project.ini";
        {
            struct BrokenPlot final:UVisualControllerWidget{
                using UVisualControllerWidget::UVisualControllerWidget;
                void ASaveParameters(RDK::USerStorageXML&) override {
                    throw std::runtime_error("diagnostic: interrupted plot export");
                }
            } broken(&w,&app);
            broken.setAccessibleName("InterruptedPlot");
            check(!w.saveProjectCopy(path) && !QFileInfo::exists(next),"refuse incomplete layout");
        }
        check(original()==before && profile()==preferences,"failed export leaves files and preferences intact");
        check(w.saveProjectCopy(path) && QFileInfo::exists(next+"/settings.qt"),"save live Designer");
        check(original()==before && profile()==preferences,"success leaves files and preferences intact");
        check(!signature.isEmpty() && signature==w.property("savedProjectSignature").toByteArray(),
              "original saved signature retained");
        inspect();
        check(w.hasUnsavedModelChanges(),"original remains dirty");
        // Qt 5 on Windows needs a native platform window to show QMessageBox.
#ifdef Q_OS_WIN
        if(QApplication::platformName()=="windows")
#endif
        {
            int questions=0;
            QTimer timer;
            QObject::connect(&timer,&QTimer::timeout,&w,[&]{
                if(auto* box=qobject_cast<QMessageBox*>(QApplication::activeModalWidget())){
                    if(auto* cancel=box->button(QMessageBox::Cancel)){++questions;cancel->click();}
                    else box->reject();
                }
            });
            timer.start(50);
            check(!w.confirmProjectChange() && questions==1 && app.GetProjectOpenFlag(),
                  "original still prompts before discarding the Watch edit");
        }
        check(true,"PASS");
        std::_Exit(0);
    }
    if(mode=="interrupt"){
        // Use the real journal, but deliberately invalid replacement channels.
        // On startup only recovery before XML loading can open the original Fig5.
        RDK::project_files::FileSet change((project+"/project.ini").toLocal8Bit().constData());
        for(const auto* name:{"project.ini","README.md","Model_00.xml","Parameters_00.xml",
                              "States_00.xml","Interface.xml","settings.qt","History.xml"}){
            QFile f(QString::fromLocal8Bit(change.stage((project+"/"+name).toLocal8Bit().constData()).c_str()));
            check(f.open(QIODevice::WriteOnly) && f.write("interrupted")==11 && f.flush(),"prepare "+QString(name));
        }
        change.commit([](size_t n){if(n==8)std::_Exit(44);});
        check(false,"interruption did not fire");
    }
    else if(mode=="recovered"){
        check(!QFileInfo::exists(project+"/.rdk-save.pending"),"rollback complete before reading Fig5");
        check(!contains("ArticleNeuron"),"reopened original model");
#ifdef Q_OS_WIN
        // Disallow replacement of the *last* file. Serialization and backups
        // can still complete, exercising the real SaveProject rollback path.
        const auto ini=QDir::toNativeSeparators(project+"/project.ini").toStdWString();
        HANDLE held=CreateFileW(ini.c_str(),GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE,
                                nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
        check(held!=INVALID_HANDLE_VALUE,"lock last file");
        add("NArticleNeuron",.42,.82);
        const bool saved=app.SaveProject();
        const int previousMode=app.GetStorageBuildMode();
        auto config=app.GetProjectConfig();
        config.ProjectAutoSaveFlag=true;
        app.SetProjectConfig(config);
        app.SetStorageBuildMode(previousMode==1?2:1);
        CloseHandle(held);
        check(previousMode==app.GetStorageBuildMode(),"failed autosave cancels storage replacement");
        check(!saved && contains("ArticleNeuron") && app.GetProjectOpenFlag(),"late failure keeps model open");
#endif
    }
    else if(mode=="reopen"){
        check(contains("ArticleNeuron"),"saved cell in fresh process");
        int questions=0,errors=0;
        QTimer timer;
        QObject::connect(&timer,&QTimer::timeout,&w,[&]{
            auto* box=qobject_cast<QMessageBox*>(QApplication::activeModalWidget());
            if(!box)return;
            if(auto* cancel=box->button(QMessageBox::Cancel)){++questions;cancel->click();}
            else{++errors;box->reject();}
        });
        timer.start(80);
        check(w.openProjectFromGui(project+"/project.ini"),"saved project passes preflight");
        QTest::qWait(100);
        check(contains("ArticleNeuron"),"unchanged model after reopening");
        check(w.confirmProjectChange() && !questions && !errors,"opening alone is not an edit");
        auto* watch=w.findChild<UWatch*>();
        auto* tab=watch?watch->watchTabAt(0):nullptr;
        check(tab && tab->renamePanel(0,"Fig5 edited plot"),"edit only a Watch panel");
        check(!w.confirmProjectChange() && questions==1 && !errors && app.GetProjectOpenFlag(),
              "cancel protects a Watch-only edit");
        auto* save=w.findChild<QAction*>("actionSaveConfig");
        check(save && save->isEnabled(),"save available");
        save->trigger();
        check(w.confirmProjectChange() && questions==1 && !errors,"saved Watch no longer prompts");
        auto readFile=[&](const QString& name){
            QFile file(name);
            check(file.open(QIODevice::ReadOnly),"read "+name);
            return file.readAll();
        };
        check(readFile(project+"/Interface.xml").contains("Fig5 edited plot"),"Watch edit persisted");
        QTemporaryDir target(out+"copy-XXXXXX");
        check(target.isValid(),"private copy directory");
        auto copyTo=[&](QString dir){return app.CopyProject((dir+"/").toLocal8Bit().constData());};
#ifdef Q_OS_WIN
        // Keep a regular sidecar unreadable while the model itself remains writable.
        const auto sidecar=QDir::toNativeSeparators(project+"/locked.dat").toStdWString();
        const HANDLE busy=CreateFileW(sidecar.c_str(),GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
        check(busy!=INVALID_HANDLE_VALUE,"locked copy input");
        const bool copied=copyTo(target.path());
        CloseHandle(busy);
        check(!copied && QDir(target.path()).isEmpty(QDir::AllEntries|QDir::Hidden|QDir::NoDotAndDotDot)
              && app.GetProjectOpenFlag(),"copy error leaves no partial project");
#endif
        check(copyTo(target.path()),"copy succeeds after unlocking");
        for(const auto& name:QDir(project).entryList(QDir::Files|QDir::Hidden))
            check(readFile(project+"/"+name)==readFile(target.filePath(name)),"copy matches "+name);
#ifdef Q_OS_WIN
        auto config=app.GetProjectConfig();
        config.ProjectAutoSaveFlag=true;
        app.SetProjectConfig(config);
        const auto ini=QDir::toNativeSeparators(project+"/project.ini").toStdWString();
        const HANDLE held=CreateFileW(ini.c_str(),GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE,
                                      nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
        check(held!=INVALID_HANDLE_VALUE && w.shellController(),"late autosave failure fixture");
        const auto original=readFile(project+"/settings.qt");
        w.shellController()->requestApplicationExit();
        CloseHandle(held);
        check(errors==1 && !w.shellController()->isExiting() && w.isVisible()
              && app.GetProjectOpenFlag() && contains("ArticleNeuron"),"failed autosave cancels application exit");
        check(readFile(project+"/settings.qt")==original,"failed exit preserves settings");
        check(w.performSessionTeardown() && !app.GetProjectOpenFlag(),"exit can be retried");
#endif
    }
    else if(mode=="rename"){
        auto* v=view();
        UModernDiagramNodeItem* target=nullptr;
        for(auto* item:v->scene()->items())
            if(auto* node=dynamic_cast<UModernDiagramNodeItem*>(item))
                if(node->nodeName=="CSNM")target=node;
        check(target!=nullptr,"rename target");
        const QPointF center=target->sceneBoundingRect().center();
        v->centerOn(center);
        QTest::mouseClick(v->viewport(),Qt::RightButton,Qt::NoModifier,
                          v->mapFromScene(center));
        QTest::qWait(120);
        auto* menu=qobject_cast<QMenu*>(QApplication::activePopupWidget());
        QAction* rename=nullptr;
        if(menu)for(auto* a:menu->actions())if(a->text()=="Rename")rename=a;
        check(rename && rename->isEnabled(),"rename command");
        QTimer::singleShot(100,&w,[&]{
            auto* dialog=qobject_cast<QInputDialog*>(QApplication::activeModalWidget());
            check(dialog!=nullptr,"rename dialog");
            const auto prompt=dialog->labelText();
            dialog->setTextValue("IaF");
            dialog->accept();
            check(dialog->isVisible() && dialog->labelText()!=prompt && contains("CSNM"),
                  "duplicate leaves the same field open");
            dialog->setTextValue("NewCell");
            dialog->accept();
        });
        menu->hide();rename->trigger();
        QTest::qWait(100);
        check(!contains("CSNM") && contains("NewCell") && contains("IaF"),"rename corrected without reopening");
        int edges=0;
        for(auto* item:view()->scene()->items())if(dynamic_cast<UModernDiagramLinkItem*>(item))++edges;
        check(edges==5,"rename preserved five links");
    }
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
        check(inputs->currentItem()->text(3).contains("PGenerator.Output"),"visible connected source "+inputs->currentItem()->text(3));
        bool free=false,multiple=false;
        for(QTreeWidgetItemIterator it(inputs);*it;++it){
            if((*it)->text(0)=="IaF" && (*it)->text(1)=="ReturnInput")free=(*it)->text(3)=="Free";
            if((*it)->text(0)=="Recorder" && (*it)->text(1)=="InputMatrixData"){
                const auto names=(*it)->text(3);
                multiple=names.contains("IaF.Output") && names.contains("CSNM.Output") &&
                         names.contains("PGenerator.Output");
            }
        }
        check(free && multiple,"free input and all sources of multiple input");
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
        add("NArticleNeuron",.42,.82);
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
            if(active && active->objectName()=="designerSaveQuestion"){
                ++prompts;
                auto* buttons=active->findChild<QDialogButtonBox*>();
                const auto decision=mode=="discard"?QDialogButtonBox::Discard:
                                    mode=="cancel"?QDialogButtonBox::Cancel:QDialogButtonBox::Save;
                check(buttons && buttons->button(decision),"designer save decision");
                buttons->button(decision)->click();
            }else if(active && active->objectName()=="designerSaveWarning"){
                ++errors;
                active->close();
            }else if(auto* box=qobject_cast<QMessageBox*>(active)){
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
            QTemporaryDir other(out+"other-XXXXXX");
            check(other.isValid(),"private destination");
            const auto ini=other.filePath("project.ini");
            check(NMSDK::Gui::newProjectError(ini).isEmpty(),"empty directory available");
            QFile orphan(other.filePath("Model_00.xml"));
            check(orphan.open(QIODevice::WriteOnly) && orphan.write("sample")==6,"unrelated model present");
            orphan.close();
            check(!NMSDK::Gui::newProjectError(ini).isEmpty(),"cannot overwrite model in new project");
            check(!app.CopyProject(app.GetProjectPath()) &&
                  !app.CopyProject((project+"/./").toLocal8Bit().constData()) &&
                  !app.CopyProject((other.path()+"/").toLocal8Bit().constData()),
                  "reject current directory, alias and occupied destination");
            check(orphan.open(QIODevice::ReadOnly) && orphan.readAll()=="sample" &&
                  read()==original && contains("ArticleNeuron"),"rejected copy preserves both locations");
            orphan.close();
            QFile broken(ini);
            check(broken.open(QIODevice::WriteOnly) && broken.write("<Other/>")==8,"wrong configuration");
            broken.close();
            check(!w.openProjectFromGui(ini) && app.GetProjectOpenFlag() && prompts==0 &&
                  contains("ArticleNeuron") && read()==original,"invalid configuration keeps draft");
            invoke("actionCreateSimple");
            check(choosers==1 && !prompts && app.GetProjectOpenFlag() && contains("ArticleNeuron") &&
                  read()==original,"folder cancellation keeps cell and original file");
        }
        const QString path=project+"/Parameters_00.xml";
        auto snapshot=[&]{
            QMap<QString,QByteArray> files;
            QDir dir(project);
            for(const auto& name:dir.entryList(QDir::Files|QDir::Hidden)){
                if(name=="Parameters_00.xml")continue; // replaced by the failure fixture
                QFile f(dir.filePath(name));
                check(f.open(QIODevice::ReadOnly),"read "+name);
                files.insert(name,f.readAll());
            }
            return files;
        };
        const auto before=snapshot();
        if(mode=="failed")
            check(QFile::rename(path,path+".orig") && QDir().mkdir(path),"simulate an unwritable parameter file");
        invoke("actionCloseConfig");
        check(prompts==1,"one explicit decision");
        if(mode=="failed"){
            check(app.GetProjectOpenFlag() && contains("ArticleNeuron") && errors==1,"save failure keeps edits");
            auto after=snapshot();
            after.remove("Parameters_00.xml.orig");
            check(after==before && read()==original,"failed save changed no project file");
            check(QDir(project).entryList({".rdk-save*"},QDir::AllEntries|QDir::Hidden).isEmpty(),
                  "failed save removed staging data");
            check(QDir().rmdir(path) && QFile::rename(path+".orig",path),"release fixture");
            const auto settings=project+"/settings.qt";
            check(QDir().mkdir(settings),"simulate unwritable settings");
            invoke("actionCloseConfig");
            check(prompts==2 && errors==2 && app.GetProjectOpenFlag() && contains("ArticleNeuron"),
                  "controller failure keeps model open");
            check(snapshot()==before && read()==original,"settings failure did not change project");
            check(QDir().rmdir(settings),"release settings fixture");
            QFile originalSettings(settings);
            check(originalSettings.open(QIODevice::WriteOnly) &&
                  originalSettings.write("[OtherController]\nPreserved=true\n")>0,"legacy settings fixture");
            originalSettings.close();
            invoke("actionCloseConfig");
            check(prompts==3 && errors==3 && app.GetProjectOpenFlag() && contains("ArticleNeuron") &&
                  read()==original && RDK::project_files::lastSaveStatus(app)=="disk_conflict",
                  "external settings change blocks a stale save without losing the diagram");
            check(originalSettings.remove() && RDK::writeProjectSettings(&app,[](QSettings& s){
                s.setValue("OtherController/Preserved",true);
            }),"apply settings from this instance");
            invoke("actionCloseConfig");
            check(prompts==4 && !app.GetProjectOpenFlag(),"retry save succeeds");
            QSettings restored(settings,QSettings::IniFormat);
            check(restored.value("OtherController/Preserved").toBool() &&
                  restored.contains("UGEngineControllWidget/EnableComponentSpecialFormsQt"),
                  "settings and unrelated keys retained");
        }else if(mode=="cancel")check(app.GetProjectOpenFlag() && contains("ArticleNeuron") &&
                                      read()==original && !errors,"close cancelled");
        else check(!app.GetProjectOpenFlag() && !errors && (read()==original)==(mode=="discard"),"explicit save or discard");
    }
    check(true,"PASS");
    std::_Exit(0);
}
}
