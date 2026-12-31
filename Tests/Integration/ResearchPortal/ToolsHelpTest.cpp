// Real Designer tools on a private, empty application. No project, device or remote process.
#include "rdk_cpp_initdll.h"
#include "Application/UAppCore.h"
#include "Application/UEngineControl.h"
#include "Application/UServerTransportTcp.h"
#include "Application/UProjectDeployer.h"
#include "Engine/UStorage.h"
#include "UContextHelp.h"
#include "UClassesListWidget.h"
#include "UCreateConfigurationWizardWidget.h"
#include "UImagesWidget.h"
#include "USingleImageWidget.h"
#include "UTableInfo.h"
#include "UWatch.h"
#include "UWatchTab.h"
#include <QAbstractScrollArea>
#include <QCheckBox>
#include <QComboBox>
#include <QContextMenuEvent>
#include <QDirIterator>
#include <QDoubleSpinBox>
#include <QFile>
#include <QFrame>
#include <QGroupBox>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLineEdit>
#include <QListWidget>
#include <QLabel>
#include <QPointer>
#include <QPushButton>
#include <QSettings>
#include <QSignalBlocker>
#include <QSignalSpy>
#include <QSpinBox>
#include <QTableWidget>
#include <QTabWidget>
#include <QTemporaryDir>
#include <QTest>
#include <QTextBrowser>
#include <QTimer>
#include <QWizard>
#include <cstdio>
#include <exception>
#include <stdexcept>
#include <utility>
#include <vector>

namespace {
using Core=RDK::UAppCore<RDK::UApplication,RDK::UEngineControl,RDK::UProject,
    RDK::UServerControl,RDK::UTestManager,RDK::URpcDispatcher,RDK::URpcDecoderInternal,
    RDK::URpcDecoderCommon,RDK::UServerTransportTcp,RDK::UProjectDeployer>;

#define VERIFY(c) do { if(!(c)) throw std::runtime_error(std::string("line ")+std::to_string(__LINE__)+" " #c); } while(false)

template<class T> T* named(QObject* obj,const char* name)
{
    auto* value=obj->findChild<T*>(QString::fromLatin1(name));
    if(!value)throw std::runtime_error(std::string("Missing Qt object ")+name);
    return value;
}

void reveal(QWidget& widget)
{
    widget.resize(1120,750);
    widget.show();
    widget.activateWindow();
    QApplication::processEvents();
}

// The caller of a modal dialog may hold a lock throughout exec().
// Inspect only the widgets and the manual inside the timer callback.
template<class Open,class Check> void nested(Open open,Check check)
{
    bool seen=false;
    std::exception_ptr error;
    QTimer timer;
    timer.setSingleShot(true);
    QObject::connect(&timer,&QTimer::timeout,[&]{
        QPointer<QWidget> popup=QApplication::activePopupWidget();
        QPointer<QDialog> dialog=qobject_cast<QDialog*>(QApplication::activeModalWidget());
        try {check(popup.data(),dialog.data());seen=true;}
        catch(...){error=std::current_exception();}
        if(popup){if(popup->isVisible())popup->hide();}
        else if(dialog)dialog->reject();
    });
    timer.start(10);
    open();
    if(error)std::rethrow_exception(error);
    VERIFY(seen);
}

struct Test
{
    QDir root;
    QString language;
    RDK::UApplication& app;
    int keys=0,commands=0,dialogs=0,menusReleased=0;
    const QString classes="classes-list-widget.html#",wizard="configuration-wizard.html#",
        images="images-widget.html#",profiler="profiling-widget.html#",
        watch="watch-window.html#",graph="graph-widget.html#";

    void scope(QWidget& window){
        new UContextHelp(&window,nullptr,"index.html",language);
        reveal(window);
    }

    void visit(QWidget* host,QWidget* target,const QString& topic)
    {
        std::fprintf(stderr,"F1 %s\n",qPrintable(topic));
        VERIFY(host && target && target->isVisible() && target->isEnabled());
        auto* before=host->findChild<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        VERIFY(!before || !before->isVisible());
        QTest::keyClick(target,Qt::Key_F1);
        QApplication::processEvents();
        const auto guides=host->findChildren<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        if(guides.size()!=1 || !guides.front()->isVisible())
            throw std::runtime_error(("F1 did not open "+topic).toStdString());
        auto* guide=guides.front();
        VERIFY(!before || before==guide);
        auto* body=guide->findChild<QTextBrowser*>();
        const QFileInfo file(root.filePath(language+"/"+topic.section('#',0,0)));
        VERIFY(body && file.isFile() && !body->toPlainText().trimmed().isEmpty());
        if(!body->source().isLocalFile() || QFileInfo(body->source().toLocalFile())!=file ||
           body->source().fragment()!=topic.section('#',1))
            throw std::runtime_error(("Expected "+topic+" but opened "+body->source().fileName()+
                                      "#"+body->source().fragment()).toStdString());
        guide->hide();
        host->activateWindow();
        ++keys;
    }

    void highlight(QWidget* host,QMenu* menu,QAction* action,const QString& topic)
    {
        VERIFY(menu && action && action->isEnabled() && action->isVisible());
        VERIFY(action->property("helpTopic").toString()==topic);
        VERIFY(menu->isVisible() && menu->actions().contains(action));
        QPointer<QMenu> guard=menu;
        QSignalSpy spy(action,&QAction::triggered);
        menu->setActiveAction(action);
        VERIFY(menu->activeAction()==action);
        visit(host,menu,topic);
        VERIFY(spy.isValid() && spy.isEmpty() && (!guard || !guard->isVisible()));
        ++commands;
    }

    void context(QWidget* host,QWidget* owner,const char* id,const QString& topic)
    {
        VERIFY(owner && owner->isVisible() && owner->contextMenuPolicy()==Qt::ActionsContextMenu);
        auto* action=named<QAction>(host,id);
        VERIFY(owner->actions().contains(action));
        auto* view=qobject_cast<QAbstractScrollArea*>(owner);
        QWidget* target=view?view->viewport():owner;
        nested([&]{
            const QPoint point(3,3);
            QContextMenuEvent event(QContextMenuEvent::Mouse,point,target->mapToGlobal(point));
            QApplication::sendEvent(target,&event);
        },[&](QWidget* popup,QDialog*){highlight(host,qobject_cast<QMenu*>(popup),action,topic);});
    }

    template<class Open,class Check> void modal(Open open,Check check)
    {
        nested(open,[&](QWidget* popup,QDialog* dialog){
            VERIFY(!popup && dialog && dialog->isVisible());
            QSignalSpy accepted(dialog,&QDialog::accepted);
            check(dialog);
            VERIFY(accepted.isEmpty() && dialog->isVisible() && QApplication::activeModalWidget()==dialog);
        });
        ++dialogs;
    }

    void libraries()
    {
        UClassesListWidget list(nullptr,&app);
        scope(list);
        auto* tabs=named<QTabWidget>(&list,"tabWidget");
        VERIFY(tabs->count()==3);
        tabs->setCurrentIndex(0);
        auto* search=named<QLineEdit>(&list,"lineEditSearch");
        visit(&list,search,classes+"search");
        auto* byName=named<QListWidget>(&list,"listWidgetStorageByName");
        VERIFY(byName->actions().size()==1 && byName->isVisible());
        auto* description=byName->actions().front();
        nested([&]{
            auto* view=byName->viewport();
            QContextMenuEvent event(QContextMenuEvent::Keyboard,QPoint(3,3),view->mapToGlobal(QPoint(3,3)));
            QApplication::sendEvent(view,&event);
        },[&](QWidget* pop,QDialog*){highlight(&list,qobject_cast<QMenu*>(pop),description,classes+"description");});
        tabs->setCurrentIndex(1);
        visit(&list,named<QComboBox>(&list,"comboBoxGroupingMethod"),classes+"groups");
        tabs->setCurrentIndex(2);
        auto* libs=named<QListWidget>(&list,"listWidgetRTlibs");
        auto* types=named<QListWidget>(&list,"listWidgetRTlibClasses");
        context(&list,libs,"actionCreateRuntimeLibrary",classes+"libraries");
        context(&list,libs,"actionDeleteRuntimeLibrary",classes+"libraries");
        context(&list,types,"actionAddNewClass",classes+"classes");
        context(&list,types,"actionDeleteClass",classes+"classes");
        modal([&]{list.AddNewClass();},[&](QDialog* dialog){
            VERIFY(dialog->parentWidget()==&list);
            auto* message=dialog->findChild<QLabel*>();
            VERIFY(message && message->text().contains(language=="ru" ? "классическом" : "classic diagram"));
            visit(dialog,message,classes+"classes");
        });
        modal([&]{list.CreateRTlibrary();},[&](QDialog* dialog){
            VERIFY(qobject_cast<CrLibDialog*>(dialog) && dialog->parentWidget()==&list);
            auto* edit=dialog->findChild<QLineEdit*>();
            VERIFY(edit && edit->text().isEmpty());
            visit(dialog,edit,classes+"libraries");
            VERIFY(edit->text().isEmpty());
        });
        // Fixture rows exist only in the lists. No library or model is created.
        QSignalBlocker blockLib(libs),blockType(types);
        libs->addItem("HelpLibrary");
        types->addItem("HelpClass");
        libs->setCurrentRow(libs->count()-1);
        types->setCurrentRow(types->count()-1);
        const auto decline=[&](QDialog* dialog,const QString& topic){
            VERIFY(qobject_cast<DeleteDialog*>(dialog));
            auto* button=dialog->findChild<QPushButton*>();
            VERIFY(button);
            QSignalSpy spy(button,&QPushButton::clicked);
            visit(dialog,button,topic);
            VERIFY(spy.isEmpty());
        };
        modal([&]{list.DeleteRTlibrary();},[&](QDialog* d){decline(d,classes+"libraries");});
        modal([&]{list.DeleteClass();},[&](QDialog* d){decline(d,classes+"classes");});
        VERIFY(libs->currentItem() && libs->currentItem()->text()=="HelpLibrary");
        VERIFY(types->currentItem() && types->currentItem()->text()=="HelpClass");
        CrClassDialog editor(QStringList{"HelpLibrary"},"HelpLibrary","Sample",&list);
        VERIFY(editor.parentWidget()==&list);
        modal([&]{VERIFY(editor.exec()==QDialog::Rejected);},[&](QDialog* current){
            VERIFY(current==&editor);
            modal([&]{editor.ReplaceClicked();},[&](QDialog* d){
                VERIFY(d->parentWidget()==&editor);
                decline(d,classes+"classes");
            });
            VERIFY(editor.GetClassName().empty() && editor.GetCompName()=="Sample");
        });
    }

    void configuration()
    {
        QWidget owner;
        scope(owner);
        UCreateConfigurationWizardWidget w(&owner,&app);
        int requests=0;
        // The offscreen platform has no native Windows Aero frame.
        w.setWizardStyle(QWizard::ModernStyle);
        w.beginCreation([&]{++requests;return false;});
        modal([&]{VERIFY(w.exec()==QDialog::Rejected);},[&](QDialog* dialog){
            VERIFY(dialog==&w && w.pageIds().size()==3);
            auto* title=named<QLineEdit>(&w,"lineEditProjectName");
            title->setText("Isolated");
            visit(&w,title,wizard+"directory");
            VERIFY(title->text()=="Isolated" && w.currentPage()->objectName()=="wizardPage1");
            w.next();
            VERIFY(w.currentPage()->objectName()=="wizardPage2");
            VERIFY(named<QGroupBox>(&w,"groupBox_7")->title()=="Model frequency (Hz)");
            auto* rate=named<QLineEdit>(&w,"lineEditTimeStepDurationGlobal");
            const auto prior=rate->text();
            visit(&w,rate,wizard+"step");
            VERIFY(rate->text()==prior);
            auto inspect=[&](const char* name,const QString& topic){
                auto* box=named<QCheckBox>(&w,name);
                const auto before=box->checkState();
                QSignalSpy spy(box,&QCheckBox::clicked);
                visit(&w,box,wizard+topic);
                VERIFY(box->checkState()==before && spy.isEmpty());
            };
            inspect("checkBoxDebugSysEventsCalc_2","channel-events");
            w.next();
            VERIFY(w.currentPage()->objectName()=="wizardPage3");
            inspect("checkBoxDebugSysEventsCalc","project-events");
            inspect("checkBoxAutosaveProject","options");
            visit(&w,w.button(QWizard::FinishButton),wizard+"finish");
            VERIFY(requests==0 && !app.GetProjectOpenFlag());
        });
        VERIFY(requests==0 && !app.GetProjectOpenFlag());
    }

    void frames()
    {
        UImagesWidget grid(nullptr,&app);
        scope(grid);
        auto* frame=named<QFrame>(&grid,"frameImages");
        for(const auto* name:{"actionSaveToBMP","actionSaveToJPEG","actionSaveAllToBMP","actionSaveAllToJPEG"})
            context(&grid,frame,name,images+"save");
        for(const auto* name:{"actionAddColumn","actionDeleteColumn","actionAddRow","actionDeleteRow"})
            context(&grid,frame,name,images+"grid");
        context(&grid,frame,"actionSelectSource",images+"source");
        visit(&grid,named<QCheckBox>(&grid,"checkBoxShowLegend"),images+"size");
        visit(&grid,named<QCheckBox>(&grid,"checkBoxIndChannels"),images+"channels");
        auto cells=[&]{return grid.findChildren<USingleImageWidget*>();};
        VERIFY(cells().size()==1);
        QPointer<USingleImageWidget> first=cells().front();
        for(bool column:{true,false}){
            if(column)grid.actionAddColumn();else grid.actionAddRow();
            VERIFY(cells().size()==2);
            QPointer<USingleImageWidget> added;
            for(auto* cell:cells())if(cell!=first.data())added=cell;
            VERIFY(added && added->getSelected());
            if(column)grid.actionDeleteColumn();else grid.actionDeleteRow();
            VERIFY(!added && first && cells().size()==1);
            // The deleted cell was selected. No other cell should silently inherit a source.
            const auto previous=first->getComponentName();
            grid.selectCapture(0,"NoDevice","NoProperty");
            VERIFY(first->getComponentName()==previous);
        }
        grid.actionAddRow();
        grid.selectImage(first.data());
        grid.actionDeleteRow();
        VERIFY(first && first->getSelected());
        grid.AClearInterface();
        VERIFY(!first && cells().size()==1 && cells().front()->getSelected());
        grid.setEnableChanges(false);
        visit(&grid,frame,images+"source");
        for(const auto* name:{"actionSelectSource","actionDeleteColumn","actionDeleteRow","actionAddColumn","actionAddRow"})
            VERIFY(!named<QAction>(&grid,name)->isEnabled());
    }

    void timings()
    {
        UTableInfo table(nullptr,&app);
        scope(table);
        auto* rows=named<QTableWidget>(&table,"tableWidget");
        VERIFY(rows->columnCount()==7 && rows->horizontalHeaderItem(6));
        VERIFY(rows->horizontalHeaderItem(6)->text()=="Avg Int., ms");
        context(&table,&table,"actionSelectComponent",profiler+"single");
        context(&table,&table,"actionAddGroupComponents",profiler+"group");
        context(&table,&table,"actionselectAllComponents",profiler+"all");
        context(&table,&table,"actionDeleteAll",profiler+"clear");
        auto* tabs=named<QTabWidget>(&table,"tabWidget");
        tabs->setCurrentIndex(0);
        visit(&table,rows->viewport(),profiler+"read");
        VERIFY(!app.GetProjectOpenFlag());
        table.slotSelectAllComponents();
        table.slotDeleteAll();
        table.updateVetorComponent("Unbound");
        VERIFY(rows->rowCount()==0);
    }

    void chartMenus(UWatch& window,UWatchTab& tab,UWatchChart& chart)
    {
        const QStringList topics{graph+"quick",graph+"advanced",graph+"series",graph+"axes",
            graph+"panels",graph+"panels",graph+"panels",graph+"panels",watch+"export",watch+"export",graph+"zoom"};
        const auto initial=chart.getAxisXrange();
        const auto tracking=chart.getIsAxisXtrackable();
        for(int i=0;i<topics.size();++i){
            VERIFY(QMetaObject::invokeMethod(&chart,"slotCustomMenuRequested",Qt::DirectConnection,Q_ARG(QPoint,QPoint(16,16))));
            auto* menu=qobject_cast<QMenu*>(QApplication::activePopupWidget());
            VERIFY(menu && menu->parentWidget()==&chart);
            QList<QAction*> actions;
            for(auto* a:menu->actions())if(!a->isSeparator())actions.append(a);
            VERIFY(actions.size()==topics.size());
            QPointer<QMenu> popup=menu;
            QPointer<QAction> item=actions.at(i);
            VERIFY(item->parent()==menu);
            highlight(&window,menu,item.data(),topics.at(i));
            QCoreApplication::sendPostedEvents(nullptr,QEvent::DeferredDelete);
            VERIFY(!popup && !item);
            VERIFY(tab.countGraphs()==2 && !tab.isChartExpanded() && chart.isPanelVisible());
            VERIFY(chart.getAxisXrange()==initial && chart.getIsAxisXtrackable()==tracking);
            ++menusReleased;
        }
    }

    void plots()
    {
        UWatch window(nullptr,&app);
        scope(window);
        VERIFY(window.ensureCurrentTab());
        named<QAction>(&window,"actionCreate_tab")->trigger();
        VERIFY(window.watchTabCount()==2);
        auto* tab=window.getCurrentTab();
        VERIFY(tab && tab->countGraphs()==1);
        tab->createGridLayout(1,2);
        QApplication::processEvents();
        auto* chart=tab->getChart(0);
        VERIFY(chart && tab->countGraphs()==2);
        auto* actions=named<QMenu>(&window,"menu");
        const QStringList topics{"tabs","layout","chart","series","export","export","export","templates","templates"};
        int n=0;
        for(auto* action:actions->actions()){
            if(!action->isVisible() || action->isSeparator())continue;
            VERIFY(n<topics.size());
            actions->popup(window.mapToGlobal(QPoint(10,10)));
            highlight(&window,actions,action,watch+topics.at(n++));
        }
        VERIFY(n==topics.size() && window.watchTabCount()==2 && tab==window.getCurrentTab());
        VERIFY(!named<QAction>(&window,"watchLegacyImport")->isVisible());
        visit(&window,chart->findChild<UWatchChartView*>(),graph+"axes");
        chartMenus(window,*tab,*chart);
        modal([&]{tab->layoutOptionTriggered();},[&](QDialog* dialog){
            VERIFY(dialog->property("helpTopic")==watch+"layout");
            auto* presets=dialog->findChild<QComboBox*>();
            VERIFY(presets && presets->count()>1);
            visit(dialog,presets,watch+"layout");
            presets->setCurrentIndex(presets->count()-1); // enable custom rows/columns
            int checked=0;
            for(auto* spin:dialog->findChildren<QSpinBox*>()){
                const int old=spin->value();
                const bool interval=spin->maximum()==10000;
                VERIFY(interval?spin->minimum()==16:(spin->minimum()==1 && spin->maximum()==8));
                visit(dialog,spin,watch+(interval?"interval":"layout"));
                VERIFY(spin->value()==old);
                ++checked;
            }
            VERIFY(checked==3);
        });
        modal([&]{tab->openQuickAddDialog(0);},[&](QDialog* dialog){
            VERIFY(dialog->property("helpTopic")==graph+"quick");
            visit(dialog,dialog,graph+"quick");
        });
        modal([&]{tab->createSelectionDialog(0);},[&](QDialog* dialog){
            auto* add=qobject_cast<QWizard*>(dialog);
            VERIFY(add && add->currentPage());
            visit(add,add->currentPage(),graph+"advanced");
            add->next();
            visit(add,add->currentPage(),graph+"address");
        });
        VERIFY(chart->countSeries()==0 && tab->countGraphs()==2);
        tab->showInspector(PlotInspectorPage::Chart,0);
        QApplication::processEvents();
        auto* panel=named<QWidget>(tab,"PlotSettingsSidePanel");
        auto* range=named<QDoubleSpinBox>(panel,"watchTimeWindow");
        const double value=range->value();
        visit(&window,range,graph+"axes");
        VERIFY(range->value()==value);
        QToolButton* tools=nullptr;
        for(auto* b:panel->findChildren<QToolButton*>())
            if(b->accessibleName()=="Watch panel actions")tools=b;
        VERIFY(tools && tools->isVisible() && tools->isEnabled());
        nested([&]{tools->click();},[&](QWidget* pop,QDialog*){
            auto* menu=qobject_cast<QMenu*>(pop);
            VERIFY(menu);
            QMenu* child=nullptr;
            for(auto* item:menu->actions())if(item->menu())child=item->menu();
            VERIFY(child && child->actions().size()==1);
            menu->setActiveAction(child->menuAction());
            child->popup(menu->mapToGlobal(QPoint(20,20)));
            highlight(&window,child,child->actions().front(),graph+"panels");
            VERIFY(!menu->isVisible());
        });
        VERIFY(tab->countGraphs()==2 && window.watchTabAt(0)->countGraphs()==1);
        VERIFY(window.getCurrentTab()==tab && chart->countSeries()==0);
    }

    QJsonObject run(){
        VERIFY(qputenv("NMSDK_TRAINING_LANGUAGE",language.toUtf8()));
        VERIFY(!app.GetProjectOpenFlag());
        std::fprintf(stderr,"Testing libraries\n");
        libraries();
        std::fprintf(stderr,"Testing configuration\n");
        configuration();
        std::fprintf(stderr,"Testing frames\n");
        frames();
        std::fprintf(stderr,"Testing timings\n");
        timings();
        std::fprintf(stderr,"Testing plots\n");
        plots();
        VERIFY(!app.GetProjectOpenFlag() && !QApplication::activeModalWidget());
        VERIFY(menusReleased==11 && commands==39 && dialogs==10);
        return {{"f1",keys},{"actions",commands},{"modal",dialogs},{"releasedChartMenus",menusReleased}};
    }
};

std::string native(const QString& path)
{
    const auto bytes=path.toLocal8Bit();
    VERIFY(QString::fromLocal8Bit(bytes)==path);
    return bytes.toStdString();
}

void run(const QTemporaryDir& profile,const QDir& root)
{
    const QDir work(profile.filePath("local/runtime/Release"));
    const QString storage=profile.filePath("projects");
    VERIFY(QDir().mkpath(work.path()) && QDir().mkpath(storage));
    struct Restore {QString target;~Restore(){QDir::setCurrent(target);}} restore{QDir::currentPath()};
    VERIFY(QDir::setCurrent(work.path()));
    for(const auto* name:{"ClDesc","WatchPresets","Libraries","Log"})
        VERIFY(QDir().mkpath(work.filePath(name)));
    QFile config(work.filePath("Test.ini"));
    const QByteArray settings="[General]\nProgramName=ToolsHelpTest\n"
        "ConfigsMainPath=../../../projects/\nLibrariesPath=Libraries/\nClDescPath=ClDesc/\n"
        "WatchPresetsPath=WatchPresets/\nAutoexecLastProjectFlag=0\nAutoStartProjectFlag=0\n"
        "[Server]\nAutostartServer=0\n";
    VERIFY(config.open(QIODevice::NewOnly|QIODevice::WriteOnly) && config.write(settings)==settings.size());
    config.close();

    Core core;
    auto& app=core.application;
    app.SetWorkDirectory(native(work.path()+"/"));
    VERIFY(core.Init(native(work.filePath("ToolsHelpTest")),native(config.fileName()),
                     native(work.filePath("Log/")),"Test",0,nullptr)==0 && app.IsInit());
    VERIFY(core.startProjectName.empty() && !core.autoexecLastProjectFlag &&
           !core.autoStartProjectFlag && !core.serverAutostartFlag);
    VERIFY(core.PostInit()==0 && !app.GetProjectOpenFlag());
    auto inventory=[]{
        auto storage=RDK::GetStorageLock();
        VERIFY(storage);
        std::string libs;
        storage->GetLibsNameListByType(libs,2);
        std::vector<std::string> names;
        storage->GetClassNameList(names);
        return std::make_pair(libs,names);
    };
    const auto before=inventory();
    QJsonObject report{{"qt",qVersion()}};
    for(const auto& lang:QStringList{"ru","en"}){
        std::fprintf(stderr,"ToolsHelpTest %s\n",qPrintable(lang));
        report.insert(lang,Test{root,lang,app}.run());
        QCoreApplication::sendPostedEvents(nullptr,QEvent::DeferredDelete);
        VERIFY(before==inventory());
        VERIFY(!app.GetProjectOpenFlag() && QDir(storage).isEmpty(QDir::AllEntries|QDir::Hidden|QDir::NoDotAndDotDot));
    }
    VERIFY(config.open(QIODevice::ReadOnly) && config.readAll()==settings);
    QDirIterator files(profile.path(),QDir::Files|QDir::Hidden,QDirIterator::Subdirectories);
    while(files.hasNext()){
        files.next();
        auto name=files.fileName().toLower();
        VERIFY(name!="project.ini" && name!="interface.xml" && name!="settings.qt" &&
               !name.endsWith(".watch.xml") && !name.endsWith(".png") && !name.endsWith(".bmp") &&
               !name.endsWith(".jpg") && !name.endsWith(".jpeg") && !name.endsWith(".svg"));
    }
    report.insert("unchangedRegistry",true);
    report.insert("projectFiles",0);
    std::fputs(QJsonDocument(report).toJson().constData(),stdout);
}
}

int main(int argc,char** argv)
{
    try{
        VERIFY(argc==2 && qputenv("QT_QPA_PLATFORM","offscreen"));
        qunsetenv("RDK_LOG_JSON_PATH");
        QTemporaryDir profile;
        VERIFY(profile.isValid());
        QSettings::setDefaultFormat(QSettings::IniFormat);
        QSettings::setPath(QSettings::IniFormat,QSettings::UserScope,profile.filePath("user"));
        QSettings::setPath(QSettings::IniFormat,QSettings::SystemScope,profile.filePath("system"));
        QApplication ui(argc,argv);
        ui.setOrganizationName("Isolated");
        ui.setApplicationName("ToolsHelpTest");
        ui.setQuitOnLastWindowClosed(false);
        ui.setProperty("uiTestIni",profile.filePath("settings.ini"));
        VERIFY(ui.platformName()=="offscreen");
        QDir root(ui.arguments().at(1));
        VERIFY(root.isAbsolute() && root.exists("ru/index.html") && root.exists("en/index.html"));
        ui.setProperty("localManualRoot",root.canonicalPath());
        run(profile,root);
        return 0;
    } catch(const std::exception& e) {
        std::fprintf(stderr,"ToolsHelpTest failed: %s\n",e.what());
        return 1;
    }
}
