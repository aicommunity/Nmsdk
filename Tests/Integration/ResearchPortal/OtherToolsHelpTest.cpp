// Real Qt forms on an isolated one-channel model. Nothing is loaded from a user project.
#include "rdk_cpp_initdll.h"
#include "rdk_init.h"
#include "Application/UAppCore.h"
#include "Application/UEngineControl.h"
#include "Application/UServerTransportTcp.h"
#include "Application/UProjectDeployer.h"
#include "Engine/UStorage.h"
#include "Engine/UNet.h"
#include "UContextHelp.h"
#include "UCreateTestWidget.h"
#include "UComponentLinksWidget.h"
#include "UQuickLinkDialog.h"
#include "UClassDescriptionDisplay.h"
#include "UClassFavoritesEditor.h"
#include "UComponentsListWidgetModern.h"
#include <QAbstractButton>
#include <QCheckBox>
#include <QContextMenuEvent>
#include <QDirIterator>
#include <QFile>
#include <QHBoxLayout>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLineEdit>
#include <QListWidget>
#include <QMainWindow>
#include <QMap>
#include <QDialogButtonBox>
#include <QLabel>
#include <QPointer>
#include <QPushButton>
#include <QRadioButton>
#include <QSettings>
#include <QSignalSpy>
#include <QSpinBox>
#include <QTabWidget>
#include <QTemporaryDir>
#include <QTest>
#include <QTextBrowser>
#include <QTimer>
#include <QTreeWidget>
#include <QTreeWidgetItemIterator>
#include <cstdio>
#include <exception>
#include <stdexcept>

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

void drain()
{
    QApplication::processEvents();
    QCoreApplication::sendPostedEvents(nullptr,QEvent::DeferredDelete);
}

QString added(const char* type)
{
    const char* text=Model_AddComponent("",type);
    VERIFY(text);
    const auto name=QString::fromLocal8Bit(text);
    Engine_FreeBufString(text);
    VERIFY(!name.isEmpty());
    return name;
}

// Check all destinations in the actual model, not just the current view of the list.
QStringList endpoints()
{
    auto model=RDK::GetModelLock(0);
    VERIFY(model);
    auto net=RDK::dynamic_pointer_cast<RDK::UNet>(RDK::UEPtr<RDK::UContainer>(model.Get()));
    VERIFY(net);
    RDK::UStringLinksList links;
    net->GetLinks(links,net);
    QStringList result;
    for(int i=0;i<links.size();++i){
        const auto& link=links.GetData()[i];
        for(const auto& input:link.Connector)
            result<<QString::fromLocal8Bit((link.Item.Id+"."+link.Item.Name+"->"+input.Id+"."+input.Name).c_str());
    }
    result.sort();
    return result;
}

QTreeWidgetItem* port(QTreeWidget* tree,const QString& component,const QString& property)
{
    for(QTreeWidgetItemIterator it(tree);*it;++it){
        if((*it)->data(0,Qt::UserRole).toString()==component &&
           (*it)->data(1,Qt::UserRole).toString()==property)return *it;
    }
    return nullptr;
}

struct Test
{
    const QDir& root;
    QString language;
    RDK::UApplication& app;
    QString generator,linked,freeInput;
    const QString test="test-creator.html#",links="component-links-widget.html#",classes="class-editor.html#";
    int keys=0,modals=0,disabled=0,highlighted=0,menus=0,released=0;
    QWidget host{nullptr};

    void visit(QWidget* scope,QWidget* target,const QString& topic)
    {
        std::fprintf(stderr,"F1 %s %s\n",target?target->metaObject()->className():"missing",qPrintable(topic));
        VERIFY(target && target->isVisible() && target->isEnabled());
        auto* before=scope->findChild<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        VERIFY(!before || !before->isVisible());
        if(!qobject_cast<QMenu*>(target))target->setFocus();
        QTest::keyClick(target,Qt::Key_F1);
        QApplication::processEvents();
        const auto guides=scope->findChildren<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        VERIFY(guides.size()==1 && guides.front()->isVisible() && (!before || guides.front()==before));
        auto* body=guides.front()->findChild<QTextBrowser*>();
        const QFileInfo file(root.filePath(language+"/"+topic.section('#',0,0)));
        VERIFY(body && file.isFile() && !body->toPlainText().trimmed().isEmpty());
        const auto url=body->source();
        if(!url.isLocalFile() || QFileInfo(url.toLocalFile())!=file || url.fragment()!=topic.section('#',1))
            throw std::runtime_error(("Expected "+topic+" but opened "+url.fileName()+"#"+url.fragment()).toStdString());
        guides.front()->hide();
        scope->activateWindow();
        ++keys;
    }

    void button(QWidget* scope,QAbstractButton* b,const QString& topic)
    {
        QSignalSpy pressed(b,&QAbstractButton::pressed),clicked(b,&QAbstractButton::clicked);
        const bool checked=b->isChecked();
        visit(scope,b,topic);
        VERIFY(pressed.isValid() && clicked.isValid() && pressed.isEmpty() && clicked.isEmpty());
        VERIFY(checked==b->isChecked());
    }

    // No exception may escape a Qt event callback. Only dismiss our own exact dialog.
    template<class Check> void modal(QDialog& dialog,Check check)
    {
        std::exception_ptr error;
        bool seen=false;
        QSignalSpy accepted(&dialog,&QDialog::accepted);
        QTimer::singleShot(10,&dialog,[&]{
            try{
                VERIFY(dialog.isVisible() && QApplication::activeModalWidget()==&dialog);
                check();
                VERIFY(dialog.isVisible() && QApplication::activeModalWidget()==&dialog);
                VERIFY(!QApplication::activePopupWidget());
                seen=true;
            }catch(...){error=std::current_exception();}
            dialog.reject();
        });
        const int result=dialog.exec();
        if(error)std::rethrow_exception(error);
        VERIFY(result==QDialog::Rejected && seen && accepted.isEmpty());
        ++modals;
    }

    // The test and links panels are temporarily reparented like the Designer's execDialogUVisualControllWidget.
    template<class Check> void panel(UVisualControllerWidget* form,Check check)
    {
        QPointer<UHelpWindow> guide;
        {
            QDialog dialog(&host);
            auto* layout=new QHBoxLayout(&dialog);
            layout->addWidget(form);
            dialog.resize(1080,720);
            QObject::connect(form,&UVisualControllerWidget::closeWindow,&dialog,&QDialog::reject);
            if(auto* edit=qobject_cast<UComponentLinksWidget*>(form))
                QObject::connect(&dialog,&QDialog::rejected,edit,&UComponentLinksWidget::unInit);
            form->show();
            modal(dialog,[&]{
                check(&dialog);
                guide=dialog.findChild<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
                VERIFY(guide && !guide->isVisible());
            });
            form->hide();
            form->setParent(&host);
        }
        drain();
        VERIFY(guide.isNull() && form->parentWidget()==&host);
        ++released;
    }

    void popup(QWidget* scope,QTreeWidget* tree,QAction* action,const QString& topic,bool disabledAction=false)
    {
        VERIFY(tree->contextMenuPolicy()==Qt::ActionsContextMenu && tree->isVisible());
        VERIFY(action->isVisible() && action->isEnabled()!=disabledAction && tree->actions().contains(action));
        VERIFY(action->property("helpTopic").toString()==topic);
        QSignalSpy invoked(action,&QAction::triggered);
        auto* view=tree->viewport();
        const QPoint point(3,3);
        QContextMenuEvent event(QContextMenuEvent::Keyboard,point,view->mapToGlobal(point));
        std::exception_ptr error;
        bool seen=false;
        QTimer timer;
        timer.setSingleShot(true);
        QObject::connect(&timer,&QTimer::timeout,[&]{
            QPointer<QMenu> menu=qobject_cast<QMenu*>(QApplication::activePopupWidget());
            try{
                VERIFY(menu && menu->actions().contains(action));
                menu->setActiveAction(action);
                // Some platform styles do not allow a disabled command to become current.
                if(menu->activeAction()==action){
                    visit(scope,menu,topic);
                    VERIFY(!menu || !menu->isVisible());
                    if(disabledAction)++highlighted;
                }else VERIFY(disabledAction);
                seen=true;
            }catch(...){error=std::current_exception();}
            if(menu && menu->actions().contains(action) && menu->isVisible())menu->hide();
        });
        timer.start(10);
        QApplication::sendEvent(view,&event);
        if(error)std::rethrow_exception(error);
        VERIFY(seen && invoked.isValid() && invoked.isEmpty() && action->isEnabled()!=disabledAction);
        ++menus;
    }

    QTreeWidget* listMenu(QWidget* scope,QWidget* list)
    {
        auto* off=named<QAction>(list,"actionComponentGUI");
        QTreeWidget* tree=nullptr;
        for(auto* item:list->findChildren<QTreeWidget*>())if(item->actions().contains(off))tree=item;
        VERIFY(tree && !off->isEnabled() && off->property("helpTopic")=="components-list-widget.html#gui");
        ++disabled;
        if(tree->isVisible()){
            popup(scope,tree,off,"components-list-widget.html#gui",true);
            popup(scope,tree,named<QAction>(list,"actionReloadTree"),"components-list-widget.html#tree");
        }
        return tree;
    }

    void creator()
    {
        auto* form=new UCreateTestWidget(&host,&app);
        panel(form,[&](QDialog* dialog){
            auto* list=form->findChild<UComponentsListWidget*>();
            VERIFY(list);
            auto* tabs=named<QTabWidget>(list,"tabWidgetComponentInfo");
            VERIFY(!tabs->isTabEnabled(2));
            tabs->setCurrentIndex(0);
            auto* tree=listMenu(dialog,list);
            auto* row=port(tree,generator,{});
            VERIFY(row);
            tree->setCurrentItem(row);
            QApplication::processEvents();
            VERIFY(list->getSelectedComponentLongName()==generator);
            auto* params=named<QTreeWidget>(list,"treeWidgetParameters");
            const auto amplitudes=params->findItems("Amplitude",Qt::MatchExactly);
            VERIFY(amplitudes.size()==1);
            params->setCurrentItem(amplitudes.front());
            auto* duration=named<QLineEdit>(form,"lineEditPeriodSize");
            auto* delta=named<QLineEdit>(form,"lineEditDelta");
            auto* result=named<QTreeWidget>(form,"treeWidgetSelectedProperties");
            auto* add=named<QPushButton>(form,"pushButtonAddProperty");
            duration->setText("3200");
            delta->setText("0.125");
            visit(dialog,duration,test+"duration");
            for(const auto* name:{"radioButtonSteps","radioButtonMilliseconds"})
                button(dialog,named<QRadioButton>(form,name),test+"duration");
            visit(dialog,delta,test+"delta");
            button(dialog,add,test+"add");
            VERIFY(!result->topLevelItemCount());
            add->click(); // Explicit fixture action. Never click Create Test.
            VERIFY(result->topLevelItemCount()==1);
            auto* item=result->topLevelItem(0);
            result->setCurrentItem(item);
            VERIFY(item->text(0)==generator && item->text(1)=="Amplitude" &&
                   !item->text(3).isEmpty() && item->text(4)=="0.125");
            const auto value=item->text(3);
            delta->setText("0.25");
            visit(dialog,result,test+"add");
            for(const auto* name:{"pushButtonDeleteSelectedProperty","pushButtonClearTest"})
                button(dialog,named<QPushButton>(form,name),test+"remove");
            for(const auto* name:{"pushButtonCreateTest","pushButtonCancel"})
                button(dialog,named<QPushButton>(form,name),test+"save");
            VERIFY(result->topLevelItemCount()==1 && result->currentItem()==item && item->text(3)==value);
            VERIFY(duration->text()=="3200" && delta->text()=="0.25" && item->text(4)=="0.125");
            VERIFY(!tabs->isTabEnabled(2) && named<QRadioButton>(form,"radioButtonSteps")->isChecked());
        });
        delete form;
        UComponentsListWidgetModern modern(&host,&app);
        modern.show();
        QApplication::processEvents();
        listMenu(&host,&modern);
    }

    void linkEditor()
    {
        auto* form=new UComponentLinksWidget(&host,&app);
        QSignalSpy altered(form,&UComponentLinksWidget::updateScheme);
        for(int mode:{1,3,2}){
            if(mode==1)form->initWidget(generator);
            if(mode==2)form->initWidget(generator,freeInput);
            if(mode==3)form->initWidget(generator,linked,3);
            panel(form,[&](QDialog* dialog){
                auto* out=named<QTreeWidget>(form,"treeWidgetOutputs");
                auto* in=named<QTreeWidget>(form,"treeWidgetInputs");
                auto* list=named<QTreeWidget>(form,"treeWidgetLinks");
                auto* attach=named<QPushButton>(form,"pushButtonCreateLink");
                auto* remove=named<QPushButton>(form,"pushButtonBreakLink");
                auto* nested=named<QCheckBox>(form,"hideInternalLinksCheckBox");
                auto* keep=named<QCheckBox>(form,"autoCloseDisableCheckBox");
                VERIFY(out->topLevelItemCount()==1 && in->topLevelItemCount()==1);
                const auto pick=[](QTreeWidget* tree,const QString& name){
                    const auto matches=tree->findItems(name,Qt::MatchExactly|Qt::MatchRecursive);
                    VERIFY(!matches.isEmpty());
                    tree->setCurrentItem(matches.front());
                };
                pick(out,"Output");
                if(mode!=1)pick(in,mode==3?"Output":"Input");
                const bool transfer=mode==3;
                VERIFY(attach->text()==(transfer?"Switch":"Create Link"));
                VERIFY(list->isVisible()!=transfer && remove->isVisible()!=transfer);
                visit(dialog,out,links+(transfer?"switch":"ports"));
                visit(dialog,in,links+(transfer?"switch":"ports"));
                button(dialog,attach,links+(transfer?"switch":"create"));
                if(!transfer){
                    VERIFY(list->topLevelItemCount()==1);
                    auto* row=list->topLevelItem(0);
                    VERIFY(row->text(0)==generator && row->text(1)=="Output");
                    VERIFY(row->text(2)==linked && row->text(3)=="Input");
                    list->setCurrentItem(row);
                    visit(dialog,list,links+"break");
                    button(dialog,remove,links+"break");
                    button(dialog,nested,links+"nested");
                    VERIFY(list->currentItem()==row && nested->isChecked());
                }
                button(dialog,keep,links+"close");
                button(dialog,named<QPushButton>(form,"pushButtonCancel"),links+"close");
                VERIFY(altered.isValid() && altered.isEmpty());
            });
        }
        delete form;
    }

    void quickLink()
    {
        QPointer<UHelpWindow> guide;
        {
            UQuickLinkDialog dialog(&host,QString(),&app);
            modal(dialog,[&]{
                QTreeWidget *out=nullptr,*in=nullptr;
                for(auto* tree:dialog.findChildren<QTreeWidget*>()){
                    if(port(tree,generator,"Output"))out=tree;
                    if(port(tree,freeInput,"Input"))in=tree;
                }
                VERIFY(out && in && out!=in);
                auto* left=out->parentWidget()->findChild<QLineEdit*>();
                auto* right=in->parentWidget()->findChild<QLineEdit*>();
                VERIFY(left && right && left!=right);
                QPushButton *create=nullptr,*cancel=nullptr;
                const auto buttons=dialog.findChildren<QPushButton*>();
                VERIFY(buttons.size()==2);
                for(auto* b:buttons){if(b->isEnabled())cancel=b;else create=b;}
                VERIFY(create && cancel && create->property("helpTopic")==links+"preview");
                visit(&dialog,left,links+"quick");
                visit(&dialog,right,links+"quick");
                VERIFY(!create->isEnabled());
                auto* source=port(out,generator,"Output");
                auto* destination=port(in,freeInput,"Input");
                out->setCurrentItem(source);
                in->setCurrentItem(destination);
                VERIFY(create->isEnabled());
                visit(&dialog,out,links+"quick");
                visit(&dialog,in,links+"quick");
                button(&dialog,create,links+"preview");
                right->setText("NoMatchingPort_01");
                VERIFY(!create->isEnabled() && destination->isHidden());
                visit(&dialog,right,links+"quick");
                VERIFY(!create->isEnabled() && right->text()=="NoMatchingPort_01");
                button(&dialog,cancel,links+"preview");
                guide=dialog.findChild<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
                VERIFY(guide);
            });
        }
        VERIFY(guide.isNull());
        ++released;
    }

    void describe()
    {
        // Seed an in-memory description. Never rely on installed class XML.
        RDK::UEPtr<RDK::UContainerDescription> description(new RDK::UContainerDescription());
        {
            auto storage=RDK::GetStorageLock();
            VERIFY(storage && storage->CheckClass("NPGenerator"));
            description->SetStorage(storage.Get());
            description->SetClassNameValue("NPGenerator");
            RDK::UPropertyDescription amplitude;
            amplitude.Header="Amplitude";
            amplitude.Type="double";
            amplitude.DataSelectionType=4;
            amplitude.ValueList={"0","1"};
            amplitude.Step="0.25";
            amplitude.PropertyType=ptPubParameter;
            VERIFY(description->SetPropertyDescription("Amplitude",amplitude));
            description->AddNewFavorite("Signal01","{CompName}:Amplitude");
            storage->SetClassDescription("NPGenerator",description);
        }
        // Mirror the production class window. Its central widget installs the field routes.
        QPointer<QMainWindow> window=new QMainWindow(&host);
        window->setAttribute(Qt::WA_DeleteOnClose);
        window->setProperty("helpTopic","modern-diagram.html#class");
        QPointer<UClassDescriptionDisplay> form=new UClassDescriptionDisplay("NPGenerator");
        // If a check fails, release the form before its host starts destroying children.
        // Destroying a still-visible host can otherwise start a save prompt during unwinding.
        struct Guard {
            QPointer<UClassDescriptionDisplay> editor;
            ~Guard(){ delete editor.data(); }
        } guard{form};
        window->setCentralWidget(form);
        window->resize(1080,720);
        window->show();
        window->activateWindow();
        QApplication::processEvents();
        const auto before=description->GetFavorites();
        auto* entries=named<QListWidget>(form,"listWidgetProperties");
        std::fprintf(stderr,"Class property count %d, current %s\n",entries->count(),
                     entries->currentItem()?qPrintable(entries->currentItem()->text()):"none");
        // SetClassNameValue populates the normal public properties as well.
        const auto amplitudes=entries->findItems("Amplitude",Qt::MatchExactly);
        VERIFY(amplitudes.size()==1);
        entries->setCurrentItem(amplitudes.front());
        VERIFY(entries->currentItem()==amplitudes.front());
        visit(&host,entries,classes+"properties");
        for(const auto* name:{"textEditHeader","textEditDescription"})
            visit(&host,named<QTextEdit>(form,name),classes+"class");
        for(const auto* name:{"textEditHeaderProp","textEditDescProp"})
            visit(&host,named<QTextEdit>(form,name),classes+"properties");
        auto* kind=named<QSpinBox>(form,"spinBoxDataSelecType");
        auto* step=named<QLineEdit>(form,"lineEditStep");
        auto* values=named<QLineEdit>(form,"lineEditValList");
        VERIFY(kind->value()==4 && step->text()=="0.25" && values->text()=="0 1");
        visit(&host,kind,classes+"selection");
        visit(&host,values,classes+"selection");
        visit(&host,step,classes+"selection");
        VERIFY(kind->value()==4 && step->text()=="0.25" && values->text()=="0 1");
        auto* tree=named<QTreeWidget>(form,"treeWidgetFavorites");
        VERIFY(tree->topLevelItemCount()==1);
        tree->setCurrentItem(tree->topLevelItem(0));
        visit(&host,tree,classes+"favorites");
        QAction *open=nullptr,*erase=nullptr;
        for(auto* a:tree->actions()){
            if(a->text()=="Create New")open=a;
            if(a->text()=="Delete")erase=a;
        }
        VERIFY(open && erase);
        popup(&host,tree,erase,classes+"favorites");
        popup(&host,tree,open,classes+"favorites");
        VERIFY(!form->findChild<UClassFavoritesEditor*>() && tree->topLevelItemCount()==1);
        open->trigger();
        QApplication::processEvents();
        QPointer<UClassFavoritesEditor> editor=form->findChild<UClassFavoritesEditor*>();
        VERIFY(editor && editor->isWindow() && editor->isVisible() && editor->parentWidget()==form.data());
        auto* path=named<QLineEdit>(editor,"lineEditFullPath");
        auto* key=named<QLineEdit>(editor,"lineEditFavName");
        auto* params=named<QTreeWidget>(editor,"treeWidgetParameters");
        visit(&host,params,classes+"path");
        key->setText("Uncommitted02");
        path->setText("{CompName}:Amplitude");
        QSignalSpy submitted(editor.data(),&UClassFavoritesEditor::CreateNewFavorite);
        visit(&host,key,classes+"path");
        visit(&host,path,classes+"path");
        button(&host,named<QPushButton>(editor,"pushButtonCreate"),classes+"insert");
        auto* dismiss=named<QPushButton>(editor,"pushButtonClose");
        button(&host,dismiss,classes+"insert");
        VERIFY(editor->isVisible() && key->text()=="Uncommitted02" && path->text()=="{CompName}:Amplitude");
        VERIFY(submitted.isValid() && submitted.isEmpty() && before==description->GetFavorites());
        dismiss->click();
        VERIFY(editor && !editor->isVisible());
        open->trigger();
        QApplication::processEvents();
        VERIFY(editor && editor->isVisible() && form->findChildren<UClassFavoritesEditor*>().size()==1);
        visit(&host,key,classes+"path");
        auto* close=named<QPushButton>(form,"pushButtonCancel");
        button(&host,close,classes+"save");
        // Close the parent while the separate favorites window is still visible.
        std::exception_ptr error;
        bool declined=false;
        QPointer<UHelpWindow> questionGuide;
        QTimer prompt;
        prompt.setSingleShot(true);
        QObject::connect(&prompt,&QTimer::timeout,[&]{
            auto* box=qobject_cast<QDialog*>(QApplication::activeModalWidget());
            if(!box || box->parentWidget()!=form.data() || box->objectName()!="classDescriptionSave")return;
            auto* buttons=box->findChild<QDialogButtonBox*>();
            if(!buttons || buttons->standardButtons()!=(QDialogButtonBox::Yes|QDialogButtonBox::No))return;
            auto* no=buttons->button(QDialogButtonBox::No);
            try{
                auto* question=box->findChild<QLabel*>();
                VERIFY(no && no->isDefault() && no->text()==(language=="ru"?"Нет":"No"));
                VERIFY(question && question->text().contains("NPGenerator") &&
                       question->text().startsWith(language=="ru"?"Перезаписать":"Overwrite"));
                VERIFY(editor && !editor->isVisible());
                button(box,no,classes+"save");
                VERIFY(box->isVisible() && QApplication::activeModalWidget()==box);
                questionGuide=box->findChild<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
                VERIFY(questionGuide);
                declined=true;
            }catch(...){error=std::current_exception();}
            if(no)no->click();
        });
        prompt.start(10);
        close->click();
        if(error)std::rethrow_exception(error);
        drain();
        VERIFY(declined && questionGuide.isNull() && editor.isNull() && form.isNull() && window.isNull());
        VERIFY(before==description->GetFavorites() && !QApplication::activeModalWidget());
        ++released;
    }

    QJsonObject run()
    {
        VERIFY(qputenv("NMSDK_TRAINING_LANGUAGE",language.toUtf8()));
        new UContextHelp(&host,nullptr,"index.html",language);
        host.resize(1100,760);
        host.show();
        host.activateWindow();
        drain();
        const auto before=endpoints();
        VERIFY(before==QStringList{generator+".Output->"+linked+".Input"});
        creator();
        linkEditor();
        quickLink();
        describe();
        VERIFY(before==endpoints() && !app.IsChannelStarted(0));
        VERIFY(disabled==2 && menus>=4 && modals==5 && released==6);
        VERIFY(!QApplication::activeModalWidget() && !QApplication::activePopupWidget());
        return {{"f1",keys},{"modalEditors",modals},{"menus",menus},{"disabled",disabled},
                {"disabledHighlighted",highlighted},{"releasedManuals",released},
                {"favoritesReleased",true},{"unchangedLinks",true}};
    }
};

std::string native(const QString& path)
{
    const auto bytes=path.toLocal8Bit();
    VERIFY(QString::fromLocal8Bit(bytes)==path);
    return bytes.toStdString();
}

QMap<QString,QByteArray> files(const QString& path)
{
    QMap<QString,QByteArray> result;
    QDirIterator entries(path,QDir::Files|QDir::Hidden,QDirIterator::Subdirectories);
    while(entries.hasNext()){
        const auto name=entries.next();
        VERIFY(!entries.fileInfo().isSymLink());
        // RDK may append diagnostics to the dedicated log while widgets exist.
        if(name.contains("/Log/"))continue;
        QFile file(name);
        VERIFY(file.open(QIODevice::ReadOnly));
        result.insert(name,file.readAll());
        VERIFY(file.error()==QFileDevice::NoError);
    }
    return result;
}

void run(const QTemporaryDir& profile,const QDir& root)
{
    const QDir work(profile.filePath("local/runtime/Release"));
    const QString project=profile.filePath("projects/Fixture01");
    VERIFY(QDir().mkpath(work.path()) && QDir().mkpath(project));
    struct Restore {QString target;~Restore(){QDir::setCurrent(target);}} restore{QDir::currentPath()};
    VERIFY(QDir::setCurrent(work.path()));
    for(const auto* name:{"ClDesc","WatchPresets","Libraries","Log"})
        VERIFY(QDir().mkpath(work.filePath(name)));
    QFile config(work.filePath("Test.ini"));
    const QByteArray settings="[General]\nProgramName=OtherToolsHelpTest\n"
        "ConfigsMainPath=../../../projects/\nLibrariesPath=Libraries/\nClDescPath=ClDesc/\n"
        "WatchPresetsPath=WatchPresets/\nAutoexecLastProjectFlag=0\nAutoStartProjectFlag=0\n"
        "[Server]\nAutostartServer=0\n";
    VERIFY(config.open(QIODevice::NewOnly|QIODevice::WriteOnly) && config.write(settings)==settings.size());
    config.close();

    Core core;
    auto& app=core.application;
    app.SetWorkDirectory(native(work.path()+"/"));
    VERIFY(core.Init(native(work.filePath("OtherToolsHelpTest")),native(config.fileName()),
                     native(work.filePath("Log/")),"Test",0,nullptr)==0 && app.IsInit());
    VERIFY(core.startProjectName.empty() && !core.autoexecLastProjectFlag &&
           !core.autoStartProjectFlag && !core.serverAutostartFlag);
    VERIFY(core.PostInit()==0 && !app.GetProjectOpenFlag());
    VERIFY(app.CreateProject(native(QDir::toNativeSeparators(project+"/project.ini")),"Model"));
    VERIFY(app.GetProjectOpenFlag() && app.GetNumChannels()==1 && !app.IsChannelStarted(0));
    VERIFY(QDir(QString::fromLocal8Bit(app.GetProjectPath().c_str())).canonicalPath()==QDir(project).canonicalPath());
    {
        auto storage=RDK::GetStorageLock();
        VERIFY(storage && storage->CheckClass("NPGenerator") && storage->CheckClass("NArticleNeuron"));
        storage->SetClDescPath(native(work.filePath("ClDesc/")));
    }
    const auto generator=added("NPGenerator");
    const auto linked=added("NArticleNeuron");
    const auto spare=added("NArticleNeuron");
    VERIFY(linked!=spare);
    VERIFY(Model_CreateLinkByName(generator.toLocal8Bit().constData(),"Output",
                                  linked.toLocal8Bit().constData(),"Input")==RDK_SUCCESS);
    drain();
    const auto initial=files(project);
    VERIFY(initial.contains(project+"/project.ini"));
    const auto descriptions=files(work.filePath("ClDesc"));
    VERIFY(descriptions.isEmpty());
    QJsonObject report{{"qt",qVersion()}};
    for(const auto& lang:QStringList{"ru","en"}){
        std::fprintf(stderr,"OtherToolsHelpTest %s\n",qPrintable(lang));
        QPointer<UHelpWindow> manual;
        {
            Test t{root,lang,app,generator,linked,spare};
            report.insert(lang,t.run());
            manual=t.host.findChild<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
            VERIFY(manual && !manual->isVisible());
        }
        drain();
        VERIFY(manual.isNull() && !QApplication::activeModalWidget() && !QApplication::activePopupWidget());
        for(auto* widget:QApplication::allWidgets()){
            VERIFY(!qobject_cast<UClassFavoritesEditor*>(widget) && !qobject_cast<UClassDescriptionDisplay*>(widget));
            VERIFY(!qobject_cast<UHelpWindow*>(widget));
        }
        VERIFY(initial==files(project) && descriptions==files(work.filePath("ClDesc")));
        VERIFY(!work.exists("NPGenerator.xml") && app.GetProjectOpenFlag() && !app.IsChannelStarted(0));
    }
    VERIFY(config.open(QIODevice::ReadOnly) && config.readAll()==settings);
    config.close();
    VERIFY(app.CloseProject() && !app.GetProjectOpenFlag());
    report.insert("unchangedProjectDuringF1",true);
    report.insert("classFilesWritten",false);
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
        QApplication::setAttribute(Qt::AA_DontUseNativeDialogs);
        QApplication ui(argc,argv);
        ui.setOrganizationName("Isolated");
        ui.setApplicationName("OtherToolsHelpTest");
        ui.setQuitOnLastWindowClosed(false);
        ui.setProperty("uiTestIni",profile.filePath("settings.ini"));
        VERIFY(ui.platformName()=="offscreen");
        QDir root(ui.arguments().at(1));
        VERIFY(root.isAbsolute() && root.exists("ru/index.html") && root.exists("en/index.html"));
        ui.setProperty("localManualRoot",root.canonicalPath());
        run(profile,root);
        return 0;
    } catch(const std::exception& e) {
        std::fprintf(stderr,"OtherToolsHelpTest failed: %s\n",e.what());
        return 1;
    }
}
