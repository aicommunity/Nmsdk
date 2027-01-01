// Standalone integration test. Link in place of GUI main.cpp, in a private runtime.
#include "rdk_cpp_initdll.h"
#include "Application/UAppCore.h"
#include "Application/UEngineControl.h"
#include "Application/UServerTransportTcp.h"
#include "Application/UProjectDeployer.h"
#include "Engine/UStorage.h"
#include "UGEngineControlWidget.h"
#include "UModernDiagramWidget.h"
#include "UModernDiagramView.h"
#include "UModernDiagramNodeItem.h"
#include "UiDensity.h"
#include "UGuiModelSnapshot.h"
#include "WatchNavigationChecks.h"
#include <QApplication>
#include <QDir>
#include <QJsonArray>
#include <QJsonObject>
#include <QJsonDocument>
#include <QSettings>
#include <QScrollBar>
#include <stdexcept>
#include <QTest>
#include <QFile>
#include <cstdio>
#include <cmath>

namespace {
using Core=RDK::UAppCore<RDK::UApplication,RDK::UEngineControl,RDK::UProject,
    RDK::UServerControl,RDK::UTestManager,RDK::URpcDispatcher,RDK::URpcDecoderInternal,
    RDK::URpcDecoderCommon,RDK::UServerTransportTcp,RDK::UProjectDeployer>;
void check(bool result,const char* why) { if(!result) throw std::runtime_error(why); }
std::string native(const QString& path) {
    const auto bytes=path.toLocal8Bit();
    check(QString::fromLocal8Bit(bytes)==path,"unsupported path");
    return bytes.toStdString();
}
void pump() {QApplication::processEvents();QTest::qWait(55);}
struct Pose { double scale; QPointF center; bool contains; };
Pose observe(UModernDiagramView& view,const QString& id) {
    pump();
    const auto map=view.viewportTransform();
    const QRectF screen(view.viewport()->rect());
    Pose value{map.m11(),map.inverted().map(screen.center()),true};
    QJsonObject nodes;
    for(auto* item:view.scene()->items())
        if(auto* node=dynamic_cast<UModernDiagramNodeItem*>(item)) {
            const QRectF rect=map.mapRect(node->sceneBoundingRect());
            nodes.insert(node->nodeName,QJsonArray{rect.x(),rect.y(),rect.width(),rect.height()});
            value.contains=value.contains && screen.contains(rect);
        }
    QJsonObject data{{"name",id},{"zoom",value.scale},{"x",value.center.x()},{"y",value.center.y()},
        {"width",screen.width()},{"height",screen.height()},{"visible",value.contains},{"nodes",nodes},
        {"scroll",QJsonArray{view.horizontalScrollBar()->value(),view.verticalScrollBar()->value()}}};
    std::puts(QJsonDocument(data).toJson(QJsonDocument::Compact).constData());
    std::fflush(stdout);
    check(nodes.size()==4 && nodes.contains("Recorder") && nodes.contains("IaF") &&
          nodes.contains("CSNM") && nodes.contains("PGenerator"),"Fig5 layout");
    return value;
}
bool same(const Pose& a,const Pose& b) {
    return std::abs(a.scale-b.scale)<1.e-6 &&
           std::abs(a.center.x()-b.center.x())*a.scale<2.1 &&
           std::abs(a.center.y()-b.center.y())*a.scale<2.1;
}
void run(const QString& profile,bool patched,const QString& input,bool repeat,bool watch) {
    const QDir work(profile+"/local/runtime/Release");
    const auto storage=profile+"/local/Configs";
    check(QDir().mkpath(work.path()) && QDir().mkpath(storage),"test paths");
    struct Restore { QString path; ~Restore() {QDir::setCurrent(path);} } restore{QDir::currentPath()};
    check(QDir::setCurrent(work.path()),"test working directory");
    for(const auto* name:{"ClDesc","WatchPresets","Libraries","Log"})
        check(QDir().mkpath(work.filePath(name)),"working paths");
    QFile config(work.filePath(repeat?"DiagramRepeat.ini":"Diagram.ini"));
    const QByteArray settings="[General]\nProgramName=Diagram\n"
        "ConfigsMainPath=../../Configs/\nLibrariesPath=Libraries/\nClDescPath=ClDesc/\n"
        "WatchPresetsPath=WatchPresets/\nAutoexecLastProjectFlag=0\nAutoStartProjectFlag=0\n"
        "[Server]\nAutostartServer=0\n";
    check(config.open(QIODevice::NewOnly|QIODevice::WriteOnly) &&
          config.write(settings)==settings.size(),"test profile");
    config.close();
    if(!repeat)for(const auto& key:{QString("A"),QString("B")}) {
        const auto dest=storage+"/"+key+"/Fig5";
        check(QDir().mkpath(dest),"make private project");
        auto files=QDir(input).entryList(QDir::Files);
        check(files.size()==5,"five original files");
        for(const auto& f:files)check(QFile::copy(input+"/"+f,dest+"/"+f),"copy fixture");
    }
    Core core;
    auto& app=core.application;
    app.SetWorkDirectory(native(work.path()+"/"));
    check(core.Init(native(work.filePath("DiagramTest")),native(config.fileName()),
                    native(work.filePath("Log/")),"Test",0,nullptr)==0 && app.IsInit(),"init");
    check(core.startProjectName.empty() && !core.autoexecLastProjectFlag &&
          !core.autoStartProjectFlag && !core.serverAutostartFlag,"unwanted automatic action");
    check(core.PostInit()==0 && !app.GetProjectOpenFlag(),"initial project");
    const auto folder=QString::fromLocal8Bit(app.GetDefaultConfigsDirectory().c_str());
    check(QDir(folder).canonicalPath().startsWith(profile+"/"),"not a private profile");
    UGEngineControlWidget host(nullptr,&app);
    host.resize(865,548);
    host.show();
    host.activateWindow();
    pump();
    auto* diagram=host.findChild<UModernDiagramWidget*>();
    check(diagram!=nullptr,"real diagram widget");
    UModernDiagramView* scene=nullptr;
    for(auto* v:diagram->findChildren<QGraphicsView*>())
        if(auto* p=dynamic_cast<UModernDiagramView*>(v))scene=p;
    check(scene!=nullptr,"main diagram view");
    auto& view=*scene;
    auto open=[&](QString key){
        check(app.OpenProject(native(storage+"/"+key+"/Fig5/project.ini").c_str()),"cannot open project");
        pump();
        host.raise();host.activateWindow();
        pump();
        check(app.GetProjectOpenFlag() && diagram->diagramScopeLongName().isEmpty(),"wrong scope");
        RDK::UIVisualControllerStorage::UpdateInterface(true);
        diagram->Reload();
        pump();
    };
    auto close=[&](){
        check(app.CloseProject(),"cannot close project");
        pump();
    };
    // Close before any model initialization. A pending resize must never outlive its owner.
    {
        UModernDiagramWidget early;
        early.SetApplication(&app);
        early.show();
        early.resize(260,160);
    }
    pump();
    if(!repeat && !watch) {
        const auto empty=storage+"/Empty";
        check(QDir().mkpath(empty) && app.CreateProject(native(empty+"/project.ini"),"Model"),"empty project");
        RDK::UIVisualControllerStorage::UpdateInterface(true);
        diagram->Reload();
        diagram->FitToView();
        pump();
        check(view.scene()->items().isEmpty() && view.transform().isInvertible(),"empty scene");
        close();
        std::puts("CHECK empty and close during startup");
    }
    open("A");
    if(watch) {
        WatchNavigation::exercise(host,app,*diagram,view);
        close();
        host.hide();
        return;
    }
    if(repeat) {
        const auto saved=observe(view,"new_process_a");
        check(std::abs(saved.scale-1.7)<1.e-6,"new process did not restore zoom");
        close();
        open("B");
        const auto savedPan=observe(view,"new_process_b");
        check(std::abs(savedPan.scale-1.)<1.e-6 && savedPan.center.x()>464.,"new process did not restore pan");
        close();
        host.hide();
        return;
    }
    auto compact=observe(view,"initial_small");
    if(patched)check(compact.contains && compact.scale<1,"small overview");
    auto size=[&](int w,int h) {
        host.resize(w,h);
        pump();
        // Recreate the actual X11 diagram viewport widths despite platform-specific splitters.
        const int expected=w==1536 ? 1103 : w==1856 ? 1423 : w==1270 ? 833 : 422;
        for(int i=0;i<4 && std::abs(view.viewport()->width()-expected)>2;++i) {
            host.resize(host.width()+expected-view.viewport()->width(),h);
            pump();
        }
        check(std::abs(view.viewport()->width()-expected)<20,"viewport width");
    };
    size(1536,940);
    auto initial=observe(view,"initial");
    check(host.grab().save(profile+"/initial.png"),"save screenshot");
    size(1856,1020);
    auto wide=observe(view,"wide");
    size(1536,940);
    auto back=observe(view,"back");
    if(patched)check(wide.contains,"wide viewport fit");
    if(patched)check(initial.contains && back.contains && std::abs(initial.scale-1.)<.001,"fresh viewport fit");
    auto* sibling=new UModernDiagramWidget;
    sibling->SetApplication(&app);
    sibling->resize(1110,728);
    sibling->show();
    sibling->Reload();
    pump();
    view.scale(1.7,1.7);
    view.horizontalScrollBar()->setValue(view.horizontalScrollBar()->minimum()+62);
    view.verticalScrollBar()->setValue(view.verticalScrollBar()->minimum()+24);
    auto manual=observe(view,"manual");
    check(!same(back,manual),"manual changes");
    for(int i=0;i<5;++i)diagram->Reload();
    auto refreshed=observe(view,"five_refreshes");
    if(patched)check(same(manual,refreshed),"manual pose lost on refresh");
    if(patched) {
        const auto key=NMSDK::Gui::projectUiKey(QString::fromLocal8Bit(
            (app.GetProjectPath()+app.GetProjectFileName()).c_str()))+"RootDiagramView";
        auto stored=[&](){return NMSDK::Gui::preferences().value(key).toList();};
        check(stored().isEmpty(),"auto should not persist a pose");
        // Finish the manual view, then finish a stale auto view of the very same project.
        UModernDiagramWidget notReady;
        notReady.SetApplication(&app);
        notReady.resize(8,8);
        notReady.Reload();
        diagram->clearDiagram();
        const auto saved=stored();
        check(saved.size()==2 && std::abs(saved[0].toDouble()-manual.scale)<1.e-6,"missing manual view");
        sibling->clearDiagram();
        check(stored()==saved,"stale auto view overwrote the manual view");
        notReady.clearDiagram();
        check(stored()==saved,"unfinished view overwrote the manual view");
        std::puts("CHECK concurrent auto and incomplete views preserve manual position");
    }
    delete sibling;
    close();
    open("B");
    auto independent=observe(view,"other_project");
    if(patched)check(independent.contains && independent.scale<=1.0,"settings leaked to B");
    size(1536,940);
    const auto fresh=observe(view,"b_before_scroll");
    view.horizontalScrollBar()->setValue(view.horizontalScrollBar()->value()+77);
    const auto pan=observe(view,"b_scroll_only");
    if(patched)check(std::abs(pan.scale-1.)<.001 && pan.center.x()-fresh.center.x()>76,"horizontal scroll");
    diagram->Reload();
    size(1270,860);
    const auto afterPan=observe(view,"b_scrolled_resized");
    if(patched)check(same(pan,afterPan),"scroll lost on reload/resize");
    close();
    open("A");
    auto again=observe(view,"reopened");
    if(patched)check(same(manual,again),"manual pose lost on reopen");
    close();
    open("B");
    const auto panAgain=observe(view,"b_reopened");
    if(patched)check(same(pan,panAgain),"pan lost on reopen");
    size(865,548);
    host.activateWindow();
    view.setFocus();
    pump();
    QTest::keyClick(&view,Qt::Key_0,Qt::ControlModifier);
    auto fit=observe(view,"fit_shortcut");
    check(fit.contains,"Ctrl+0");
    if(patched) {
        view.setTransform(QTransform::fromScale(pan.scale,pan.scale));
        view.centerOn(pan.center);
        pump();
    }
    close();
    if(patched) {
        const auto key=NMSDK::Gui::projectUiKey(storage+"/A/Fig5/project.ini")+"RootDiagramView";
        const auto saved=NMSDK::Gui::preferences().value(key);
        check(saved.isValid(),"project key");
        for(double invalid:{1.e-20,1.e120}) {
            NMSDK::Gui::preferences().setValue(key,QVariantList{invalid,QPointF(420.,90.)});
            open("A");
            const auto checked=observe(view,invalid<1 ? "too_small":"too_large");
            check(checked.contains && checked.scale>0 && checked.scale<=1.,"bad zoom accepted");
            close();
        }
        NMSDK::Gui::preferences().setValue(key,saved);
        std::puts("CHECK invalid scale observations");
    }
    host.hide();
}
}
int main(int argc,char** argv) try {
    check(argc==3 && qEnvironmentVariable("QT_QPA_PLATFORM")=="offscreen","offscreen required");
    qunsetenv("RDK_LOG_JSON_PATH");
    const QString profile=QDir::currentPath();
    check(QDir(qEnvironmentVariable("NMSDK_PORTAL_TEST_HOME")).canonicalPath()==profile &&
          QFileInfo::exists(profile+"/diagram-fit-private"),"private profile required");
    QSettings::setDefaultFormat(QSettings::IniFormat);
    QSettings::setPath(QSettings::IniFormat,QSettings::UserScope,profile+"/user");
    QSettings::setPath(QSettings::IniFormat,QSettings::SystemScope,profile+"/system");
    QCoreApplication::setAttribute(Qt::AA_DontUseNativeDialogs);
    QApplication ui(argc,argv);
    ui.setOrganizationName("Isolated");
    ui.setApplicationName("DiagramFitTest");
    ui.setQuitOnLastWindowClosed(false);
    ui.setProperty("uiTestIni",profile+"/settings.ini");
    check(ui.platformName()=="offscreen","offscreen required");
    qRegisterMetaType<NMSDK::UGuiSnapshotPtr>("NMSDK::UGuiSnapshotPtr");
    const auto mode=ui.arguments().at(1);
    check(mode=="patched" || mode=="repeat" || mode=="watch","invalid test mode");
    run(profile,true,ui.arguments().at(2),mode=="repeat",mode=="watch");
    return 0;
} catch(const std::exception& e) {
    std::fprintf(stderr,"DiagramFitTest failed %s\n",e.what());
    return 1;
}
