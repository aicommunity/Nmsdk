// Real Qt controls and key delivery, with three small workspace hosts and an in-memory catalogue.
// No application engine, model or project is opened.
#include "ScenarioLauncher.h"
#include "UiDensity.h"
#include "UContextHelp.h"
#include "ExperimentCatalog/ExperimentCatalog.h"
#include "ExperimentCatalog/ExperimentComparison.h"
#include <QSignalSpy>
#include <QTest>
#include <cstdio>
#include <exception>
#include <stdexcept>

namespace {
using namespace NMSDK::experiments;
using scenarios::ScenarioController;

#define VERIFY(condition) do { if(!(condition))throw std::runtime_error( \
    "line "+std::to_string(__LINE__)+" " #condition); } while(false)

struct Host final : scenarios::IScenario {
    QMainWindow window;
    Host(const QString& id,const QString& language){
        const auto home=id=="neuron-lab"?"neuron-lab.html":id=="designer"?"index.html":"training.html";
        auto* view=window.menuBar()->addMenu("View");
        view->setObjectName("workspaceView");
        if(id=="neuron-lab")view->menuAction()->setProperty("helpTopic","neuron-lab.html#mode");
        if(id=="structural-training")view->menuAction()->setProperty("helpTopic","training-controls.html#navigation");
        NMSDK::Gui::UiDensityController::instance()->addMenu(view,language=="ru");
        new UContextHelp(&window,nullptr,home,language);
        window.resize(1150,760);
    }
    QMainWindow* mainWindow() override {return &window;}
    bool activate(const scenarios::ScenarioContext&) override {window.show();return true;}
    void suspend() override {window.hide();}
    bool canExit() override {return true;}
};

struct Sample final : IExperimentCatalogProvider, IExperimentLauncher {
    QJsonObject catalogue() const override {
        return QJsonDocument::fromJson(R"({"projects":[{"name":"Sample","title":"Exercise","topics":["T"]}],
          "articles":[{"id":"T","title":"Topic","models":["Sample"]}],
          "publications":[{"id":"A","title":"Article","experiments":{"T":"Image"}}]})").object();
    }
    QString descriptionPath(const QJsonObject&) const override {return {};}
    bool called=false;
    void launch(const QJsonObject&,QString,QString) override {called=true;}
    void openStudy(QString) override {called=true;}
};

struct Test {
    QDir root;
    QString language;
    int keys=0,commands=0,dialogs=0,pictures=0;

    void key(QWidget* widget) {
        VERIFY(widget && widget->isVisible() && widget->isEnabled());
        QTest::keyClick(widget,Qt::Key_F1);
        QApplication::processEvents();
        ++keys;
    }
    void pageIs(UHelpWindow* guide,const QString& lang,const QString& topic) const {
        VERIFY(guide && guide->isVisible() && !guide->findChild<UHelpWindow*>());
        auto* page=guide->findChild<QTextBrowser*>();
        const QFileInfo file(root.filePath(lang+"/"+topic.section('#',0,0)));
        VERIFY(page && file.isFile() && !page->toPlainText().trimmed().isEmpty());
        VERIFY(page->source().isLocalFile() && QFileInfo(page->source().toLocalFile())==file);
        VERIFY(page->source().fragment()==topic.section('#',1));
    }
    UHelpWindow* visit(QWidget* host,QWidget* target,const QString& topic) {
        key(target);
        auto manuals=host->findChildren<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        VERIFY(manuals.size()==1);
        auto* guide=manuals.front();
        pageIs(guide,language,topic);
        guide->hide();
        host->activateWindow();
        return guide;
    }
    void button(QWidget* host,QPushButton* b,const QString& topic) {
        VERIFY(b && b->property("helpTopic")==topic);
        QSignalSpy spy(b,&QPushButton::clicked);
        visit(host,b,topic);
        VERIFY(spy.isEmpty());
        ++commands;
    }
    // Never throw across Qt's nested dialog event loop.
    template<class Trigger,class Check> void modal(Trigger trigger,Check check) {
        bool seen=false;
        std::exception_ptr error;
        QTimer timer;
        timer.setSingleShot(true);
        QObject::connect(&timer,&QTimer::timeout,[&]{
            auto* dialog=qobject_cast<QDialog*>(QApplication::activeModalWidget());
            try {
                VERIFY(dialog);
                check(dialog);
                seen=true;
            }catch(...){error=std::current_exception();}
            if(dialog)dialog->reject();
        });
        timer.start(10);
        trigger();
        if(error)std::rethrow_exception(error);
        VERIFY(seen);
        ++dialogs;
    }
    void chooser(ScenarioController& controller,const QString& topic) {
        auto* owner=controller.activeWindow();
        modal([&]{controller.change();},[&](QDialog* dialog){
            VERIFY(dialog->objectName()=="scenarioSelector" && dialog->parentWidget()==owner);
            auto* open=dialog->findChild<QPushButton*>();
            auto* remember=dialog->findChild<QCheckBox*>("directStart");
            auto* card=dialog->findChild<QAbstractButton*>("card-designer");
            VERIFY(remember && card && !remember->isChecked());
            button(dialog,open,topic);
            visit(dialog,card,topic);
            visit(dialog,remember,topic);
            VERIFY(!remember->isChecked() && QApplication::activeModalWidget()==dialog);
        });
        VERIFY(controller.activeWindow()==owner);
    }
    void menus(QMainWindow* host,const QString& mode,int expected) {
        int count=0;
        for(auto* menu:host->findChildren<QMenu*>()){
            for(auto* action:menu->actions()){
                if(action->isSeparator() || action->menu())continue;
                VERIFY(action->property("helpTopic")==mode);
                if(!action->isEnabled()){
                    VERIFY(action->objectName().startsWith("switch-") && action->isChecked());
                    continue;
                }
                QSignalSpy spy(action,&QAction::triggered);
                menu->popup(host->mapToGlobal(QPoint(20,25)));
                menu->setActiveAction(action);
                VERIFY(menu->activeAction()==action);
                visit(host,menu,mode);
                VERIFY(spy.isEmpty() && !menu->isVisible());
                ++count;
            }
        }
        VERIFY(count==expected);
        commands+=count;
    }
    void catalogue(QMainWindow* host,bool training) {
        Sample sample;
        QSettings prefs(qApp->property("uiTestIni").toString(),QSettings::IniFormat);
        auto* c=new ExperimentHomeWidget;
        if(training)c->setObjectName("trainingHome");
        c->setup("Sample",prefs,sample,sample,language=="ru");
        host->setCentralWidget(c);
        c->show();
        QApplication::processEvents();
        const QString topic=training?"training.html#catalog":"neuron-lab.html#catalog";
        for(auto* control:{c->copy,c->explore,c->favourite})button(host,control,topic);
        c->history->addStudy("Sample","Archive");
        c->openHistoryTab(true);
        button(host,c->findChild<QPushButton*>("openSelectedStudy"),topic);
        VERIFY(!sample.called);
        delete host->takeCentralWidget();
    }
    void comparison(QMainWindow* host,const QString& inherited) {
        const QString topic="training-results.html#archive";
        auto* c=new ExperimentComparisonWidget(language=="ru");
        c->setProperty("helpTopic",inherited);
        ComparisonData data;
        data.plots.append(ComparisonPlot{"Title",{"Signal"},{{0.,1.}}});
        c->display(data);
        host->setCentralWidget(c);
        c->show();
        QApplication::processEvents();
        const auto buttons=c->findChildren<QPushButton*>();
        VERIFY(buttons.size()==3);
        for(auto* b:buttons)button(host,b,topic);
        auto* enlarge=c->findChild<QPushButton*>("enlargeComparison");
        VERIFY(enlarge);
        modal([&]{enlarge->click();},[&](QDialog* dialog){
            VERIFY(dialog->parentWidget()==c && dialog->property("helpTopic")==topic);
            visit(dialog,dialog,topic);
        });
        delete host->takeCentralWidget();
    }
    void commandsInHelp(QMainWindow* host,const QString& topic) {
        auto* guide=host->findChild<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        VERIFY(guide);
        const QString other=language=="ru"?"en":"ru";
        const QString origin="training-results.html#archive";
        guide->resize(860,620);
        guide->showHelp(origin);
        guide->setLanguage(other);
        guide->show();
        guide->activateWindow();
        QApplication::processEvents();
        auto* page=guide->findChild<QTextBrowser*>();
        auto* search=guide->findChild<QLineEdit*>("manualSearch");
        auto* toolbar=guide->findChild<QToolBar*>();
        VERIFY(page && search && toolbar);
        key(page);
        pageIs(guide,other,origin);
        const auto buttons=toolbar->findChildren<QPushButton*>();
        VERIFY(buttons.size()==4);
        QPushButton *back=nullptr,*forward=nullptr;
        for(auto* b:buttons){
            if(b->text()==(other=="ru"?"Назад":"Back"))back=b;
            if(b->text()==(other=="ru"?"Вперёд":"Forward"))forward=b;
        }
        VERIFY(back && forward);
        auto control=[&](QWidget* target){
            VERIFY(target->property("helpTopic")==topic);
            const auto previous=page->backwardHistoryCount();
            QTest::keyClick(target,Qt::Key_F1,Qt::ControlModifier);
            pageIs(guide,other,origin);
            key(target);
            pageIs(guide,other,topic);
            VERIFY(page->backwardHistoryCount()==previous+1);
            key(search);
            VERIFY(page->backwardHistoryCount()==previous+1);
            back->click();
            pageIs(guide,other,origin);
            forward->click();
            pageIs(guide,other,topic);
            back->click();
            pageIs(guide,other,origin);
            ++commands;
        };
        // Open a second topic first, so that Forward is enabled on the starting page.
        guide->showHelp("index.html#mode");
        back->click();
        pageIs(guide,other,origin);
        for(auto* b:buttons){
            QSignalSpy spy(b,&QPushButton::clicked);
            control(b);
            VERIFY(spy.size()==(b==back?2:b==forward?1:0));
        }
        auto* find=guide->findChild<QShortcut*>(QString(),Qt::FindDirectChildrenOnly);
        VERIFY(find && find->key()==QKeySequence::Find && find->property("helpTopic")==topic);
        QTest::keyClick(page,Qt::Key_F,Qt::ControlModifier);
        VERIFY(search->hasFocus());
        search->setText("sample");
        control(search);
        VERIFY(search->text()=="sample");
        const auto image=QUrl::fromLocalFile(root.filePath(other+"/training/archive.png"));
        for(int i=0;i<4;++i){
            VERIFY(QMetaObject::invokeMethod(guide,"onLinkClicked",Qt::DirectConnection,Q_ARG(QUrl,image)));
            QApplication::processEvents();
            auto* dialog=guide->findChild<QDialog*>("manualPicture",Qt::FindDirectChildrenOnly);
            VERIFY(dialog && dialog->isVisible());
            const auto zoom=dialog->findChildren<QPushButton*>();
            VERIFY(zoom.size()==4);
            ++pictures;
            QPointer<QDialog> tracked(dialog);
            control(zoom.at(i));
            VERIFY(!tracked || !tracked->isVisible());
            QCoreApplication::sendPostedEvents(nullptr,QEvent::DeferredDelete);
            VERIFY(!tracked);
        }
        guide->setLanguage(language);
        pageIs(guide,language,origin);
        guide->hide();
    }

    QJsonObject run() {
        VERIFY(qputenv("NMSDK_TRAINING_LANGUAGE",language.toUtf8()));
        ScenarioController controller;
        controller.installStartupHelp=[&](QDialog& d){new UContextHelp(&d,nullptr,"index.html",language);};
        const QStringList ids{"designer","neuron-lab","structural-training"};
        for(const auto& id:ids)controller.registry.add({id,id,{}, {},id},[this,id]{
            return std::make_unique<Host>(id,language);
        });
        chooser(controller,"index.html#mode");
        for(const auto& id:ids){
            VERIFY(controller.start(id,{},false,false));
            auto* host=controller.activeWindow();
            const bool designer=id=="designer",lab=id=="neuron-lab";
            const QString mode=designer?"index.html#mode":lab?"neuron-lab.html#mode":"training-controls.html#navigation";
            chooser(controller,mode);
            menus(host,mode,designer?17:18);
            commandsInHelp(host,designer?"index.html#manual":lab?"neuron-lab.html#help":mode);
            if(!designer)catalogue(host,!lab);
            if(id=="structural-training"){
                comparison(host,"training-results.html#archive");
                comparison(host,"training-history.html");
            }
        }
        return {{"language",language},{"f1",keys},{"visits",commands},{"modal",dialogs},{"pictures",pictures}};
    }
};
}

int main(int argc,char** argv) {
    try {
        VERIFY(argc==2 && qputenv("QT_QPA_PLATFORM","offscreen"));
        QTemporaryDir profile;
        VERIFY(profile.isValid());
        QSettings::setDefaultFormat(QSettings::IniFormat);
        QSettings::setPath(QSettings::IniFormat,QSettings::UserScope,profile.filePath("user"));
        QSettings::setPath(QSettings::IniFormat,QSettings::SystemScope,profile.filePath("system"));
        QApplication app(argc,argv);
        VERIFY(app.platformName()=="offscreen");
        app.setQuitOnLastWindowClosed(false);
        app.setProperty("uiTestIni",profile.filePath("user.ini"));
        QDir root(app.arguments().at(1));
        VERIFY(root.exists("ru/index.html") && root.exists("en/index.html"));
        app.setProperty("localManualRoot",root.canonicalPath());
        auto result=QJsonDocument(QJsonObject{{"qt",qVersion()},{"ru",Test{root,"ru"}.run()},
            {"en",Test{root,"en"}.run()}}).toJson();
        std::fputs(result.constData(),stdout);
        return 0;
    } catch(const std::exception& e) {
        std::fprintf(stderr,"SharedHelpTest failed: %s\n",e.what());
        return 1;
    }
}
