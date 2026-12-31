// Real Qt propagation through an embedded tree, a second view, and two independent help scopes.
#include "UContextHelp.h"
#include "UModernDiagramWidget.h"
#include "UModernDiagramNodeItem.h"
#include <QLineEdit>
#include <QPushButton>
#include <QSignalSpy>
#include <QDir>
#include <QGraphicsScene>
#include <QGraphicsView>
#include <QJsonDocument>
#include <QJsonObject>
#include <QSettings>
#include <QTemporaryDir>
#include <QTest>
#include <QTreeWidget>
#include <cstdio>
#include <stdexcept>

namespace {
#define VERIFY(condition) do { if(!(condition))throw std::runtime_error( \
    "line "+std::to_string(__LINE__)+" " #condition); } while(false)

int exercise(const QDir& root,const QString& language)
{
    QMainWindow host,other;
    auto* diagram=new UModernDiagramWidget(&host);
    host.setCentralWidget(diagram);
    QGraphicsView* view=nullptr;
    for(auto* candidate:diagram->findChildren<QGraphicsView*>()){
        if(candidate->property("helpProxyHost").toBool())view=candidate;
    }
    VERIFY(view && view->isInteractive() && view->scene());
    auto& scene=*view->scene();
    UModernDiagramNodeItem node(diagram,"Sample","Class");
    auto* tree=node.m_portListWidget;
    auto* proxy=node.m_portListWidgetProxy;
    VERIFY(tree && proxy && tree->property("helpTopic")=="modern-diagram.html#ports");
    VERIFY(scene.views().size()==2);
    proxy->show();
    new UContextHelp(&host,nullptr,"index.html",language);
    new UContextHelp(&other,nullptr,"training.html",language);
    host.resize(800,600);
    host.show();
    auto* section=new QTreeWidgetItem(tree,QStringList{"Outputs"});
    auto* item=new QTreeWidgetItem(section,QStringList{"Signal"});
    section->setExpanded(true);
    tree->setCurrentItem(item);
    int activated=0,keys=0;
    QObject::connect(tree,&QTreeWidget::itemActivated,[&]{++activated;});
    auto focus=[&]{
        host.activateWindow();
        view->setFocus();
        proxy->setFocus();
        tree->setFocus();
        QApplication::processEvents();
        VERIFY(!tree->parentWidget() && tree->graphicsProxyWidget()==proxy);
        VERIFY(scene.focusItem()==proxy && proxy->isVisible());
    };
    QPointer<UHelpWindow> previous;
    auto see=[&](QWidget* target,const QString& anchor) {
        QTest::keyClick(target,Qt::Key_F1);
        QApplication::processEvents();
        ++keys;
        auto guides=host.findChildren<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        VERIFY(guides.size()==1 && guides.front()->isVisible());
        VERIFY(!previous || previous==guides.front());
        previous=guides.front();
        auto* browser=previous->findChild<QTextBrowser*>();
        VERIFY(browser && !browser->toPlainText().trimmed().isEmpty());
        VERIFY(QFileInfo(browser->source().toLocalFile())==QFileInfo(root.filePath(language+"/modern-diagram.html")));
        VERIFY(browser->source().fragment()==anchor);
        VERIFY(!other.findChild<UHelpWindow*>() && !tree->findChild<UHelpWindow*>());
        VERIFY(tree->currentItem()==item && activated==0);
        previous->hide();
    };
    focus();
    QTest::keyClick(tree,Qt::Key_F1,Qt::ControlModifier);
    VERIFY(!host.findChild<UHelpWindow*>() && !other.findChild<UHelpWindow*>());
    for(auto* target:{static_cast<QWidget*>(tree),tree->viewport(),static_cast<QWidget*>(view),view->viewport()}){
        focus();
        see(target,"ports");
    }
    proxy->hide();
    host.activateWindow();
    view->setFocus();
    QApplication::processEvents();
    see(view,"view");
    // A visible tree alone is not enough. The canvas owns F1 after focus leaves the proxy.
    proxy->show();
    focus();
    scene.clearFocus();
    scene.setFocusItem(nullptr);
    VERIFY(!scene.focusItem());
    see(view,"view");
    VERIFY(!activated);
    proxy->hide();
    auto* search=diagram->findChild<QLineEdit*>(QString(),Qt::FindDirectChildrenOnly);
    VERIFY(search);
    see(search,"search");
    int menuCount=0;
    for(auto* menu:diagram->findChildren<QMenu*>(QString(),Qt::FindDirectChildrenOnly)){
        for(auto* action:menu->actions()){
            if(action->isSeparator())continue;
            const auto address=action->property("helpTopic").toString();
            VERIFY(address.startsWith("modern-diagram.html#"));
            ++menuCount;
            if(!action->isEnabled())continue;
            QSignalSpy spy(action,&QAction::triggered);
            menu->popup(host.mapToGlobal(QPoint(10,10)));
            menu->setActiveAction(action);
            VERIFY(menu->activeAction()==action);
            see(menu,address.section('#',1));
            VERIFY(spy.isEmpty() && !menu->isVisible());
        }
    }
    VERIFY(menuCount==24);
    int buttons=0;
    for(auto* button:diagram->findChildren<QPushButton*>(QString(),Qt::FindDirectChildrenOnly)){
        auto topic=button->property("helpTopic").toString();
        QSignalSpy spy(button,&QPushButton::clicked);
        if(topic=="designer.html#description"){
            QTest::keyClick(button,Qt::Key_F1);
            ++keys;
            QApplication::processEvents();
            VERIFY(previous && previous->isVisible());
            const auto url=previous->findChild<QTextBrowser*>()->source();
            VERIFY(url.fragment()=="description" && url.fileName()=="designer.html");
            previous->hide();
        }else{
            VERIFY(topic=="modern-diagram.html#palette" || topic=="modern-diagram.html#view");
            see(button,topic.section('#',1));
        }
        VERIFY(spy.isEmpty());
        ++buttons;
    }
    VERIFY(buttons==3);
    VERIFY(keys==27);
    return keys;
}
}

int main(int argc,char** argv)
{
    try{
        VERIFY(argc==2 && qputenv("QT_QPA_PLATFORM","offscreen"));
        QTemporaryDir profile;
        VERIFY(profile.isValid());
        QSettings::setDefaultFormat(QSettings::IniFormat);
        QSettings::setPath(QSettings::IniFormat,QSettings::UserScope,profile.filePath("user"));
        QSettings::setPath(QSettings::IniFormat,QSettings::SystemScope,profile.filePath("system"));
        QApplication app(argc,argv);
        VERIFY(app.platformName()=="offscreen");
        app.setQuitOnLastWindowClosed(false);
        app.setProperty("uiTestIni",profile.filePath("ui-test.ini"));
        QDir root(app.arguments().at(1));
        VERIFY(root.exists("ru/index.html") && root.exists("en/index.html"));
        app.setProperty("localManualRoot",root.canonicalPath());
        auto result=QJsonDocument(QJsonObject{{"qt",qVersion()},{"ru",exercise(root,"ru")},
                                               {"en",exercise(root,"en")}}).toJson();
        std::fputs(result.constData(),stdout);
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr,"ProxyHelpTest failed: %s\n",e.what());
        return 1;
    }
}
