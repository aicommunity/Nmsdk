#include "Wizard.h"
#include <QApplication>
#include <QDesktopServices>
#include <QUrl>
#include <QComboBox>
#include <QCheckBox>
#include <QDialog>
#include <QFileDialog>
#include <QGridLayout>
#include <QLabel>
#include <QLineEdit>
#include <QPlainTextEdit>
#include <QProgressBar>
#include <QPushButton>
#include <QScrollArea>
#include <QTimer>
#include <QVBoxLayout>
#include <QScreen>
#include <array>
#include <iostream>
#ifdef NM_WIZARD_TEST
#include "CheckUI.h"
#endif

namespace nm::setup::wizard {
namespace {
QString q(const std::string& value) {return QString::fromUtf8(value.data(),int(value.size()));}
std::string value(const QString& text) {return text.toUtf8().toStdString();}
QPushButton* button(const QString& text) {
    auto b=new QPushButton(text);
    b->setAutoDefault(false);
    return b;
}
QLabel* label(const QString& text) {
    auto l=new QLabel;
    l->setTextFormat(Qt::PlainText);
    l->setText(text);
    l->setWordWrap(true);
    return l;
}
class Window final : public QDialog {
    Wizard wizard;
    Page page;
    QLabel* headline=label({});
    QLabel* note=label({});
    QLabel* status=nullptr;
    QScrollArea* scroll=new QScrollArea;
    QPushButton* back=button({});
    QPushButton* next=button({});
    QPushButton* closeButton=button(QStringLiteral("Отмена"));
    QPlainTextEdit* details=nullptr;
    QProgressBar* bar=nullptr;
    QCheckBox* confirm=nullptr;
    QCheckBox* addon=nullptr;
    std::array<QCheckBox*,componentLabels.size()> choices{};
    std::array<QWidget*,Count> boxes{};
    QTimer timer;
    void read() {
        auto& f=wizard.form;
        for (const auto& row:page.fields) {
            auto* box=boxes[row.id];
            if (auto combo=qobject_cast<QComboBox*>(box)) {
                if (row.id==ActionId) f.action=combo->currentIndex();
                if (row.id==Format) f.format=combo->currentIndex();
                if (row.id==StartMode) f.mode=combo->currentIndex();
                if (row.id==Platform) f.platform=combo->currentIndex();
            } else if (auto pins=qobject_cast<QPlainTextEdit*>(box)) f.text[row.id]=value(pins->toPlainText());
            else f.text[row.id]=value(static_cast<QLineEdit*>(box)->text());
        }
        if (addon) f.addon=addon->isChecked();
    }
    void updateChoices() {
        page=wizard.page();
        for (std::size_t i=0;i<choices.size();++i)
            choices[i]->setChecked(wizard.form.requested.test(i));
        static_cast<QComboBox*>(boxes[PresetId])->setCurrentIndex(wizard.form.preset);
        details->setPlainText(q(page.details));
        next->setEnabled(page.canAdvance);
    }
    void render(Field focus=ActionId) {
        auto old=scroll->takeWidget();
        if (old) {old->hide();old->deleteLater();}
        page=wizard.page();
        boxes={};
        choices={};
        addon=confirm=nullptr;
        details=nullptr;
        status=nullptr;
        bar=nullptr;
        headline->setText(q(page.header));
        note->setText(q(page.note));
        auto pane=new QWidget;
        auto list=new QVBoxLayout(pane);
        list->setContentsMargins(26,15,26,10);
        list->setSpacing(6);
        for (const auto& row:page.fields) {
            auto id=row.id;
            auto prompt=label(q(row.label));
            list->addWidget(prompt);
            auto group=new QHBoxLayout;
            list->addLayout(group);
            if (!row.options.empty()) {
                auto combo=new QComboBox;
                for (auto& s : row.options) combo->addItem(q(s));
                combo->setCurrentIndex(id==ActionId?wizard.form.action:id==Format?wizard.form.format:
                                       id==StartMode?wizard.form.mode:id==PresetId?wizard.form.preset:wizard.form.platform);
                connect(combo,qOverload<int>(&QComboBox::activated),this,[this,id](int index) {
                    if (id==PresetId) { wizard.form.choosePreset(index); updateChoices(); return; }
                    read(); if (id!=Platform) render(id);
                });
                boxes[id]=combo;
            } else if (id==Pins) {
                auto pins=new QPlainTextEdit(q(wizard.form.text[id]));
                pins->setFixedHeight(pins->fontMetrics().height()*3+15);
                boxes[id]=pins;
            } else {
                auto input=new QLineEdit(q(wizard.form.text[id]));
                input->setClearButtonEnabled(true);
                boxes[id]=input;
            }
            group->addWidget(boxes[id],1);
            boxes[id]->setAccessibleName(q(row.label));
            prompt->setBuddy(boxes[id]);
            if (row.directory) {
                auto pick=button(QStringLiteral("Обзор…"));
                pick->setAccessibleName(q(row.label));
                connect(pick,&QPushButton::clicked,this,[this,id]{
                    const auto parent=id==Destination && wizard.form.action==0;
                    auto selected=QFileDialog::getExistingDirectory(this,parent?QStringLiteral("Родительская папка"):
                              QStringLiteral("Выберите папку"),{},QFileDialog::ShowDirsOnly|QFileDialog::DontResolveSymlinks);
                    if (!selected.isEmpty())
                        static_cast<QLineEdit*>(boxes[id])->setText(q(selectedFolder(fs::u8path(value(selected)),wizard.form.action,id).u8string()));
                });
                group->addWidget(pick);
            }
            list->addSpacing(3);
        }
        if (page.showAddon) {
            addon=new QCheckBox(QStringLiteral("Проверить также дополнение Developer"));
            addon->setChecked(wizard.form.addon);
            list->addWidget(addon);
        }
        if (boxes[PresetId]) {
            auto grid=new QGridLayout;
            list->addLayout(grid);
            for (std::size_t i=0;i<choices.size();++i) {
                auto box=new QCheckBox(q(componentLabels[i]));
                choices[i]=box;
                grid->addWidget(box,int(i/2),int(i%2));
                box->setChecked(wizard.form.requested.test(i));
                connect(box,&QCheckBox::clicked,this,[this,i](bool on) {
                    wizard.form.chooseComponent(i,on);
                    updateChoices();
                });
            }
        }
        if (!page.details.empty()) {
            details=new QPlainTextEdit(q(page.details));
            details->setReadOnly(true);
            details->setAccessibleName(q(page.header));
            details->setMinimumHeight(140);
            list->addWidget(details,1);
        } else list->addStretch(1);
        if (page.ask) {
            confirm=new QCheckBox(q(confirmation()));
            connect(confirm,&QCheckBox::toggled,next,&QPushButton::setEnabled);
            list->addWidget(confirm);
        }
        if (wizard.busy()) {
            status=label(q(wizard.progress().status));
            bar=new QProgressBar;
            bar->setRange(0,0);
            list->insertWidget(0,status);
            list->insertWidget(1,bar);
        }
        scroll->setWidget(pane);
        next->setText(q(page.next));
        next->setVisible(!page.next.empty());
        next->setEnabled(!page.ask && page.canAdvance);
        back->setText(q(page.back));
        back->setVisible(!page.back.empty());
        closeButton->setText(wizard.busy()?QStringLiteral("Прервать"):QStringLiteral("Отмена"));
        closeButton->setEnabled(true);
        closeButton->setVisible(wizard.stage()!=Stage::done && wizard.stage()!=Stage::live);
        if (boxes[focus]) boxes[focus]->setFocus();
        else if (boxes[PresetId]) boxes[PresetId]->setFocus();
        else if (boxes[StartMode]) boxes[StartMode]->setFocus();
        else if (wizard.busy()) closeButton->setFocus();
        else if (confirm) confirm->setFocus();
        else next->setFocus();
    }
    void reject() override {
        if (wizard.busy()) {wizard.cancel();closeButton->setEnabled(false);}
        else if (wizard.closeRequested()) QDialog::reject();
        else render();
    }
    void tick() {
        if (wizard.poll()) render();
        else if (wizard.busy()) {
            const auto update=wizard.progress();
            status->setText(q(update.status));
            bar->setRange(0,update.percent<0?0:100);
            if (update.percent>=0) bar->setValue(update.percent);
        }
    }
public:
    explicit Window(const fs::path& medium):wizard(medium) {
        // This is only an initial selection. The approved medium is still checked.
        static_assert(NMSDK_SETUP_PAYLOAD_QT == 5 || NMSDK_SETUP_PAYLOAD_QT == 6);
        wizard.form.platform = NMSDK_SETUP_PAYLOAD_QT == 6 ? 1 : 0;
        setWindowTitle(QStringLiteral("NeuroModeler  ·  Установка"));
        auto frame=new QVBoxLayout(this);
        frame->setContentsMargins(0,0,0,0);frame->setSpacing(0);
        auto banner=new QWidget;
        banner->setObjectName("banner");
        auto header=new QVBoxLayout(banner);
        header->setContentsMargins(26,18,26,20);
        auto font=headline->font();font.setBold(true);font.setPixelSize(22);headline->setFont(font);
        header->addWidget(headline);header->addWidget(note);
        frame->addWidget(banner);
        scroll->setFrameShape(QFrame::NoFrame);
        scroll->setWidgetResizable(true);
        frame->addWidget(scroll,1);
        auto actions=new QHBoxLayout;
        actions->setContentsMargins(26,14,26,18);
        actions->addWidget(back);actions->addStretch();actions->addWidget(next);actions->addWidget(closeButton);
        frame->addLayout(actions);
        next->setObjectName("next");
        next->setDefault(true);
        setStyleSheet("QWidget#banner { background: #1a364c; } QWidget#banner QLabel{ color:white; }"
                "QLineEdit,QComboBox{min-height:26px;} QPushButton{padding:5px 16px;min-height:22px;}"
                "QPushButton#next:enabled{color:white; background:#12675b; border:2px solid #12675b;border-radius:4px;}"
                "QPushButton#next:focus{border:2px solid #d5ab45;}");
        connect(next,&QPushButton::clicked,this,[this] {
            if (wizard.stage()==Stage::edit || wizard.stage()==Stage::done) read();
#ifdef NMSDK_SETUP_LAUNCH
            if (wizard.stage()==Stage::live) {
                if (wizard.browse()) {
#ifdef NM_START_TEST
                    ++browserRequests;
#else
                    if (!QDesktopServices::openUrl(QUrl(q(localUrl),QUrl::StrictMode))) wizard.browseFailed();
#endif
                }
                render();
                return;
            }
#endif
            if (wizard.advance(confirm && confirm->isChecked())) accept();
            else render();
        });
        connect(back,&QPushButton::clicked,this,[this]{wizard.back();render();});
        connect(closeButton,&QPushButton::clicked,this,[this]{reject();});
        connect(&timer,&QTimer::timeout,this,[this]{tick();});
        render();
        timer.start(70);
        resize(QSize(780,770).boundedTo(QGuiApplication::primaryScreen()->availableSize()-QSize(30,60)));
    }
#ifdef NM_WIZARD_TEST
#ifdef NM_START_TEST
    int browserRequests=0;
    void closeWhileBusy(){ close(); if (!isVisible()) throw std::runtime_error("window closed while busy"); }
#endif
    bool selectedPlatform(const QByteArray& target) const {
        auto* box=static_cast<QComboBox*>(boxes[Platform]);
        return box && box->currentText().toUtf8()==target && box->currentIndex()==wizard.form.platform;
    }
    Wizard& task(){ return wizard; }
    void pulse(){ tick(); }
    void put(Field id,const std::string& text){
        if (id==Pins) static_cast<QPlainTextEdit*>(boxes[id])->setPlainText(q(text));
        else static_cast<QLineEdit*>(boxes[id])->setText(q(text));
    }
    void choose(Field id,int i){
        auto combo=static_cast<QComboBox*>(boxes[id]);
        combo->setCurrentIndex(i);combo->activated(i);
    }
    void go(){ next->click(); }
    void previous(){ back->click(); }
    void abort(){ closeButton->click(); }
    void approve(){ confirm->click(); }
    void extension(){ addon->click(); }
    void toggle(std::size_t i){ choices.at(i)->click(); }
    selection::Choices checked() const {
        selection::Choices result;
        for (std::size_t i=0;i<choices.size();++i)
            result.set(i,choices[i] && choices[i]->isChecked());
        return result;
    }
    bool enabled(){return next->isEnabled();}
    std::string pageText(){return details?value(details->toPlainText()):std::string();}
    void capture(const std::string& number){
        QApplication::processEvents();
        for (auto h:{next,back,closeButton}) if (h->isVisible() && (h->width()<h->sizeHint().width() ||
                      h->height()<h->sizeHint().height())) throw std::runtime_error("button clipped");
        if (!grab().save(q("gui"+number+".png"))) throw std::runtime_error("save preview");
    }
#endif
};
} // namespace
int run(const fs::path& medium) {
#ifndef NM_WIZARD_TEST
    if (qEnvironmentVariableIsEmpty("DISPLAY") && qEnvironmentVariableIsEmpty("WAYLAND_DISPLAY")) {
        std::cerr<<"Нет графического сеанса. Для работы в терминале запустите NeuroModelerSetup --interactive.\n";
        return 64;
    }
#endif
    char name[]="NeuroModelerSetup";
    int count=1;
    char* args[]={name,nullptr};
    QApplication app(count,args);
    Window window(medium);
#ifdef NM_WIZARD_TEST
    if (QGuiApplication::platformName()!="offscreen") return 72;
    window.show();
    const auto expected = qgetenv("WIZARD_TEST_TARGET");
    if (!window.selectedPlatform(expected)) return 73;
    const bool qt6 = expected=="linux-x64-qt6";
    window.choose(Platform, qt6 ? 0 : 1);
    if (!window.selectedPlatform(qt6 ? "linux-x64-qt5" : "linux-x64-qt6")) return 74;
    window.choose(Platform, qt6 ? 1 : 0);
    if (!window.selectedPlatform(expected)) return 75;
    std::cout << "Default platform and manual switching: " << expected.constData() << "\n";
    std::cout << "Qt " << qVersion() << " offscreen\n";
#ifdef NM_START_TEST
    return checkStart(window);
#else
    return check(window);
#endif
#else
    window.exec();return 0;
#endif
}
} // namespace nm::setup::wizard
