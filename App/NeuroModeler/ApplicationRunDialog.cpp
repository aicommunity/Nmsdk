#include "ApplicationRunDialog.h"

#include "ApplicationFiles.h"
#include "DesignerExperiment.h"
#include "ScenarioLauncher.h"
#include "UGEngineControlWidget.h"
#include "UGuiShellController.h"
#include "../ResearchPortal/CanonicalFig5.h"
#include "../ResearchPortal/DesignerSource.h"

#include <QDesktopServices>
#include <QDialogButtonBox>
#include <QScopedValueRollback>
#include <QUrl>

namespace NMSDK::portal {
namespace {
using scenarios::local;
using Phase=DesignerExperiment::Phase;

QString uuid() { return QUuid::createUuid().toString(QUuid::WithoutBraces); }
QString actor(bool window) { return window ? QStringLiteral("window") : QStringLiteral("browser"); }
QString actorLabel(const QJsonValue& value)
{
    return value=="window" ? local("Проектировщик","Designer") : local("браузер","browser");
}

QJsonObject failed(const QString& code) { return {{"ok",false},{"error",code}}; }

QByteArray owned(const char* xml)
{
    if (!xml) return {};
    const auto release=[](const char* text) { MEngine_FreeBufString(0,text); };
    const std::unique_ptr<const char,decltype(release)> held(xml,release);
    return QByteArray(xml);
}

QString stateLabel(const QString& phase)
{
    if (phase=="paused") return local("На паузе","Paused");
    if (phase=="running") return local("Выполняется","Running");
    if (phase=="completed") return local("Завершён","Completed");
    if (phase=="cancelled") return local("Отменён","Cancelled");
    if (phase=="failed") return local("Ошибка","Failed");
    return local("Ожидает запуска","Ready to start");
}

bool confirm(QWidget* owner,const QString& title,const QString& prompt,const QString& action)
{
    QDialog panel(owner);
    panel.setObjectName("nmApplicationConfirm");
    panel.setWindowTitle(title);
    panel.setWindowFlag(Qt::WindowContextHelpButtonHint,false);
    auto* layout=new QVBoxLayout(&panel);
    layout->setContentsMargins(18,16,18,16);
    layout->setSpacing(18);
    auto* message=new QLabel(&panel);
    message->setTextFormat(Qt::PlainText);
    message->setWordWrap(true);
    message->setMinimumWidth(390);
    message->setText(prompt);
    layout->addWidget(message);
    auto* controls=new QDialogButtonBox(&panel);
    auto* yes=controls->addButton(action,QDialogButtonBox::AcceptRole);
    yes->setObjectName("nmConfirmYes");
    yes->setAutoDefault(false);
    auto* back=controls->addButton(local("Вернуться","Go back"),QDialogButtonBox::RejectRole);
    back->setObjectName("nmConfirmBack");
    back->setDefault(true);
    back->setFocus();
    layout->addWidget(controls);
    QObject::connect(controls,&QDialogButtonBox::accepted,&panel,&QDialog::accept);
    QObject::connect(controls,&QDialogButtonBox::rejected,&panel,&QDialog::reject);
    return panel.exec()==QDialog::Accepted;
}

QString amplitude(const QJsonValue& value)
{
    return QString::number(value.toDouble(),'g',17);
}
} // namespace

ApplicationRunDialog::ApplicationRunDialog(UGEngineControlWidget& host,Command command)
    : QDialog(&host),host_(host),command_(std::move(command))
{
    setObjectName("nmApplicationDialog");
    setWindowTitle(local("Расчёт в Проектировщике · Fig5","Run in Designer · Fig5"));
    setWindowFlags(windowFlags() | Qt::WindowMinimizeButtonHint);
    setWindowFlag(Qt::WindowContextHelpButtonHint,false);
    auto* layout=new QVBoxLayout(this);
    layout->setContentsMargins(20,18,20,16);
    layout->setSpacing(10);
    auto label=[&](const char* name) {
        auto* field=new QLabel(this);
        field->setObjectName(name);
        field->setTextFormat(Qt::PlainText);
        field->setWordWrap(true);
        field->setTextInteractionFlags(Qt::TextSelectableByMouse|Qt::TextSelectableByKeyboard);
        layout->addWidget(field);
        return field;
    };
    project_=label("nmApplicationProject");
    auto font=project_->font();
    font.setBold(true);
    project_->setFont(font);
    condition_=label("nmApplicationConditions");
    state_=label("nmApplicationState");
    state_->setFont(font);
    progress_=new QProgressBar(this);
    progress_->setObjectName("nmApplicationProgress");
    progress_->setRange(0,int(DesignerExperiment::target));
    progress_->setAccessibleName(local("Выполнено тактов","Completed steps"));
    layout->addWidget(progress_);
    origin_=label("nmApplicationOrigin");
    path_=label("nmApplicationPath");
    path_->setMinimumWidth(0);
    path_->setSizePolicy(QSizePolicy::Ignored,QSizePolicy::Preferred);
    note_=label("nmApplicationNote");
    auto* controls=new QHBoxLayout;
    auto* links=new QHBoxLayout;
    const auto add=[&](QHBoxLayout* row,const char* name,const QString& text) {
        auto* b=new QPushButton(text,this);
        b->setObjectName(name);
        b->setAutoDefault(false);
        b->setMinimumWidth(b->fontMetrics().horizontalAdvance(text)+28);
        row->addWidget(b);
        return b;
    };
    start_=add(controls,"nmApplicationStart",local("Подготовить расчёт…","Prepare run…"));
    resume_=add(controls,"nmApplicationResume",local("Продолжить","Resume"));
    pause_=add(controls,"nmApplicationPause",local("Пауза","Pause"));
    cancel_=add(controls,"nmApplicationCancel",local("Отменить…","Cancel run…"));
    controls->addStretch();
    refresh_=add(controls,"nmApplicationRefresh",local("Обновить","Refresh"));
    folder_=add(links,"nmApplicationFolder",local("Открыть папку результата","Open result folder"));
    links->addStretch();
    exit_=add(links,"nmApplicationExit",local("Выйти из NeuroModeler…","Exit NeuroModeler…"));
    auto* close=add(links,"nmApplicationClose",local("Закрыть","Close"));
    connect(close,&QPushButton::clicked,this,&ApplicationRunDialog::reject);
    layout->addLayout(controls);
    layout->addLayout(links);
    connect(start_,&QPushButton::clicked,this,&ApplicationRunDialog::start);
    connect(refresh_,&QPushButton::clicked,this,&ApplicationRunDialog::refresh);
    connect(resume_,&QPushButton::clicked,this,[this]{send("applicationResume");});
    connect(pause_,&QPushButton::clicked,this,[this]{send("applicationPause");});
    connect(cancel_,&QPushButton::clicked,this,[this]{send("applicationCancel");});
    connect(folder_,&QPushButton::clicked,this,[this]{
        if (files_ && !active()) QDesktopServices::openUrl(QUrl::fromLocalFile(files_->directory()));
    });
    connect(exit_,&QPushButton::clicked,this,[this]{
        if (auto* shell=host_.shellController()) shell->requestApplicationExit();
    });
    batch_.setSingleShot(true);
    connect(&batch_,&QTimer::timeout,this,&ApplicationRunDialog::advance);
    if (auto* menu=host.findChild<QMenu*>("menuCalculate")) {
        auto* action=menu->addAction(local("Расчёт в Проектировщике · Fig5…","Run in Designer · Fig5…"));
        action->setObjectName("nmApplicationRun");
        connect(action,&QAction::triggered,this,&ApplicationRunDialog::showPanel);
    }
    setMinimumWidth(550);
    resize(550,340);
}

ApplicationRunDialog::~ApplicationRunDialog() = default;

bool ApplicationRunDialog::active() const
{
    return engine_ && (engine_->phase()==Phase::Running || engine_->phase()==Phase::Paused);
}

QJsonObject ApplicationRunDialog::status() const
{
    return {{"ok",true},{"run",run_.isEmpty()?QJsonValue(QJsonValue::Null):QJsonValue(run_)}};
}

QJsonObject ApplicationRunDialog::accepted() const
{
    return {{"ok",true},{"run",run_},{"replayed",false}};
}

void ApplicationRunDialog::recordAction(const QString& command,bool window)
{
    run_["actor"]=actor(window);
    run_["command"]=command;
    run_["control"]=uuid();
}

QJsonObject ApplicationRunDialog::begin(const QJsonObject& source,const QString& label,bool window)
{
    if (active() || busy()) return failed("calculation_active");
    QScopedValueRollback<bool> lock(changing_,true);
    QString reason;
    const FixedFig5Stimulus input{source.value("amplitude").toDouble()};
    if (!designer::validSource(source) || !canonicalFig5(input,reason)) return failed("unsupported_model");

    const auto model=owned(MModel_SaveComponent(0,""));
    const auto parameters=owned(MModel_SaveComponentParameters(0,""));
    auto files=std::make_unique<ApplicationFiles>(model,parameters);
    const auto path=QString::fromLocal8Bit(host_.engineApplication()->GetProjectPath().c_str());
    // Reserve the run and its immutable inputs before touching transient state.
    if (!files->begin(source,window?Interface::Window:Interface::Browser,path,reason)) {
        qWarning() << "Cannot reserve Designer result" << reason;
        return failed("storage_failed");
    }
    engine_=std::make_unique<DesignerExperiment>();
    files_=std::move(files);
    runLabel_=label;
    review_={};
    run_={{"source",source},{"runId",files_->runId()},{"phase","paused"},{"ticks",0},
          {"initiatedBy",actor(window)},{"error",""},{"artifactSha256",""}};
    recordAction(source.value("command").toString(),window);
    if (!engine_->prepare(host_,input,source.value("modelSha256").toString())) {
        publish();
        return failed(run_.value("error").toString());
    }
    setGuarded(true);
    render();
    showNormal();
    raise();
    return accepted();
}

QJsonObject ApplicationRunDialog::control(const QJsonObject& request,bool window)
{
    if (busy() || closing_) return failed("editor_busy");
    const auto source=run_.value("source").toObject();
    for (const auto* key:{"id","pid","project","revision","channel"})
        if (request.value(key)!=source.value(key)) return failed("run_changed");
    if (request.value("runId")!=run_.value("runId") || request.value("control")!=run_.value("control"))
        return failed("run_changed");
    const auto action=request.value("action");
    if (!active() || (action=="applicationResume" && engine_->phase()!=Phase::Paused) ||
        (action=="applicationPause" && engine_->phase()!=Phase::Running))
        return failed("invalid_transition");
    QScopedValueRollback<bool> lock(changing_,true);
    batch_.stop();
    const bool success=action=="applicationResume"?engine_->resume():
                       action=="applicationPause"?engine_->pause():engine_->cancel();
    recordAction(request.value("command").toString(),window);
    if (!active()) publish();
    else {
        run_["phase"]=engine_->phase()==Phase::Running?"running":"paused";
        render();
        schedule();
    }
    if (!success || run_.value("phase")=="failed") return failed(run_.value("error").toString());
    return accepted();
}

void ApplicationRunDialog::schedule()
{
    if (!closing_ && !confirming_ && active() && engine_->phase()==Phase::Running)
        batch_.start(0);
}

void ApplicationRunDialog::advance()
{
    if (busy() || closing_ || !active() || engine_->phase()!=Phase::Running) return;
    QScopedValueRollback<bool> lock(changing_,true);
    // Single-shot batches leave the event loop free for the native window,
    // a pending pause or cancel and the next IPC request.
    const bool advanced=engine_->advance();
    run_["ticks"]=int(engine_->ticks());
    if (!active()) {
        run_["control"]=uuid();
        publish();
        return;
    }
    if (!advanced) {
        engine_->cancel();
        publish();
        return;
    }
    setProperty("run",QVariant::fromValue(run_));
    progress_->setValue(int(engine_->ticks()));
    schedule();
}

void ApplicationRunDialog::publish()
{
    batch_.stop();
    const auto phase=engine_->phase();
    const auto outcome=phase==Phase::Completed?Outcome::Completed:
                       phase==Phase::Cancelled?Outcome::Cancelled:Outcome::Failed;
    QString error;
    const auto diagnostic=outcome==Outcome::Failed?QStringLiteral("calculation_failed"):QString();
    run_["ticks"]=int(engine_->ticks());
    run_["phase"]=outcome==Outcome::Completed?"completed":outcome==Outcome::Cancelled?"cancelled":"failed";
    run_["error"]=diagnostic;
    if (outcome==Outcome::Failed) qWarning() << "Designer calculation failed" << engine_->error();
    if (!files_->finish(outcome,engine_->trace(),diagnostic,error)) {
        qWarning() << "Cannot verify Designer result" << error;
        run_["phase"]="failed";
        run_["error"]="storage_failed";
    } else run_["artifactSha256"]=files_->artifactSha256();
    setGuarded(false);
    render();
}

void ApplicationRunDialog::showPanel()
{
    if (!active()) refresh();
    showNormal();
    raise();
    activateWindow();
}

void ApplicationRunDialog::refresh()
{
    if (busy() || active()) return;
    review_={};
    const auto response=command_({{"action","inspect"}});
    const auto channels=response.value("channels").toArray();
    const auto row=channels.isEmpty()?QJsonObject():channels.first().toObject();
    const auto value=row.value("amplitude");
    if (response.value("ok")==true && channels.size()==1 && value.isDouble() &&
        value.toDouble()>=0 && value.toDouble()<=1) {
        review_={{"project",response.value("project")},{"revision",response.value("revision")},
                 {"channel",row.value("channel")},{"amplitude",value}};
        reviewLabel_=response.value("label").toString();
    }
    render();
    if (review_.isEmpty()) report(response.value("error").toString("unsupported_model"));
}

void ApplicationRunDialog::render()
{
    setProperty("run",QVariant::fromValue(run_));
    const bool running=active();
    const bool reviewed=!review_.isEmpty();
    const auto source=reviewed?review_:run_.value("source").toObject();
    const auto label=reviewed?reviewLabel_:runLabel_;
    const auto phase=run_.value("phase").toString();
    const auto pid=QString::number(QCoreApplication::applicationPid());
    project_->setText(local("%1  ·  Канал 0  ·  Процесс %2","%1  ·  Channel 0  ·  Process %2")
                       .arg(label.isEmpty()?QStringLiteral("Fig5"):label,pid));
    condition_->setText(source.isEmpty()?QString():local("Амплитуда %1   ·   8 000 Гц   ·   400 мс\nРедакция %2",
        "Amplitude %1   ·   8,000 Hz   ·   400 ms\nRevision %2")
        .arg(amplitude(source.value("amplitude")),source.value("revision").toString()));
    state_->setText(run_.isEmpty()?stateLabel({}):
        local("%1  ·  Расчёт №%2","%1  ·  Run %2").arg(stateLabel(phase),run_.value("runId").toString()));
    progress_->setFormat(local("%v из %m тактов","%v of %m steps"));
    progress_->setValue(run_.value("ticks").toInt());
    progress_->setVisible(!run_.isEmpty());
    const auto last=run_.value("source").toObject();
    origin_->setVisible(!run_.isEmpty());
    origin_->setText(local("Запуск — %1. Последняя команда — %2.","Started from %1. Last command from %2.")
        .arg(actorLabel(run_.value("initiatedBy")),actorLabel(run_.value("actor"))) +
        (!reviewed || run_.isEmpty()?QString():local("\nПредыдущий расчёт · %1 · амплитуда %2 · редакция %3",
            "\nPrevious run · %1 · amplitude %2 · revision %3")
            .arg(runLabel_,amplitude(last.value("amplitude")),last.value("revision").toString())));
    path_->setVisible(!running && files_);
    if (files_) {
        const auto hash=run_.value("artifactSha256").toString();
        path_->setToolTip(QDir::toNativeSeparators(files_->directory()));
        path_->setText(path_->toolTip()+
                       (hash.isEmpty()?QString():"\nSHA-256 "+hash.left(32)+"\n"+hash.mid(32)));
    }
    folder_->setVisible(!running && files_);
    start_->setVisible(!running);
    start_->setEnabled(reviewed);
    refresh_->setVisible(!running);
    pause_->setVisible(running);
    resume_->setVisible(running);
    cancel_->setVisible(running);
    pause_->setEnabled(phase=="running");
    resume_->setEnabled(phase=="paused");
    exit_->setVisible(running);
    report(run_.value("error").toString());
}

void ApplicationRunDialog::report(const QString& error)
{
    setProperty("errorCode",error);
    QString text;
    if (error=="storage_failed") text=local("Запись не подтверждена. Проверьте доступ к папке результатов и свободное место.",
        "Result not verified. Check access to the result folder and available space.");
    else if (error=="calculation_failed") text=local("Ошибка расчёта. Проверьте журнал и квитанцию.",
        "Calculation failed. Check the log and receipt.");
    else if (error=="unsupported_model" || error=="invalid_amplitude")
        text=local("Откройте одноканальный Fig5. Можно менять только амплитуду генератора в пределах от 0 до 1.",
                   "Open single-channel Fig5. Only generator amplitude may change, within 0 to 1.");
    else if (error=="editor_busy" || error=="calculation_active")
        text=local("Завершите ввод или остановите текущий расчёт, затем обновите данные.",
                   "Finish editing or stop the current calculation, then refresh.");
    else if (!error.isEmpty()) text=local("Команда отклонена. Обновите данные и проверьте проект, редакцию и номер расчёта.",
        "Command rejected. Refresh and check the project, revision and run ID.");
    else if (active()) text=local("Расчёт выполняется в этом процессе. До его завершения проект защищён от изменений. Закрытие браузера расчёт не прерывает.",
        "This process owns the run. Editing is locked until the run ends. Closing the browser will not interrupt it.");
    else if (!review_.isEmpty()) text=local("После подтверждения модель сбросится. Расчёт начнётся на паузе. Для независимого запуска выберите «Фоновые расчёты…» в меню Calculate.",
        "Confirmation resets the model and prepares a paused run. For independent execution choose Calculate → Background runs…");
    else if (!run_.isEmpty()) text=local("Квитанция и запись проверены. Для нового расчёта обновите данные проекта.",
        "The receipt and trace have been verified. Refresh the project before another run.");
    note_->setText(text);
    // Word-wrapped labels compete with the action rows when the receipt
    // replaces the running state. Reserve all lines at the minimum width.
    const int available=minimumWidth()-layout()->contentsMargins().left()-layout()->contentsMargins().right();
    for (auto* field:{project_,condition_,state_,origin_,path_,note_}) {
        if (!field->isHidden()) field->setMinimumHeight(field->heightForWidth(available));
    }
    layout()->activate();
}

void ApplicationRunDialog::start()
{
    if (active() || busy() || review_.isEmpty()) return;
    auto request=review_;
    // Keep the reviewed revision through the nested confirmation event loop.
    {
        QScopedValueRollback<bool> lock(confirming_,true);
        if (!confirm(this,local("Сброс модели","Reset the model"),
            local("Начать расчёт Fig5 с амплитудой %1 в этом окне?\n\nТекущее динамическое состояние и графики будут сброшены. Параметры, несохранённые правки и файлы проекта сохранятся.",
                  "Prepare Fig5 with amplitude %1 in this window?\n\nThis resets the current dynamic state and charts. Parameters, unsaved edits and project files will be retained.")
                .arg(amplitude(request.value("amplitude"))),
            local("Сбросить и подготовить","Reset and prepare"))) return;
    }
    request["action"]="applicationStart";
    request["command"]=uuid();
    request["reset"]=true;
    const auto reply=command_(request);
    if (reply.value("ok")!=true) {
        refresh();
        report(reply.value("error").toString("unavailable"));
    }
}

void ApplicationRunDialog::send(const QString& action)
{
    if (!active() || busy()) return;
    const auto source=run_.value("source").toObject();
    const QJsonObject request{{"action",action},{"runId",run_.value("runId")},{"control",run_.value("control")},
        {"project",source.value("project")},{"revision",source.value("revision")},
        {"channel",source.value("channel")},{"command",uuid()}};
    if (action=="applicationCancel") {
        batch_.stop();
        bool agreed;
        {
            QScopedValueRollback<bool> lock(confirming_,true);
            agreed=confirm(this,local("Отмена расчёта","Cancel run"),
                local("Остановить расчёт №%1 и сохранить выполненные такты?","Stop run %1 and save the recorded steps?")
                    .arg(run_.value("runId").toString()),local("Остановить расчёт","Stop run"));
        }
        if (!agreed) { schedule(); return; }
    }
    const auto reply=command_(request);
    if (reply.value("ok")!=true) {
        report(reply.value("error").toString("unavailable"));
        schedule();
    }
}

void ApplicationRunDialog::setGuarded(bool guarded)
{
    // A non-blocking application-modal dialog keeps the native editor,
    // auxiliary control strip and channel shortcuts from starting another run.
    // Qt applies a modality change only to a newly shown window.
    const bool visible=isVisible();
    if (visible) hide();
    setWindowModality(guarded?Qt::ApplicationModal:Qt::NonModal);
    if (guarded) qApp->installEventFilter(this);
    else qApp->removeEventFilter(this);
    if (visible && !closing_) show();
}

bool ApplicationRunDialog::eventFilter(QObject* object,QEvent* event)
{
    if (object==qApp && event->type()==QEvent::Quit && active()) {
        event->ignore();
        if (!busy()) QTimer::singleShot(0,this,[this]{
            if (active() && !busy() && host_.shellController()) host_.shellController()->requestApplicationExit();
        });
        return true;
    }
    return QDialog::eventFilter(object,event);
}

void ApplicationRunDialog::reject()
{
    if (busy()) return;
    if (active()) { send("applicationCancel"); return; }
    QDialog::reject();
}

void ApplicationRunDialog::closeEvent(QCloseEvent* event)
{
    if (active() || busy()) {
        event->ignore();
        reject();
        return;
    }
    QDialog::closeEvent(event);
}

bool ApplicationRunDialog::confirmExit(const std::function<bool()>& review)
{
    if (busy()) return false;
    if (!active()) return review();
    batch_.stop();
    bool agreed;
    {
        QScopedValueRollback<bool> lock(confirming_,true);
        agreed=confirm(this,local("Выход из NeuroModeler","Exit NeuroModeler"),
            local("При выходе расчёт №%1 в проекте %2 будет остановлен. Выполнено тактов — %3 из 3200. Сохранить выполненную часть и выйти?",
                  "Exiting stops run %1 in project %2. %3 of 3200 steps recorded. Save this part and exit?")
                .arg(run_.value("runId").toString(),runLabel_,QString::number(engine_->ticks())),
                local("Сохранить и выйти","Save and exit")) && review();
    }
    if (!agreed) { schedule(); return false; }
    shutdown();
    if (run_.value("error")=="storage_failed") {
        if (!isVisible()) show();
        return false;
    }
    return !active();
}

void ApplicationRunDialog::shutdown()
{
    batch_.stop();
    if (!active()) return;
    QScopedValueRollback<bool> lock(closing_,true);
    recordAction(uuid(),true);
    engine_->cancel();
    publish();
}

} // namespace NMSDK::portal
