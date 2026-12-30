#include "ApplicationRunDialog.h"

#include "ApplicationFiles.h"
#include "RunContextHelp.h"
#include "DesignerExperiment.h"
#include "ScenarioLauncher.h"
#include "UGEngineControlWidget.h"
#include "UGuiShellController.h"
#include "../ResearchPortal/CanonicalFig5.h"
#include "../ResearchPortal/DesignerSource.h"

#include <QCheckBox>
#include <QClipboard>
#include <QGuiApplication>
#include <QJsonDocument>
#include <QComboBox>
#include <QDesktopServices>
#include <QDialogButtonBox>
#include <QJsonArray>
#include <QLineEdit>
#include <QScopedValueRollback>
#include <QSignalBlocker>
#include <QUrl>
#include <cmath>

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
    run_help::topic("confirm",{&panel,yes,back});
    run_help::install(panel);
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
    interactive_=new QCheckBox(local("Менять амплитуду по тактам","Schedule amplitude changes by tick"),this);
    interactive_->setObjectName("nmApplicationInteractive");
    layout->addWidget(interactive_);

    stimulus_=new QWidget(this);
    stimulus_->setObjectName("nmApplicationStimulus");
    auto* panel=new QVBoxLayout(stimulus_);
    panel->setContentsMargins(0,0,0,0);
    panel->setSpacing(6);
    auto* counts=new QHBoxLayout;
    scheduled_=new QLabel(stimulus_);
    scheduled_->setObjectName("nmApplicationScheduled");
    applied_=new QLabel(stimulus_);
    applied_->setObjectName("nmApplicationApplied");
    counts->addWidget(scheduled_);
    counts->addStretch();
    counts->addWidget(applied_);
    panel->addLayout(counts);
    changes_=new QComboBox(stimulus_);
    changes_->setObjectName("nmApplicationChanges");
    changes_->setAccessibleName(local("Команды в порядке приёма","Commands in submission order"));
    changes_->setSizePolicy(QSizePolicy::Ignored,QSizePolicy::Fixed);
    changes_->setMaxVisibleItems(8);
    connect(changes_,QOverload<int>::of(&QComboBox::currentIndexChanged),this,[this](int index){
        changes_->setToolTip(changes_->itemData(index,Qt::ToolTipRole).toString());
    });
    panel->addWidget(changes_);
    unconfirmed_=new QLabel(stimulus_);
    unconfirmed_->setObjectName("nmApplicationUnconfirmed");
    panel->addWidget(unconfirmed_);
    inputs_=new QWidget(stimulus_);
    auto* fields=new QHBoxLayout(inputs_);
    fields->setContentsMargins(0,0,0,0);
    const auto editor=[&](const char* name,const QString& title,int stretch) {
        auto* caption=new QLabel(title,inputs_);
        auto* field=new QLineEdit(inputs_);
        field->setObjectName(name);
        field->setAccessibleName(title);
        caption->setBuddy(field);
        fields->addWidget(caption);
        fields->addWidget(field,stretch);
        connect(field,&QLineEdit::textChanged,this,&ApplicationRunDialog::editStimulus);
        return field;
    };
    tick_=editor("nmApplicationTick",local("Такт","Tick"),1);
    tick_->setMinimumWidth(tick_->fontMetrics().horizontalAdvance("3198…3199")+16);
    amplitude_=editor("nmApplicationAmplitude",local("Амплитуда","Amplitude"),2);
    amplitude_->setPlaceholderText(local("от 0 до 1","0 to 1"));
    stimulate_=new QPushButton(local("Запланировать","Schedule"),inputs_);
    stimulate_->setObjectName("nmApplicationStimulate");
    reviewDraft_=new QPushButton(local("Сверить ввод","Review input"),inputs_);
    reviewDraft_->setObjectName("nmApplicationReview");
    for (auto* button:{stimulate_,reviewDraft_}) {
        button->setAutoDefault(false);
        fields->addWidget(button);
    }
    panel->addWidget(inputs_);
    layout->addWidget(stimulus_);
    connect(stimulate_,&QPushButton::clicked,this,[this]{send("applicationStimulate");});
    connect(reviewDraft_,&QPushButton::clicked,this,[this] {
        draftControl_=run_.value("control").toString();
        editStimulus();
        report({});
    });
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
        row->addWidget(b);
        return b;
    };
    start_=add(controls,"nmApplicationStart",local("Подготовить расчёт…","Prepare run…"));
    replay_=add(controls,"nmApplicationReplay",local("Повторить расчёт…","Replay run…"));
    resume_=add(controls,"nmApplicationResume",local("Продолжить","Resume"));
    pause_=add(controls,"nmApplicationPause",local("Пауза","Pause"));
    cancel_=add(controls,"nmApplicationCancel",local("Отменить…","Cancel run…"));
    controls_=controls;
    links_=links;
    controls->addStretch();
    refresh_=add(controls,"nmApplicationRefresh",local("Обновить","Refresh"));
    folder_=add(links,"nmApplicationFolder",local("Папка результата","Result folder"));
    copyReference_=add(links,"nmApplicationReference",local("Копировать ссылку","Copy reference"));
    copyReference_->setToolTip(local("Номер первичного расчёта и SHA-256 квитанции в формате JSON",
                                    "Original run ID and receipt SHA-256 as JSON"));
    connect(copyReference_,&QPushButton::clicked,this,[this]{
        if (run_.value("phase")!="completed" || run_.contains("replayOf")) return;
        const QJsonObject reference{{"replayOf",run_.value("runId")},
                                    {"originalReceiptSha256",run_.value("receiptSha256")}};
        if (auto* clipboard=QGuiApplication::clipboard())
            clipboard->setText(QString::fromUtf8(QJsonDocument(reference).toJson(QJsonDocument::Compact)));
    });
    links->addStretch();
    exit_=add(links,"nmApplicationExit",local("Выйти из NeuroModeler…","Exit NeuroModeler…"));
    auto* close=add(links,"nmApplicationClose",local("Закрыть","Close"));
    connect(close,&QPushButton::clicked,this,&ApplicationRunDialog::reject);
    layout->addLayout(controls);
    layout->addLayout(links);
    connect(start_,&QPushButton::clicked,this,[this]{start(false);});
    connect(replay_,&QPushButton::clicked,this,[this]{start(true);});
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
    run_help::topic("application",{this,project_,condition_,refresh_,interactive_,start_});
    run_help::topic("application-control",{progress_,origin_,state_,resume_,pause_,close});
    run_help::topic("confirm",{cancel_,exit_});
    run_help::topic("application-result",{path_,note_,folder_,copyReference_});
    run_help::topic("application-replay",{replay_});
    run_help::topic("schedule",{stimulus_,scheduled_,applied_,changes_,unconfirmed_,tick_,
                                amplitude_,stimulate_,reviewDraft_});
    auto* manual=run_help::install(*this);
    if (auto* menu=host.findChild<QMenu*>("menuCalculate")) {
        auto* action=menu->addAction(local("Расчёт в Проектировщике · Fig5…","Run in Designer · Fig5…"));
        action->setObjectName("nmApplicationRun");
        run_help::topic("application",{action});
        new run_help::MenuHelp(*menu,host,*manual);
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
    // The reply cache is bounded. An accepted UUID must still be spent
    // after eviction, even if a client supplies a fresh control token.
    commands_.insert(command);
    run_["actor"]=actor(window);
    run_["command"]=command;
    run_["control"]=uuid();
}

QJsonObject ApplicationRunDialog::begin(const QJsonObject& source,const QString& label,bool window,bool interactive,
                                        const QString& replayOf,const QString& originalReceipt)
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
    const auto mode=interactive?ExperimentMode::Interactive:ExperimentMode::Fixed;
    const auto sender=window?Interface::Window:Interface::Browser;
    const bool replay=!replayOf.isEmpty();
    if (replay) {
        ExperimentRecord original;
        QString digest;
        if (!ApplicationFiles::inspectOriginal(replayOf,original,digest,reason)) {
            qWarning() << "Cannot verify primary Designer run" << reason;
            return failed("replay_unavailable");
        }
        const auto& prior=original.initial.source;
        if (digest!=originalReceipt || original.run.mode!=mode ||
            prior.value("modelSha256")!=source.value("modelSha256") ||
            prior.value("amplitude").toDouble()!=input.amplitude)
            return failed("replay_changed");
        if (!files->beginReplay(replayOf,digest,source.value("id").toString(),sender,path,reason,
                                source.value("command").toString())) {
            qWarning() << "Cannot reserve Designer replay" << reason;
            return failed(reason=="command_conflict"?"command_conflict":"replay_unavailable");
        }
    } else if (!files->begin(source,sender,path,reason,mode)) {
        qWarning() << "Cannot reserve Designer result" << reason;
        return failed("storage_failed");
    }
    engine_=std::make_unique<DesignerExperiment>();
    files_=std::move(files);
    runLabel_=label;
    review_={};
    commands_.clear();
    clearStimulus();
    interactive_->setChecked(false);
    run_={{"source",source},{"runId",files_->runId()},{"phase","paused"},{"ticks",0},
          {"initiatedBy",actor(window)},{"error",""},{"artifactSha256",""}};
    if (interactive) {
        run_["mode"]="interactive";
        run_["stimuli"]=files_->originalStimuli();
        run_["applied"]=0;
        run_["unconfirmed"]=0;
    }
    if (replay) {
        run_["replayOf"]=replayOf;
        run_["originalReceiptSha256"]=originalReceipt;
        run_["comparison"]="pending";
        run_["firstDifference"]="";
        for (const auto& event:files_->originalStimuli())
            commands_.insert(event.toObject().value("command").toString());
    }
    recordAction(source.value("command").toString(),window);
    if (!engine_->prepare(host_,input,source.value("modelSha256").toString(),
                          (interactive || replay)?&files_->initial():nullptr,files_->original())) {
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
    if (!active()) return failed("invalid_transition");
    const auto command=request.value("command").toString();
    if (commands_.contains(command)) return failed("command_conflict");
    QScopedValueRollback<bool> lock(changing_,true);
    if (action=="applicationStimulate") return stimulate(request,window);
    bool success=false;
    if (action=="applicationResume" && engine_->phase()==Phase::Paused) success=engine_->resume();
    else if (action=="applicationPause" && engine_->phase()==Phase::Running) success=engine_->pause();
    else if (action=="applicationCancel") success=engine_->cancel();
    else return failed("invalid_transition");
    batch_.stop();
    recordAction(command,window);
    if (!active()) publish();
    else {
        run_["phase"]=engine_->phase()==Phase::Running?"running":"paused";
        render();
        schedule();
    }
    if (!success || run_.value("phase")=="failed") return failed(run_.value("error").toString());
    return accepted();
}

QJsonObject ApplicationRunDialog::stimulate(const QJsonObject& request,bool window)
{
    if (run_.contains("replayOf")) return failed("replay_read_only");
    if (!run_.contains("stimuli")) return failed("interactive_only");
    if (engine_->phase()!=Phase::Paused) return failed("invalid_transition");
    const int tick=request.value("tick").toInt(-1);
    if (tick<0 || quint64(tick)>=DesignerExperiment::target) return failed("invalid_transition");
    if (quint64(tick)<engine_->ticks()) return failed("schedule_late");
    const double value=request.value("amplitude").toDouble(-1.);
    if (!std::isfinite(value) || value<0. || value>1.) return failed("invalid_amplitude");
    auto list=run_.value("stimuli").toArray();
    if (list.size()>=int(Fig5Journal::capacity)) return failed("schedule_full");
    const auto command=request.value("command").toString();
    const auto& initial=files_->initial();
    const Fig5Command change{Id(list.size()+1),initial.run.runId,initial.channels.front().channelId,
        window?Actor::Window:Actor::Browser,{"PGenerator","Amplitude","1"},quint64(tick),value};
    list.append(QJsonObject{{"command",command},{"actor",actor(window)},{"tick",tick},{"amplitude",value}});
    QString error;
    if (!engine_->schedule(change,error)) {
        // Ordinary refusals leave both the pause and the control token intact.
        // A changed model detected at this boundary closes the session.
        if (active()) return failed(error);
        run_["control"]=uuid();
        publish();
        return failed(run_.value("error").toString());
    }
    // A scheduled command must be recoverable independently of the final
    // output before either client sees a positive acknowledgement.
    const auto* journal=engine_->journal();
    if (!journal || !files_->saveSchedule(*journal,command,error)) {
        qWarning() << "Cannot record Designer schedule" << error;
        engine_->cancel();
        batch_.stop();
        run_["control"]=uuid();
        run_["phase"]="failed";
        run_["error"]="storage_failed";
        setGuarded(false);
        render();
        return failed("storage_failed");
    }
    run_["stimuli"]=list;
    recordAction(command,window);
    if (window) clearStimulus();
    render();
    return accepted();
}

void ApplicationRunDialog::readJournal()
{
    if (!run_.contains("stimuli")) return;
    if (const auto* journal=engine_->journal()) {
        run_["applied"]=int(journal->record().changes.size());
        run_["unconfirmed"]=int(journal->unconfirmed());
    }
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
    const auto prior=run_.value("applied");
    readJournal();
    if (prior!=run_.value("applied")) renderStimuli();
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
    readJournal();
    if (outcome==Outcome::Failed) qWarning() << "Designer calculation failed" << engine_->error();
    const bool replay=run_.contains("replayOf");
    if (replay) run_["comparison"]="unavailable";
    const bool beforeReset=outcome==Outcome::Failed && (replay || run_.contains("stimuli")) &&
                           !engine_->journal() && !engine_->ticks() && engine_->trace().isEmpty() &&
                           (replay || run_.value("stimuli").toArray().isEmpty());
    if (!(beforeReset ? files_->preparationFailed(error)
                      : files_->finish(outcome,engine_->trace(),diagnostic,error,engine_->journal()))) {
        qWarning() << "Cannot verify Designer result" << error;
        run_["phase"]="failed";
        run_["error"]="storage_failed";
    } else {
        run_["artifactSha256"]=files_->artifactSha256();
        if (outcome==Outcome::Completed) {
            run_["receiptSha256"]=files_->receiptSha256();
            if (const auto* result=files_->replayResult()) {
                run_["comparison"]=result->matches?"match":"different";
                if (!result->matches) run_["firstDifference"]=result->firstDifference.message();
            }
        }
    }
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

bool ApplicationRunDialog::stimulusValues(int& tick,double& value) const
{
    const auto text=tick_->text().trimmed();
    if (text.isEmpty() || text.size()>4 || amplitude_->text().size()>32) return false;
    bool integer=false,number=false;
    tick=text.toInt(&integer);
    value=amplitude_->text().trimmed().replace(',', '.').toDouble(&number);
    return integer && QString::number(tick)==text && tick>=run_.value("ticks").toInt() &&
           quint64(tick)<DesignerExperiment::target && number && std::isfinite(value) && value>=0. && value<=1.;
}

void ApplicationRunDialog::clearStimulus()
{
    const QSignalBlocker blockTick(tick_),blockAmplitude(amplitude_);
    tick_->clear();
    amplitude_->clear();
    draftControl_.clear();
}

void ApplicationRunDialog::editStimulus()
{
    const auto token=run_.value("control").toString();
    const bool wasStale=!draftControl_.isEmpty() && draftControl_!=token;
    if (tick_->text().isEmpty() && amplitude_->text().isEmpty()) draftControl_.clear();
    else if (draftControl_.isEmpty()) draftControl_=token;
    // A browser action may have advanced the clock or changed the order
    // of commands at this boundary while the user was typing in Designer.
    const bool stale=!draftControl_.isEmpty() && draftControl_!=token;
    const bool room=run_.value("stimuli").toArray().size()<int(Fig5Journal::capacity);
    const bool paused=run_.value("mode")=="interactive" && run_.value("phase")=="paused" &&
                      !run_.contains("replayOf");
    inputs_->setVisible(paused && room);
    reviewDraft_->setVisible(stale);
    stimulate_->setVisible(!stale);
    int tick=0;
    double value=0.;
    stimulate_->setEnabled(!stale && paused && room && stimulusValues(tick,value));
    if (wasStale && !stale && paused && !busy()) report({});
}

void ApplicationRunDialog::renderStimuli()
{
    const bool interactive=run_.value("mode")=="interactive";
    stimulus_->setVisible(interactive);
    if (!interactive) return;
    const auto list=run_.value("stimuli").toArray();
    const int applied=run_.value("applied").toInt();
    const int uncertain=run_.value("unconfirmed").toInt();
    scheduled_->setProperty("value",int(list.size()));
    applied_->setProperty("value",applied);
    scheduled_->setText(local("Запланировано %1 из 128","Scheduled %1 of 128").arg(list.size()));
    applied_->setText(local("Исполнено %1","Applied %1").arg(applied));
    unconfirmed_->setVisible(uncertain!=0);
    unconfirmed_->setProperty("value",uncertain);
    unconfirmed_->setText(local("Исполнение команды №%1 не подтверждено.",
                                "The effect of command %1 is unconfirmed.").arg(uncertain));
    const auto* journal=engine_->journal();
    const int focus=changes_->count()==list.size()?changes_->currentIndex():int(list.size())-1;
    changes_->clear();
    for (int i=0;i<list.size();++i) {
        // Submission order differs from execution order for future ticks.
        const auto row=list.at(i).toObject();
        const auto delivery=journal?journal->delivery(Id(i+1)):Fig5Delivery::Unknown;
        const auto state=delivery==Fig5Delivery::Applied?local("исполнена","applied"):
                         delivery==Fig5Delivery::Unconfirmed?local("не подтверждена","unconfirmed"):
                         delivery==Fig5Delivery::NotExecuted?local("не исполнена","not applied"):
                         local("ожидает","pending");
        const auto text=local("№%1 · такт %2 · A=%3 · %4 · %5","%1 · tick %2 · A=%3 · %4 · %5")
            .arg(i+1).arg(row.value("tick").toInt())
            .arg(amplitude(row.value("amplitude")),actorLabel(row.value("actor")),state);
        changes_->addItem(text,row.value("command").toString());
        changes_->setItemData(i,text+"\n"+row.value("command").toString(),Qt::ToolTipRole);
    }
    changes_->setCurrentIndex(focus);
    changes_->setToolTip(changes_->currentData(Qt::ToolTipRole).toString());
    changes_->setVisible(!list.isEmpty());
    tick_->setPlaceholderText(QStringLiteral("%1…3199").arg(run_.value("ticks").toInt()));
    editStimulus();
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
    condition_->setText(source.isEmpty()?QString():local("Начальная амплитуда %1   ·   8 000 Гц   ·   400 мс\nРедакция %2",
        "Initial amplitude %1   ·   8,000 Hz   ·   400 ms\nRevision %2")
        .arg(amplitude(source.value("amplitude")),source.value("revision").toString()));
    const auto runTitle=run_.value("mode")=="interactive"
        ? local("%1  ·  Интерактивный расчёт №%2","%1  ·  Interactive run %2")
        : local("%1  ·  Расчёт №%2","%1  ·  Run %2");
    state_->setText(run_.isEmpty()?stateLabel({}):runTitle.arg(stateLabel(phase),run_.value("runId").toString()));
    if (run_.contains("replayOf")) {
        const auto comparison=run_.value("comparison").toString();
        const auto verdict=comparison=="match"?local("Результаты совпали","Results match"):
            comparison=="different"?local("Первое расхождение","First difference")+"\n"+run_.value("firstDifference").toString():
            comparison=="pending"?local("Сравнение после завершения","Comparison after completion"):
                                  local("Сравнение недоступно","Comparison unavailable");
        state_->setText(state_->text()+local("\nПовтор №%1  ·  %2","\nReplay of run %1  ·  %2")
                       .arg(run_.value("replayOf").toString(),verdict));
    }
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
    interactive_->setVisible(!running && reviewed);
    renderStimuli();
    path_->setVisible(!running && files_);
    if (files_) {
        const auto hash=run_.value("artifactSha256").toString();
        path_->setToolTip(QDir::toNativeSeparators(files_->directory()));
        path_->setText(path_->toolTip()+
                       (hash.isEmpty()?QString():local("\nЗапись · SHA-256\n","\nArtifact · SHA-256\n")+hash.left(32)+"\n"+hash.mid(32)));
    }
    folder_->setVisible(!running && files_);
    start_->setVisible(!running);
    start_->setEnabled(reviewed);
    copyReference_->setVisible(phase=="completed" && !run_.contains("replayOf"));
    replay_->setVisible(phase=="completed" && !run_.contains("replayOf"));
    replay_->setEnabled(reviewed && phase=="completed" && !run_.contains("replayOf") &&
                        review_.value("project")==last.value("project") &&
                        review_.value("channel")==last.value("channel") &&
                        review_.value("amplitude").toDouble()==last.value("amplitude").toDouble());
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
    else if (error=="replay_changed") text=local("Изменились условия или квитанция. Сверьте исходный расчёт.",
        "The conditions or receipt changed. Check the original run.");
    else if (error=="replay_unavailable") text=local("Не удалось проверить архив. Проверьте снимок, квитанцию и версию программы.",
        "Cannot verify the archive. Check the snapshot, receipt and executable version.");
    else if (error=="replay_read_only" || (error.isEmpty() && active() && run_.contains("replayOf")))
        text=local("Повтор воспроизводит условия первичного расчёта. Изменять их во время повтора нельзя.",
                   "Replay uses the original conditions. They cannot be edited during replay.");
    else if (error=="interactive_only") text=local("Для воздействия нужен интерактивный расчёт.",
        "Scheduling a change requires an interactive run.");
    else if (error=="schedule_full" || (error.isEmpty() && active() &&
             run_.value("stimuli").toArray().size()>=int(Fig5Journal::capacity)))
        text=local("Достигнут предел в 128 команд. Новые воздействия не принимаются.",
                   "The limit of 128 commands has been reached. No further changes can be scheduled.");
    else if (error=="schedule_late") text=local("Этот такт уже выполнен. Выберите более поздний такт.",
        "This step has already run. Choose a later tick.");
    else if (error=="invalid_transition") text=local("Состояние расчёта изменилось. Проверьте текущий такт и паузу.",
        "Run state has changed. Check the current tick and pause state.");
    else if (error=="command_conflict") text=local("Номер команды уже использован. Сверьте журнал.",
        "This command ID was already used. Check the journal.");
    else if (error=="run_changed") text=local("Расчёт или список команд изменился. Сверьте данные.",
        "The run or command list changed. Review the current state.");
    else if (active() && error=="invalid_amplitude") text=local("Введите амплитуду от 0 до 1.",
        "Enter an amplitude from 0 to 1.");
    else if (error=="unsupported_model" || error=="invalid_amplitude")
        text=local("Откройте одноканальный Fig5. Можно менять только амплитуду генератора в пределах от 0 до 1.",
                   "Open single-channel Fig5. Only generator amplitude may change, within 0 to 1.");
    else if (error=="editor_busy" || error=="calculation_active")
        text=local("Завершите ввод или остановите текущий расчёт, затем обновите данные.",
                   "Finish editing or stop the current calculation, then refresh.");
    else if (!error.isEmpty()) text=local("Команда отклонена. Обновите данные и проверьте проект, редакцию и номер расчёта.",
        "Command rejected. Refresh and check the project, revision and run ID.");
    else if (active() && run_.value("mode")=="interactive" && run_.value("phase")=="paused") {
        if (!draftControl_.isEmpty() && draftControl_!=run_.value("control").toString())
            text=local("Во время ввода поступила другая команда. Сверьте такт и журнал. Кнопка «Сверить ввод» не отправляет команду.",
                       "Another command arrived while you were typing. Check the tick and journal. Review input does not submit a command.");
        else text=local("Укажите целый такт от %1 до 3199. Амплитуда меняется перед этим тактом. Генератор считывает её на тактах 800 и 2400.",
                        "Enter an integer tick from %1 to 3199. Amplitude changes before that step. The generator samples it at ticks 800 and 2400.")
                      .arg(run_.value("ticks").toInt());
    }
    else if (active()) text=local("Расчёт выполняется в этом процессе. До его завершения проект защищён от изменений. Закрытие браузера расчёт не прерывает.",
        "This process owns the run. Editing is locked until the run ends. Closing the browser will not interrupt it.");
    else if (!review_.isEmpty()) text=local("После подтверждения модель сбросится. Расчёт начнётся на паузе. Для независимого запуска выберите «Фоновые расчёты…» в меню Calculate.",
        "Confirmation resets the model and prepares a paused run. For independent execution choose Calculate → Background runs…");
    else if (!run_.isEmpty()) text=local("Квитанция и запись проверены. Для нового расчёта обновите данные проекта.",
        "The receipt and trace have been verified. Refresh the project before another run.");
    note_->setText(text);
    // A style sheet may replace the constructor font when the button is
    // polished. Size the visible actions from the actual displayed font.
    for (auto* button:findChildren<QPushButton*>(QString(),Qt::FindDirectChildrenOnly)) {
        if (button->isHidden()) continue;
        button->ensurePolished();
        const int content=button->fontMetrics().horizontalAdvance(button->text());
        button->setMinimumWidth(qMax(button->sizeHint().width(),content+28));
    }
    const auto margins=layout()->contentsMargins();
    const int rowWidth=qMax(controls_->minimumSize().width(),links_->minimumSize().width());
    setMinimumWidth(qMax(550,rowWidth+margins.left()+margins.right()));
    // Word-wrapped labels compete with the action rows when the receipt
    // replaces the running state. Reserve all lines at the minimum width.
    const int available=minimumWidth()-layout()->contentsMargins().left()-layout()->contentsMargins().right();
    for (auto* field:{project_,condition_,state_,origin_,path_,note_}) {
        if (!field->isHidden()) field->setMinimumHeight(field->heightForWidth(available));
    }
    layout()->activate();
}

void ApplicationRunDialog::start(bool replay)
{
    if (active() || busy() || review_.isEmpty()) return;
    auto request=review_;
    if (replay) {
        if (!replay_->isEnabled() || run_.contains("replayOf") || run_.value("phase")!="completed") return;
        request["replayOf"]=run_.value("runId");
        request["originalReceiptSha256"]=run_.value("receiptSha256");
    }
    const bool interactive=replay?run_.value("mode")=="interactive":interactive_->isChecked();
    if (interactive) request["mode"]="interactive";
    // Keep the reviewed revision through the nested confirmation event loop.
    {
        QScopedValueRollback<bool> lock(confirming_,true);
        const auto description=interactive
            ? local("Начать интерактивный расчёт Fig5 с амплитудой %1 на паузе?\n\nСостояние модели и графики сбросятся. Воздействия относятся только к этому расчёту. Параметры, несохранённые правки и файлы проекта сохранятся.",
                    "Prepare a paused interactive Fig5 run with amplitude %1?\n\nDynamic state and charts will reset. Changes apply only to this run. Parameters, unsaved edits and project files will be retained.")
            : local("Начать расчёт Fig5 с амплитудой %1 в этом окне?\n\nТекущее динамическое состояние и графики будут сброшены. Параметры, несохранённые правки и файлы проекта сохранятся.",
                    "Prepare Fig5 with amplitude %1 in this window?\n\nThis resets the current dynamic state and charts. Parameters, unsaved edits and project files will be retained.");
        const auto prompt=replay
            ? local("Повторить расчёт Fig5 №%1 с начальной амплитудой %2? Число воздействий в журнале — %3.\n\nСостояние модели и графики сбросятся. Повтор начнётся на паузе. Программа сравнит результаты и сохранит их отдельно.",
                    "Replay Fig5 run %1 with initial amplitude %2 and %3 recorded changes?\n\nDynamic state and charts will reset. Replay starts paused. Results are compared and stored separately.")
                .arg(request.value("replayOf").toString(),amplitude(request.value("amplitude")),
                     QString::number(run_.value("stimuli").toArray().size()))
            : description.arg(amplitude(request.value("amplitude")));
        if (!confirm(this,local("Сброс модели","Reset the model"),prompt,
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
    QJsonObject request{{"action",action},{"runId",run_.value("runId")},{"control",run_.value("control")},
        {"project",source.value("project")},{"revision",source.value("revision")},
        {"channel",source.value("channel")},{"command",uuid()}};
    if (action=="applicationStimulate") {
        int tick=0;
        double value=0.;
        if (draftControl_!=run_.value("control").toString() || !stimulusValues(tick,value)) return;
        request.insert("tick",tick);
        request.insert("amplitude",value);
    }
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
