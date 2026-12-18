#include "ScenarioLauncher.h"
#include <QScreen>
#include <QWindow>
#include "UStyleManager.h"
namespace scenarios {
QString local(const char* ru,const char* en)
{
    auto lang=qEnvironmentVariable("NMSDK_TRAINING_LANGUAGE");
    return QString::fromUtf8(lang=="ru" || (lang.isEmpty() && QLocale().language()==QLocale::Russian)?ru:en);
}
void ScenarioRegistry::add(ScenarioDescriptor d,Factory f)
{
    if(d.id.isEmpty() || !f || !factories.emplace(d.id,std::move(f)).second)
        throw std::invalid_argument("Invalid or duplicate scenario");
    items.append(std::move(d));
}
void designerArt(QPainter& p,QRectF rect)
{
    p.save();
    p.translate(rect.center());p.scale(rect.width()/340,rect.height()/160);
    p.translate(-170,-80);
    p.setPen(QPen(QColor("#bccedf"),1.6));
    for(int x=10;x<340;x+=14) for(int y=10;y<160;y+=14) p.drawPoint(x,y);
    auto block=[&](int x,int y,QColor color){
        p.setPen(QPen(color,2));p.setBrush(Qt::white);
        p.drawRoundedRect(QRectF(x,y,74,45),6,6);
        p.fillRect(x+5,y+5,64,5,color);
        p.setBrush(color);
        for(int s:{0,74})p.drawEllipse(QPointF(x+s,y+24),3,3);
        QPainterPath line;line.moveTo(x+10,y+30);
        for(int i=0;i<3;i++){line.lineTo(x+17+i*17,y+30);line.lineTo(x+19+i*17,y+17);line.lineTo(x+22+i*17,y+35);line.lineTo(x+25+i*17,y+30);}
        p.setBrush(Qt::NoBrush);p.drawPath(line);
    };
    p.setPen(QPen(QColor("#395d88"),2));
    for(int y:{39,121}){p.drawLine(99,y,125,y);p.drawLine(125,y,125,80);}
    p.drawLine(125,80,240,80);
    block(25,15,"#197f86");block(25,97,"#197f86");block(142,56,"#3455af");block(240,56,"#955095");
    p.restore();
}
class ScenarioCardWidget final : public QAbstractButton {
    ScenarioDescriptor item;
public:
    explicit ScenarioCardWidget(ScenarioDescriptor d):item(std::move(d)){
        setFocusPolicy(Qt::StrongFocus);setCheckable(true);setCursor(Qt::PointingHandCursor);
        setObjectName("card-"+item.id);setText(item.title);setAccessibleName(item.title);
        setAccessibleDescription(item.description);setMinimumSize(226,150);
        setSizePolicy(QSizePolicy::Expanding,QSizePolicy::Expanding);
    }
    void paintEvent(QPaintEvent*) override {
        QPainter p(this);p.setRenderHint(QPainter::Antialiasing);
        QRectF box=rect().adjusted(3,3,-3,-3);
        const auto accent=palette().highlight().color();
        p.setPen(QPen(isChecked()?accent:palette().mid().color(),isChecked()?3:1));
        p.setBrush(palette().base());p.drawRoundedRect(box,14,14);
        QRectF art=box.adjusted(10,10,-10,-68);
        p.setPen(Qt::NoPen);p.setBrush(QColor("#edf4fb"));p.drawRoundedRect(art,9,9);
        QSizeF size(340,160);size.scale(art.size(),Qt::KeepAspectRatio);
        QRectF target(QPointF(),size);target.moveCenter(art.center());
        if(item.draw)item.draw(p,target);
        QFont f=font();f.setPixelSize(17);f.setBold(true);p.setFont(f);
        p.setPen(palette().base().color().lightness()<128?QColor("#f5f8ff"):QColor("#192b43"));
        p.drawText(QRectF(14,height()-69,width()-28,64),Qt::AlignCenter|Qt::TextWordWrap,text());
        if(hasFocus() && !isChecked()){p.setPen(QPen(accent,1,Qt::DashLine));p.setBrush(Qt::NoBrush);p.drawRoundedRect(box.adjusted(4,4,-4,-4),9,9);}
    }
};
ScenarioSelectionDialog::ScenarioSelectionDialog(const ScenarioRegistry& registry,QString active,QWidget* parent)
    :QDialog(parent),items(registry.items)
{
    setObjectName("scenarioSelector");setWindowTitle("NeuroModeler");
    setWindowFlag(Qt::WindowContextHelpButtonHint,false);
    auto* screen=parent && parent->window()->windowHandle()?parent->window()->windowHandle()->screen():nullptr;
    if(!screen)screen=QGuiApplication::primaryScreen();
    const auto available=screen->availableGeometry().size();
    bool compactLayout=available.height()<550 || available.width()<650;
    auto* layout=new QVBoxLayout(this);
    if(compactLayout){layout->setContentsMargins(12,6,12,6);layout->setSpacing(5);}
    else {layout->setContentsMargins(26,20,26,20);layout->setSpacing(13);}
    auto* brand=new QLabel("NeuroModeler   "+QCoreApplication::applicationVersion());
    layout->addWidget(brand);brand->setVisible(!compactLayout);
    auto* title=new QLabel(local("Выберите сценарий работы","Choose a workspace"));
    title->setStyleSheet(compactLayout?"font-size:18px;font-weight:600":"font-size:24px;font-weight:600");layout->addWidget(title);
    scroll=new QScrollArea;scroll->setWidgetResizable(true);scroll->setFrameShape(QFrame::NoFrame);
    scroll->setFocusPolicy(Qt::NoFocus);scroll->setMinimumHeight(155);
    auto* page=new QWidget;grid=new QGridLayout(page);grid->setSpacing(14);grid->setContentsMargins(0,0,0,0);
    scroll->setWidget(page);layout->addWidget(scroll,1);
    caption=new QLabel;caption->setObjectName("scenarioCaption");caption->setWordWrap(true);
    caption->setStyleSheet(compactLayout?"font-size:13px":"font-size:15px;padding:4px");caption->setMinimumHeight(compactLayout?52:76);
    layout->addWidget(caption);
    auto* row=new QHBoxLayout;
    remember=new QCheckBox(local("Запускать выбранный сценарий сразу","Start this workspace directly"));
    remember->setObjectName("directStart");
    if(compactLayout)remember->setText(local("Запускать сразу","Start directly"));
    auto* open=new QPushButton(local("Открыть","Open"));open->setDefault(true);open->setMinimumHeight(36);
    open->setStyleSheet("QPushButton { min-width:100px; padding:4px 8px; font-size:14px; }");
    row->addWidget(remember);row->addStretch();row->addWidget(open);layout->addLayout(row);
    connect(open,&QPushButton::clicked,this,&QDialog::accept);
    for(int i=0;i<items.size();++i){
        auto* card=new ScenarioCardWidget(items[i]);card->setParent(page);cards<<card;
        if(items[i].id==active)index=i;
        card->installEventFilter(this);
        connect(card,&QAbstractButton::clicked,this,[this,i]{select(i,false);accept();});
    }
    resize(QSize(960,650).boundedTo(available-QSize(28,48)));
    select(index,true);
}
QString ScenarioSelectionDialog::selection() const{return items.at(index).id;}
bool ScenarioSelectionDialog::direct() const{return remember->isChecked();}
void ScenarioSelectionDialog::select(int i,bool focus){
    index=qBound(0,i,cards.size()-1);
    for(int j=0;j<cards.size();++j)cards[j]->setChecked(j==index);
    caption->setText(items[index].description);
    if(focus){cards[index]->setFocus();scroll->ensureWidgetVisible(cards[index],0,1);}
}
void ScenarioSelectionDialog::resizeEvent(QResizeEvent* e){
    QDialog::resizeEvent(e);
    int n=qMin(cards.size(),qMax(1,(width()-68)/244));
    if(columns==n)return;
    columns=n;
    for(auto* card:cards)grid->removeWidget(card);
    for(int i=0;i<cards.size();++i)grid->addWidget(cards[i],i/n,i%n);
}
bool ScenarioSelectionDialog::eventFilter(QObject* obj,QEvent* e){
    int i=cards.indexOf(qobject_cast<QAbstractButton*>(obj));
    if(i<0)return false;
    if(e->type()==QEvent::Enter || e->type()==QEvent::FocusIn)select(i,false);
    if(e->type()==QEvent::KeyPress){
        int key=static_cast<QKeyEvent*>(e)->key();
        if(key==Qt::Key_Enter||key==Qt::Key_Return||key==Qt::Key_Space){accept();return true;}
        if(key>=Qt::Key_Left && key<=Qt::Key_Down){
            select(index+(key==Qt::Key_Left?-1:key==Qt::Key_Right?1:key==Qt::Key_Up?-columns:columns),true);return true;
        }
    }
    return false;
}
QMainWindow* ScenarioController::activeWindow(){return current.isEmpty()?nullptr:instances.at(current)->mainWindow();}
bool ScenarioController::canExit(){
    for(auto& pair:instances)if(pair.second && !pair.second->canExit())return false;
    return true;
}
void ScenarioController::installMenu(IScenario* scenario){
    auto* menu=scenario->mainWindow()->menuBar()->addMenu(local("Сценарии","Workspaces"));
    menu->setObjectName("scenarioMenu");
    auto* action=menu->addAction(local("Сменить сценарий…","Switch workspace…"),this,[this]{change();});
    action->setShortcut(QKeySequence("Ctrl+Shift+F12"));
    for(auto d:registry.items){
        auto* a=menu->addAction(d.title,this,[this,d]{change(d.id);});
        a->setObjectName("switch-"+d.id);
    }
    menu->addSeparator();
    auto* dark=menu->addAction(local("Тёмная тема при запуске","Start with dark theme"));
    dark->setCheckable(true);
    connect(menu,&QMenu::aboutToShow,this,[this,dark]{dark->setChecked(settings.value("Startup/Theme")=="Modern Dark");});
    connect(dark,&QAction::triggered,this,[this](bool on){
        QString theme=on?"Modern Dark":"Modern Light";
        if(UStyleManager::instance()->switchTheme(theme,qApp))settings.setValue("Startup/Theme",theme);
    });
    auto* ask=menu->addAction(local("Показывать выбор при запуске","Show chooser on startup"));
    ask->setCheckable(true);
    connect(menu,&QMenu::aboutToShow,this,[this,ask]{ask->setChecked(settings.value("Startup/ShowScenarioSelector",true).toBool());});
    connect(ask,&QAction::triggered,this,[this](bool on){
        settings.setValue("Startup/ShowScenarioSelector",on);
        if(!on)settings.setValue("Startup/DefaultScenario",current);
    });
}
bool ScenarioController::start(QString id,QString config,bool force,bool persist){
    if(switching || registry.items.isEmpty())return false;
    QScopedValueRollback<bool> lock(switching,true);
    bool prompted=false,direct=false;
    if(!force && id.isEmpty() && !settings.value("Startup/ShowScenarioSelector",true).toBool())
        id=settings.value("Startup/DefaultScenario").toString();
    if(force||id.isEmpty()||!registry.factories.count(id)){
        ScenarioSelectionDialog dlg(registry,current.isEmpty()?settings.value("Startup/LastScenario").toString():current,activeWindow());
        if(dlg.exec()!=QDialog::Accepted)return false;
        id=dlg.selection();direct=dlg.direct();prompted=true;
    }
    if(id!=current){
        auto& next=instances[id];
        if(!next){next=registry.factories.at(id)();installMenu(next.get());}
        auto* prev=current.isEmpty()?nullptr:instances.at(current).get();
        try {if(prev)prev->suspend();}
        catch(const std::exception& e){
            QMessageBox::warning(activeWindow(),local("Переход отменён","Switch cancelled"),QString::fromUtf8(e.what()));
            return false;
        }
        ScenarioContext ctx{config,[this](QString target){change(target);},[this]{if(canExit())qApp->quit();}};
        if(!next->activate(ctx)){
            if(prev)prev->activate({{},ctx.switchTo,ctx.exit});
            return false;
        }
        current=id;
    }
    if(persist)settings.setValue("Startup/LastScenario",id);
    if(prompted){
        settings.setValue("Startup/ShowScenarioSelector",!direct);
        if(direct)settings.setValue("Startup/DefaultScenario",id);
    }
    return true;
}
void ScenarioController::change(QString id){start(id,{},id.isEmpty());}
}
