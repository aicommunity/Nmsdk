#pragma once
#include "DesignerPractice.h"
#include <QAction>
#include <QApplication>
#include <QDialogButtonBox>
#include <QFileDialog>
#include <QElapsedTimer>
#include <QInputDialog>
#include <QLineEdit>
#include <QWizard>
#include <cmath>
#include <QMessageBox>
#include <QPushButton>
#include <QTimer>
#include <stdexcept>

namespace designer_practice {
using Host = UGEngineControlWidget;
using Practice = NMSDK::portal::DesignerPractice;

inline void check(bool result, const char* message) {
    if (!result) throw std::runtime_error(message);
}

inline void trigger(Host& host, const char* name) {
    auto* action = host.findChild<QAction*>(name);
    check(action && action->isEnabled(), name);
    action->trigger();
    QApplication::processEvents();
}

template<class T>
void set(const RDK::UEPtr<RDK::UContainer>& node, const char* name, T expected) {
    auto property = node->FindProperty(name);
    auto* p = dynamic_cast<RDK::UVBaseDataProperty<T>*>(property.Get());
    check(p != nullptr, name);
    p->SetData(expected);
    check(p->GetData() == expected, name);
}

// The driver supplies model edits via the same RDK storage, component and
// link APIs as the editor. Create, Save and Load go through actual Qt actions.
inline void assemble(Host& host, const QString& mode) {
    auto& app = *host.engineApplication();
    auto config = app.GetProjectConfig();
    check(config.ChannelsConfig.size() == 1, "unexpected clock count");
    if (mode == "pass") {
        auto* wizard = host.findChild<UCreateConfigurationWizardWidget*>();
        check(wizard != nullptr,"missing Config Options");
        wizard->setWizardStyle(QWizard::ModernStyle);
        trigger(host,"actionConfigOptions");
        check(wizard->isVisible(),"Config Options");
        wizard->next();
        auto* global = wizard->findChild<QLineEdit*>("lineEditTimeStepDurationGlobal");
        auto* def = wizard->findChild<QLineEdit*>("lineEditTimeStepDurationDefault");
        check(global && def && global->isVisible() && def->isVisible(), "frequency fields");
        global->setText("8000");
        def->setText("8000");
        wizard->next();
        auto* finish = wizard->button(QWizard::FinishButton);
        check(finish && finish->isEnabled(), "Finish unavailable");
        finish->click();
        QApplication::processEvents();
        check(!wizard->isVisible(),"wizard did not apply settings");
    } else {
        config.ChannelsConfig[0].GlobalTimeStep = mode == "global" ? 4000 : 8000;
        config.ChannelsConfig[0].DefaultTimeStep = mode == "default" ? 4000 : 8000;
        if (mode=="changed" || mode=="late" || mode=="foreign-save" || mode=="post-file")
            config.ProjectAutoSaveFlag=false;
        check(app.UpdateProject(config), "update channel");
    }
    auto model = RDK::GetModelLock<RDK::UNet>(0);
    auto storage = RDK::GetStorageLock(0);
    check(model && storage && model->GetNumComponents() == 0, "expected blank model");
    auto add = [&](const char* type, const char* name) {
        auto node = RDK::dynamic_pointer_cast<RDK::UContainer>(storage->TakeObject(type));
        check(node && node->SetName(name) && node->Default(), name);
        check(model->AddComponent(node) != RDK::ForbiddenId, "add component");
        return node;
    };
    auto generator = add("NPGenerator","PGenerator");
    set(generator,"Delay",.1);
    set(generator,"Amplitude",1.);
    set(generator,"Frequency",5.);
    set(generator,"FrequencyDeviation",mode == "deviation" ? .2 : 0.);
    set(generator,"PulseLength",.001);
    for (bool cs : {true,false}) {
        const auto name = cs ? "CSNM" : "IaF";
        const auto node = add("NArticleNeuron", name);
        set(node,"Ns",1);
        set(node,"Nd",0);
        set(node,"Nsyn",1);
        set(node,"Mode",cs ? 3 : mode == "mode" ? 3 : 2);
        set(node,"Gain",cs ? (mode == "gain" ? 1. : .3) : 1.);
        if (cs || mode != "missing")
            check(model->CreateLink("PGenerator","Output",name,
                                    !cs && mode=="port" ? "NegativeInput" : "Input"), "add link");
    }
    if (mode == "extra") add("NPGenerator","Unrelated");
    model->Init();
    check(model->Build() && model->Reset(), "build diagram");
}

inline void create(Host& host, bool cancel) {
    bool choice = false, declined = false;
#if defined(Q_OS_WIN) && QT_VERSION < QT_VERSION_CHECK(6,0,0)
    // Qt 5.15.2 offscreen crashes inside this legacy question's showEvent.
    // Filter that event alone. The real question still runs its modal loop
    // and receives a click on its own Yes/No button below.
    struct LegacyShow final : QObject {
        bool eventFilter(QObject* obj,QEvent* ev) override {
            if (ev->type()!=QEvent::Show) return false;
            auto* dialog=qobject_cast<QMessageBox*>(obj);
            return dialog && dialog->text()=="Autocreate configuration folder?" &&
                   dialog->standardButtons()==(QMessageBox::Yes|QMessageBox::No);
        }
    } legacy;
    if (QApplication::platformName()=="offscreen" && QByteArray(qVersion())=="5.15.2")
        qApp->installEventFilter(&legacy);
#endif
    QTimer response;
    QObject::connect(&response,&QTimer::timeout,&host,[&] {
        auto* modal = QApplication::activeModalWidget();
        auto* question = qobject_cast<QMessageBox*>(modal);
        if (!choice && question && question->text() == "Autocreate configuration folder?") {
            choice = true;
            question->button(cancel ? QMessageBox::No : QMessageBox::Yes)->click();
        } else if (choice && cancel) {
            auto* dialog = qobject_cast<QFileDialog*>(modal);
            if (!dialog || !dialog->testOption(QFileDialog::ShowDirsOnly)) return;
            declined = true;
            dialog->reject();
        }
    });
    response.start(10);
    trigger(host, "actionCreateSimple");
    check(choice && declined == cancel, "unexpected create dialog");
}

inline void append(const QString& path);
inline void load(Host& host, const QString& path, const QString& change = {}) {
    bool picked = false;
    QTimer::singleShot(0, &host, [&] {
        auto* dialog = qobject_cast<QFileDialog*>(QApplication::activeModalWidget());
        if (!dialog || dialog->fileMode() != QFileDialog::ExistingFile) return;
        picked = true;
        if (path.isEmpty()) dialog->reject();
        else {
            if (!change.isEmpty()) append(change);
            dialog->selectFile(path);
            QMetaObject::invokeMethod(dialog, "accept", Qt::DirectConnection);
        }
    });
    trigger(host, "actionLoadConfig");
    check(picked, "expected file picker");
}

inline void append(const QString& path) {
    QFile f(path);
    check(f.open(QIODevice::Append) && f.write("\n",1) == 1 && f.flush(), "change bytes");
}

inline QJsonArray run(Host& host, Practice& practice, const QString& mode) {
    auto& app = *host.engineApplication();
    check(!app.GetProjectOpenFlag() && practice.courseEvidence().isEmpty(), "nonempty initial state");
    create(host, false);
    check(app.GetProjectOpenFlag() && practice.courseEvidence().isEmpty(), "creation alone");
    const auto file = QString::fromLocal8Bit((app.GetProjectPath()+app.GetProjectFileName()).c_str());
    const QDir folder = QFileInfo(file).dir();
    const auto opening = RDK::ProjectRevision::opening();
    assemble(host,mode);
    check(opening == RDK::ProjectRevision::opening(), "clock update switched opening");
    check(practice.courseEvidence().isEmpty(), "construction alone");
    if (mode == "pass") {
        trigger(host,"actionReset");
        bool entered = false;
        QTimer::singleShot(0, &host, [&] {
            auto* steps = qobject_cast<QInputDialog*>(QApplication::activeModalWidget());
            if (!steps || steps->inputMode() != QInputDialog::TextInput) return;
            entered = true;
            steps->setTextValue("817");
            steps->accept();
        });
        trigger(host,"actionRunNSteps");
        QElapsedTimer timeout;
        timeout.start();
        while (host.calculationScheduled() && timeout.elapsed()<10000) QApplication::processEvents();
        check(entered && !host.calculationScheduled() &&
              std::abs(MModel_GetDoubleTime(0)-.102125)<1.e-12,"817 steps");
        trigger(host,"actionStep");
        check(std::abs(MModel_GetDoubleTime(0)-.102250)<1.e-12,"step 818");
        check(practice.courseEvidence().isEmpty(),"calculation alone");
    }
    if (mode=="automatic") {
        check(app.SaveProject(), "direct save failed");
        host.setProperty("savedProjectSignature",host.projectSignature());
    } else trigger(host, "actionSaveConfig");
    check(!host.hasUnsavedModelChanges() && practice.courseEvidence().isEmpty(), "save alone");
    const auto& channel = app.GetProjectConfig().ChannelsConfig[0];
    const auto params = folder.filePath(QString::fromLocal8Bit(channel.ParametersFileName.c_str()));
    QString target = file;
    QTimer discard;
    bool discarded=false;
    if (mode == "different") {
        QDir copy(folder.filePath("other"));
        check(QDir().mkpath(copy.path()), "create same-name copy");
        for (const auto& name : folder.entryList(QDir::Files))
            check(QFile::copy(folder.filePath(name),copy.filePath(name)), "copy same-name project");
        target = copy.filePath(QFileInfo(file).fileName());
    } else if (mode == "foreign-save") {
        append(params);
        bool warning = false;
        QTimer::singleShot(0,&host,[&] {
            auto* modal = qobject_cast<QDialog*>(QApplication::activeModalWidget());
            if (!modal || modal->objectName() != "designerSaveWarning") return;
            auto* buttons = modal->findChild<QDialogButtonBox*>();
            if (!buttons || !buttons->button(QDialogButtonBox::Ok)) return;
            warning = true;
            buttons->button(QDialogButtonBox::Ok)->click();
        });
        trigger(host, "actionSaveConfig");
        check(warning && practice.courseEvidence().isEmpty(), "failed save");
        // Even after the other writer restores identical bytes the failed
        // Save action must not inherit the earlier successful one.
        check(QFile::resize(params,QFileInfo(params).size()-1), "restore test file");
        QObject::connect(&discard,&QTimer::timeout,&host,[&] {
            auto* dialog = qobject_cast<QDialog*>(QApplication::activeModalWidget());
            if (!dialog || dialog->objectName() != "designerSaveQuestion") return;
            auto* buttons = dialog->findChild<QDialogButtonBox*>();
            if (!buttons || !buttons->button(QDialogButtonBox::Discard)) return;
            discarded=true;
            buttons->button(QDialogButtonBox::Discard)->click();
        });
        discard.start(10);
    } else if (mode == "cancel-create") create(host,true);
    else if (mode == "cancel-load") load(host,{});
    else if (mode == "bad-load") {
        const auto bad = folder.filePath("bad.ini");
        append(bad);
        load(host,bad);
        check(opening == RDK::ProjectRevision::opening(), "bad file displaced the project");
    } else if (mode == "external") {
        check(host.openProjectFromGui(file), "external open");
        check(practice.courseEvidence().isEmpty(), "external load mistaken for menu action");
    } else if (mode == "changed") append(params);

    load(host,target,mode=="late" ? params : QString());
    if (mode=="foreign-save") check(discarded, "failed save had no explicit discard");
    check(app.GetProjectOpenFlag() && opening != RDK::ProjectRevision::opening(), "not reopened");
    check(QFileInfo(target) == QFileInfo(QString::fromLocal8Bit((app.GetProjectPath()+app.GetProjectFileName()).c_str())),
          "unexpected project");
    const auto rows = practice.courseEvidence();
    if (mode == "post-file") {
        check(rows.size()==1,"missing pre-change record");
        append(params);
        check(practice.courseEvidence().isEmpty(),"edited disk file still advertised");
        return {};
    }
    if (mode != "pass") {
        check(rows.isEmpty(), "false acceptance");
        return {};
    }
    check(rows.size()==1 && rows==practice.courseEvidence(), "expected one stable row");
    host.hide();
    check(practice.courseEvidence().isEmpty(),"hidden project");
    host.show();
    QApplication::processEvents();
    check(practice.courseEvidence()==rows,"changed row after showing window");
    const auto row = rows.at(0).toObject();
    check(row.size()==7 && row["topic"]=="03" && row["skill"]=="desktop" && row["interface"]=="window" &&
          row["action"]=="reopen-diagram" && row["runKey"].toString().size()==64 &&
          row["proofKey"].toString().size()==64 && row["runKey"]!=row["proofKey"] &&
          row["completedAt"].toDouble()>0, "proof contract");
    {
        const auto model = RDK::GetModelLock<RDK::UNet>(0);
        set(model->GetComponentL("CSNM",true),"Gain",.9);
    }
    check(practice.courseEvidence().isEmpty(), "changed model still advertised");
    return rows;
}
} // namespace designer_practice
