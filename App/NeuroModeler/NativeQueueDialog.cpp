#include "NativeQueueDialog.h"

#include "DesktopPresence.h"
#include "DesktopPresence.protocol.h"
#include "PortalBridge.h"
#include "RunContextHelp.h"
#include "RunFiles.h"
#include "ScenarioLauncher.h"

#include <QDateTime>
#include <QFileDialog>
#include <QHeaderView>
#include <QJsonDocument>
#include <QScrollArea>
#include <QScrollBar>
#include <QSignalBlocker>
#include <QTableWidget>
#include <algorithm>
#include <cmath>
#include <utility>

namespace NMSDK::portal {
namespace {
using scenarios::local;
using Inspect = std::function<QJsonObject()>;

QString uuid() { return QUuid::createUuid().toString(QUuid::WithoutBraces); }

QString stateText(const QString& state)
{
    static const QMap<QString,QString> names{
        {"queued",local("В очереди","Queued")}, {"checking",local("Проверка","Checking")},
        {"starting",local("Запуск","Starting")}, {"running",local("Выполняется","Running")},
        {"pausing",local("Переход к паузе","Pausing")}, {"paused",local("На паузе","Paused")},
        {"resuming",local("Возобновление","Resuming")}, {"cancelling",local("Отмена","Cancelling")},
        {"disconnected",local("Нет связи","Disconnected")}, {"completed",local("Завершён","Completed")},
        {"failed",local("Ошибка","Failed")}, {"cancelled",local("Отменён","Cancelled")}};
    return names.value(state);
}

bool canCancel(const QString& state)
{
    return !state.isEmpty() && state!="cancelling" && state!="failed" &&
           state!="completed" && state!="cancelled";
}

constexpr int scheduleLimit=128;

bool interactive(const QJsonObject& row)
{
    return row.value("mode")=="interactive";
}

bool awaitingSchedule(const QJsonObject& row)
{
    return interactive(row) && row.value("scheduled")!=row.value("confirmed");
}

bool canReplay(const QJsonObject& row)
{
    return row.value("state")=="completed" && !row.contains("replayOf") &&
           designer::validDigest(row.value("receiptSha256").toString());
}

bool matchesPrimary(const QJsonObject& row,const QJsonObject& request)
{
    return canReplay(row) && row.value("id")==request.value("replayOf") &&
           row.value("receiptSha256")==request.value("originalReceiptSha256");
}

bool validComparison(const QJsonObject& row)
{
    const auto state=row.value("state");
    const bool completed=state=="completed";
    if (completed ? !designer::validDigest(row.value("receiptSha256").toString())
                  : row.contains("receiptSha256")) return false;
    if (!row.contains("replayOf"))
        return !row.contains("originalReceiptSha256") && !row.contains("firstDifference") &&
               !row.contains("comparison");
    // Validate the replay on its own. Its original may since have failed
    // verification, but the replay must remain visible and cancellable.
    if (!designer::validReplayReference(row) || row.value("replayOf")==row.value("id") ||
        (completed && row.value("receiptSha256")==row.value("originalReceiptSha256")) ||
        !row.value("firstDifference").isString() || awaitingSchedule(row)) return false;
    const auto comparison=row.value("comparison");
    const auto difference=row.value("firstDifference").toString();
    if (completed && comparison=="different") {
        if (difference.size()>512 || difference.trimmed().isEmpty()) return false;
        for (const auto ch:difference)
            if (ch.category()==QChar::Other_Control || ch.category()==QChar::Other_Format) return false;
        return true;
    }
    if (!difference.isEmpty()) return false;
    if (completed) return comparison=="match";
    return state=="failed" || state=="cancelled" ? comparison=="unavailable" : comparison=="pending";
}

QString comparisonText(const QJsonObject& row)
{
    const auto status=row.value("comparison");
    const auto head=local("Повтор расчёта №%1. ","Replay of run %1. ").arg(row.value("replayOf").toString());
    if (status=="match")
        return head+local("Результат совпадает с первичным.","The result matches the original run.");
    if (status=="different")
        return head+local("Первое отличие от первичного результата — ","First difference from the original run — ")+
               row.value("firstDifference").toString();
    if (status=="pending")
        return head+local("Сравнение с первичным результатом после завершения.",
                          "Comparison with the original run is pending.");
    return head+local("Сравнение с первичным результатом недоступно.",
                      "Comparison with the original run is unavailable.");
}

QString describe(const QJsonObject& pending)
{
    const auto action=pending.value("action").toString();
    if (action=="replay")
        return local("Повтор расчёта №%1 по архиву","Replay run %1 from its archive")
                   .arg(pending.value("replayOf").toString())+
               (pending.value("paused")==true ? local(" · начать с паузы"," · start paused")
                                                : local(" · начать сразу"," · start immediately"))+
               "\nSHA-256 · "+pending.value("originalReceiptSha256").toString();
    if (action=="stimulate")
        return local("Расчёт №%1 · такт %2 · амплитуда %3","Run %1 · tick %2 · amplitude %3")
            .arg(pending.value("id").toString()).arg(pending.value("tick").toInt())
            .arg(QString::number(pending.value("amplitude").toDouble(),'g',17));
    if (action=="submit")
        return (interactive(pending) ? local("Интерактивный запуск Fig5 · амплитуда %1 · редакция %2",
                                              "Interactive Fig5 run · amplitude %1 · revision %2")
                                     : local("Запуск Fig5 · амплитуда %1 · редакция %2",
                                             "Submit Fig5 · amplitude %1 · revision %2"))
            .arg(QString::number(pending.value("amplitude").toDouble(),'g',17),
                 pending.value("revision").toString());
    const auto title=action=="cancel" ? local("Отмена","Cancel") :
                     action=="pause" ? local("Пауза","Pause") : local("Продолжение","Resume");
    return title+local(" · расчёт №"," · run ")+pending.value("id").toString();
}

QString reason(const QString& code)
{
    if (code=="replay_unavailable")
        return local("Проверьте доступность и целостность первичного архива, а также версию программы.",
                     "Check the availability and integrity of the original archive and the application version.");
    if (code=="replay_changed")
        return local("Изменились условия повтора или квитанция. Сверьте первичный расчёт заново.",
                     "The replay conditions or receipt changed. Review the original run again.");
    if (code=="replay_read_only")
        return local("При повторе действует исходная последовательность команд. Изменять её нельзя.",
                     "Replay uses the original command sequence. Changes are disabled.");
    if (code=="revision_conflict" || code=="channel_changed" || code=="project_changed")
        return local("Редакция или канал изменились. Прочитайте параметры заново.",
                     "The revision or channel changed. Read the parameters again.");
    if (code=="no_project") return local("Откройте проект Fig5.","Open a Fig5 project.");
    if (code=="calculation_active" || code=="editor_busy")
        return local("Остановите расчёт в окне и завершите редактирование.",
                     "Stop the in-app calculation and finish editing.");
    if (code=="invalid_amplitude")
        return local("Для Fig5 нужна амплитуда от 0 до 1.","Fig5 requires an amplitude between 0 and 1.");
    if (code=="invalid_stimulus")
        return local("Проверьте номер такта и амплитуду.","Check the tick and amplitude.");
    if (code=="unsupported_model" || code=="property_unavailable" ||
        code=="Fig5 model differs from the selected Designer revision")
        return local("Нужен одноканальный Fig5. Можно изменить только амплитуду генератора.",
                     "Use single-channel Fig5 with only the generator amplitude changed.");
    if (code=="instance_unavailable" || code=="designer_unavailable")
        return local("Диспетчер пока не видит этот Проектировщик. Повторите после подключения.",
                     "This Designer is unavailable to the dispatcher. Try again once connected.");
    if (code=="snapshot_failed" || code=="queue_write_failed")
        return local("Проверьте исходные файлы Fig5 и возможность записи в рабочую папку.",
                     "Check the Fig5 files and write access to the workspace.");
    if (code=="workspace_changed")
        return local("По этому адресу другая очередь. Проверьте папку и подключитесь заново.",
                     "The queue at this address changed. Check the folder and reconnect.");
    if (code=="schedule_pending")
        return local("Дождитесь подтверждения команд исполнителем.","Wait for the worker to confirm the commands.");
    if (code=="schedule_full")
        return local("Для этого расчёта уже запланировано 128 команд.","This run already has 128 scheduled commands.");
    if (code=="schedule_late")
        return local("Указанный такт уже рассчитан. Проверьте число выполненных тактов.",
                     "This tick has already been calculated. Check the completed tick count.");
    if (code=="interactive_only")
        return local("Изменить амплитуду можно только в интерактивном расчёте.",
                     "Only an interactive run accepts amplitude changes.");
    if (code=="invalid_transition" || code=="run_already_finished" || code=="cancellation_pending")
        return local("Состояние расчёта изменилось. Сверьте очередь.","The run state changed. Check the queue.");
    return code.left(300);
}

bool validList(const QJsonObject& response)
{
    if (response.size()!=4 || response.value("ok")!=true ||
        !designer::validId(response.value("owner").toString()) ||
        !designer::validId(response.value("machine").toString()) ||
        !response.value("runs").isArray()) return false;
    const auto runs=response.value("runs").toArray();
    if (runs.size()>2000) return false;
    QSet<QString> ids;
    for (const auto& value:runs) {
        const auto row=value.toObject();
        const auto id=row.value("id").toString();
        const auto state=row.value("state").toString();
        const int ticks=row.value("ticks").toInt(-1);
        if (!designer::validId(id) || ids.contains(id) || stateText(state).isEmpty() ||
            ticks<0 || ticks>3200 || (state=="completed" && ticks!=3200) ||
            row.value("targetTicks")!=3200 || !row.value("diagnostic").isString() ||
            row.value("diagnostic").toString().size()>250 || !validComparison(row) ||
            (row.contains("initiatedBy") && row.value("initiatedBy")!="window") ||
            !QDateTime::fromString(row.value("created").toString(),Qt::ISODateWithMs).isValid()) return false;
        ids.insert(id);
        if (interactive(row)) {
            const int scheduled=row.value("scheduled").toInt(-1);
            const int confirmed=row.value("confirmed").toInt(-1);
            const int applied=row.value("applied").toInt(-1);
            if (scheduled>scheduleLimit || confirmed>scheduled || applied>confirmed || applied<0) return false;
            if (row.contains("unconfirmed")) {
                const auto ordinal=row.value("unconfirmed").toString();
                if (!designer::validId(ordinal) || ordinal.toULongLong()>quint64(scheduled)) return false;
            }
        } else if (row.contains("mode") || row.contains("scheduled") ||
                   row.contains("confirmed") || row.contains("applied") || row.contains("unconfirmed")) return false;
        if (row.value("experiment")=="neuron:variant:Fig5") {
            if (row.contains("source") || (row.contains("initiatedBy") && !row.contains("replayOf"))) return false;
        } else {
            const auto source=row.value("source").toObject();
            const auto amplitude=source.value("amplitude").toDouble(-1);
            if (row.value("experiment")!="project:variant:Fig5" ||
                source.size()!=8 || !designer::validCaptureFields(source) ||
                !source.value("dirty").isBool() || amplitude<0 || amplitude>1) return false;
        }
    }
    return true;
}

class NativeQueueDialog final : public QDialog {
public:
    NativeQueueDialog(QMainWindow& host, DesktopPresence& presence, Inspect inspect);
private:
    void showEvent(QShowEvent* event) override;
    void hideEvent(QHideEvent* event) override;
    void resetConnection();
    void openWorkspace();
    void poll();
    void online(bool connected,const QString& message);
    void updateRows(const QJsonArray& rows);
    QJsonObject selection() const;
    bool stimulusValues(const QJsonObject& row,int& tick,double& amplitude) const;
    void stimulusControls(const QJsonObject& row,bool ready);
    void controls();
    void prepare();
    void control(const QString& action);
    void send();
    void state(const QString& phase,const QString& message={},const QString& error={});
    void rejectCommand(const QString& code);
    QString runPath(const QString& id) const;
    DesktopPresence& presence_;
    Inspect inspect_;
    QTimer timer_;
    QLineEdit* path_;
    QPushButton *browse_, *connect_, *prepare_, *pause_, *resume_, *cancel_, *confirm_, *reject_,
                *confirmCancel_, *retry_, *forget_, *replay_, *confirmReplay_;
    QCheckBox *paused_, *interactive_, *replayPaused_;
    QWidget *stimulus_, *inputs_;
    QLineEdit *tick_, *amplitude_;
    QPushButton* stimulate_;
    QLabel *scheduled_, *confirmed_, *applied_, *hint_;
    QLabel *link_, *notice_, *details_;
    QGroupBox* newRun_;
    QScrollArea* detailsScroll_;
    QTableWidget* table_;
    QString workspace_, endpoint_, owner_, machine_, focusId_, phase_, stimulusId_;
    QJsonObject pending_;
    QJsonArray rows_;
    quint64 generation_=0;
    bool connected_=false, polling_=false;
    bool fixedPaused_=false, refreshing_=false;
};

NativeQueueDialog::NativeQueueDialog(QMainWindow& host,DesktopPresence& presence,Inspect inspect)
    : QDialog(&host), presence_(presence), inspect_(std::move(inspect))
{
    setObjectName("nmQueueDialog");
    setWindowTitle(local("Фоновые расчёты · NeuroModeler","Background runs · NeuroModeler"));
    setWindowFlag(Qt::WindowContextHelpButtonHint,false);
    resize(920,625);
    auto* layout=new QVBoxLayout(this);
    layout->setContentsMargins(18,16,18,16);
    layout->setSpacing(6);
    const auto label=[&](const QString& text) {
        auto* widget=new QLabel(text,this);
        widget->setTextFormat(Qt::PlainText);
        widget->setWordWrap(true);
        widget->setTextInteractionFlags(Qt::TextSelectableByMouse);
        return widget;
    };
    const auto button=[&](const char* name,const QString& title) {
        auto* widget=new QPushButton(title,this);
        widget->setObjectName(name);
        widget->setAutoDefault(false);
        return widget;
    };
    auto* title=label(local("Рабочая папка локального диспетчера","Local dispatcher workspace"));
    auto font=title->font();
    font.setBold(true);
    title->setFont(font);
    layout->addWidget(title);
    auto* address=new QHBoxLayout;
    path_=new QLineEdit(this);
    path_->setObjectName("nmWorkspace");
    path_->setAccessibleName(title->text());
    path_->setPlaceholderText(local("Папка из параметра --workspace","Directory passed to --workspace"));
    browse_=button("nmBrowse",local("Обзор…","Browse…"));
    connect_=button("nmConnect",local("Подключиться","Connect"));
    address->addWidget(path_,1);
    address->addWidget(browse_);
    address->addWidget(connect_);
    layout->addLayout(address);
    link_=label(local("Выберите папку запущенного диспетчера.","Choose the running dispatcher's folder."));
    link_->setObjectName("nmConnection");
    layout->addWidget(link_);
    newRun_=new QGroupBox(local("Новый расчёт по снимку Fig5","New run from a Fig5 snapshot"),this);
    auto* options=new QVBoxLayout(newRun_);
    auto* description=label(local(
        "Один канал · 8 кГц · 3 200 тактов. Менять можно только амплитуду.",
        "One channel · 8 kHz · 3,200 ticks. Only the amplitude may change."));
    description->setObjectName("nmQueueDescription");
    options->addWidget(description);
    auto* start=new QHBoxLayout;
    interactive_=new QCheckBox(local("Интерактивный расчёт","Interactive run"),this);
    interactive_->setObjectName("nmInteractive");
    interactive_->setToolTip(local("Запуск на паузе. Команды изменения амплитуды задаются по тактам.",
                                   "Start paused. Schedule amplitude changes by tick."));
    paused_=new QCheckBox(local("Начать с паузы","Start paused"),this);
    paused_->setObjectName("nmPaused");
    start->addWidget(interactive_);
    start->addWidget(paused_);
    start->addStretch();
    prepare_=button("nmPrepare",local("Проверить параметры","Review parameters"));
    start->addWidget(prepare_);
    confirm_=button("nmConfirm",local("Запустить в фоне","Start in background"));
    start->addWidget(confirm_);
    options->addLayout(start);
    layout->addWidget(newRun_);
    notice_=label({});
    notice_->setObjectName("nmQueueNotice");
    layout->addWidget(notice_);
    auto* actions=new QHBoxLayout;
    reject_=button("nmReject",local("Не отправлять","Do not send"));
    confirmCancel_=button("nmConfirmCancel",local("Подтвердить отмену","Confirm cancellation"));
    confirmReplay_=button("nmConfirmReplay",local("Запустить повтор","Start replay"));
    retry_=button("nmRetry",local("Повторить ту же команду","Retry same command"));
    forget_=button("nmForget",local("Прекратить ожидание","Stop waiting"));
    for (auto* widget:{reject_,confirmCancel_,confirmReplay_,retry_,forget_}) actions->addWidget(widget);
    actions->addStretch();
    layout->addLayout(actions);
    table_=new QTableWidget(0,5,this);
    table_->setObjectName("nmRuns");
    table_->setAccessibleName(local("Очередь и история","Queue and history"));
    table_->setHorizontalHeaderLabels({local("Номер расчёта","Run ID"),local("Запуск","Client"),
        local("Амплитуда","Amplitude"),local("Состояние","State"),local("Такты","Ticks")});
    table_->setSelectionMode(QAbstractItemView::SingleSelection);
    table_->setSelectionBehavior(QAbstractItemView::SelectRows);
    table_->setEditTriggers(QAbstractItemView::NoEditTriggers);
    table_->verticalHeader()->hide();
    table_->horizontalHeader()->setSectionResizeMode(QHeaderView::ResizeToContents);
    // A stretching phase column can shrink to a single ellipsis. Use
    // explicit line breaks for the second line and reserve a full row.
    table_->setWordWrap(true);
    table_->setTextElideMode(Qt::ElideNone);
    table_->horizontalHeader()->setStretchLastSection(true);
    table_->horizontalHeaderItem(4)->setToolTip(local("Выполнено тактов из 3 200","Ticks completed out of 3,200"));
    table_->horizontalHeaderItem(2)->setToolTip(local("Начальная амплитуда","Initial amplitude"));
    table_->ensurePolished();
    const int line=table_->fontMetrics().lineSpacing();
    table_->setMinimumHeight(table_->horizontalHeader()->sizeHint().height()+
                             2*line+24+table_->horizontalScrollBar()->sizeHint().height());
    table_->setAlternatingRowColors(true);
    table_->setShowGrid(false);
    layout->addWidget(table_,1);
    details_=label({});
    details_->setObjectName("nmRunDetails");
    details_->setAlignment(Qt::AlignLeft|Qt::AlignTop);
    details_->setTextInteractionFlags(Qt::TextSelectableByMouse|Qt::TextSelectableByKeyboard);
    detailsScroll_=new QScrollArea(this);
    detailsScroll_->setObjectName("nmDetailsScroll");
    detailsScroll_->setAccessibleName(local("Подробности расчёта","Run details"));
    detailsScroll_->setFrameShape(QFrame::NoFrame);
    detailsScroll_->setWidgetResizable(true);
    detailsScroll_->setWidget(details_);
    detailsScroll_->setMinimumHeight(3*line+4);
    detailsScroll_->setMaximumHeight(6*line+4);
    layout->addWidget(detailsScroll_,1);
    stimulus_=new QWidget(this);
    stimulus_->setObjectName("nmStimulus");
    auto* panel=new QVBoxLayout(stimulus_);
    panel->setContentsMargins(0,0,0,0);
    panel->setSpacing(4);
    auto* counts=new QHBoxLayout;
    scheduled_=label({});
    confirmed_=label({});
    applied_=label({});
    scheduled_->setObjectName("nmScheduled");
    confirmed_->setObjectName("nmConfirmed");
    applied_->setObjectName("nmApplied");
    for (auto* item:{scheduled_,confirmed_,applied_}) {
        item->setWordWrap(false);
        counts->addWidget(item);
    }
    panel->addLayout(counts);
    inputs_=new QWidget(stimulus_);
    auto* values=new QHBoxLayout(inputs_);
    values->setContentsMargins(0,0,0,0);
    const auto editor=[&](const char* name,const QString& fieldName) {
        auto* caption=label(fieldName);
        auto* field=new QLineEdit(stimulus_);
        field->setObjectName(name);
        field->setAccessibleName(fieldName);
        caption->setBuddy(field);
        values->addWidget(caption);
        values->addWidget(field,1);
        connect(field,&QLineEdit::textChanged,this,[this] {controls();});
        return field;
    };
    tick_=editor("nmStimulusTick",local("Такт","Tick"));
    amplitude_=editor("nmStimulusAmplitude",local("Амплитуда","Amplitude"));
    amplitude_->setPlaceholderText(local("от 0 до 1","0 to 1"));
    stimulate_=button("nmStimulate",local("Запланировать","Schedule"));
    values->addWidget(stimulate_);
    panel->addWidget(inputs_);
    hint_=label({});
    hint_->setObjectName("nmStimulusHint");
    panel->addWidget(hint_);
    layout->addWidget(stimulus_);
    auto* commands=new QHBoxLayout;
    pause_=button("nmPause",local("Пауза","Pause"));
    resume_=button("nmResume",local("Продолжить","Resume"));
    cancel_=button("nmCancel",local("Отменить расчёт…","Cancel run…"));
    for (auto* widget:{pause_,resume_,cancel_}) commands->addWidget(widget);
    commands->addStretch();
    replayPaused_=new QCheckBox(local("Начать повтор с паузы","Start replay paused"),this);
    replayPaused_->setObjectName("nmReplayPaused");
    replay_=button("nmReplay",local("Повторить расчёт…","Replay run…"));
    commands->addWidget(replayPaused_);
    commands->addWidget(replay_);
    auto* close=button("nmClose",local("Закрыть","Close"));
    commands->addWidget(close);
    layout->addLayout(commands);

    connect(path_,&QLineEdit::textChanged,this,[this] {resetConnection();});
    connect(path_,&QLineEdit::returnPressed,this,[this] {if (connect_->isEnabled()) openWorkspace();});
    connect(connect_,&QPushButton::clicked,this,[this] {openWorkspace();});
    connect(browse_,&QPushButton::clicked,this,[this] {
        const auto folder=QFileDialog::getExistingDirectory(this,windowTitle(),path_->text());
        if (!folder.isEmpty()) path_->setText(QDir::toNativeSeparators(folder));
    });
    timer_.setInterval(500);
    connect(&timer_,&QTimer::timeout,this,[this] {poll();});
    connect(interactive_,&QCheckBox::toggled,this,[this](bool on) {
        if (on) fixedPaused_=paused_->isChecked();
        paused_->setChecked(on || fixedPaused_);
        controls();
    });
    connect(prepare_,&QPushButton::clicked,this,[this] {prepare();});
    connect(replay_,&QPushButton::clicked,this,[this] {
        const auto row=selection();
        if (!connected_ || refreshing_ || !pending_.isEmpty() || !canReplay(row)) return;
        // The source is the sealed archive, independent of the current
        // Designer revision and of the start options for a new snapshot.
        pending_={{"action","replay"},{"command",uuid()},{"replayOf",row.value("id")},
                  {"originalReceiptSha256",row.value("receiptSha256")},{"paused",replayPaused_->isChecked()}};
        state("replay",describe(pending_));
    });
    connect(confirmReplay_,&QPushButton::clicked,this,[this] {
        if (phase_!="replay") return;
        if (!matchesPrimary(selection(),pending_)) return rejectCommand("replay_changed");
        send();
    });
    connect(table_,&QTableWidget::itemSelectionChanged,this,[this] {controls();});
    connect(confirm_,&QPushButton::clicked,this,[this] {
        if (phase_!="confirm") return;
        pending_.insert("paused",interactive(pending_) || paused_->isChecked());
        send();
    });
    connect(retry_,&QPushButton::clicked,this,[this] {if (phase_=="unknown") send();});
    connect(reject_,&QPushButton::clicked,this,[this] {state("idle");});
    connect(forget_,&QPushButton::clicked,this,[this] {
        state("idle",local("Результат команды неизвестен. Сверьте очередь до нового запуска.",
                           "The outcome is unknown. Check the queue before submitting again."));
    });
    connect(pause_,&QPushButton::clicked,this,[this] {control("pause");});
    connect(resume_,&QPushButton::clicked,this,[this] {control("resume");});
    connect(cancel_,&QPushButton::clicked,this,[this] {control("cancel");});
    connect(stimulate_,&QPushButton::clicked,this,[this] {control("stimulate");});
    connect(confirmCancel_,&QPushButton::clicked,this,[this] {if (phase_=="cancel") send();});
    connect(close,&QPushButton::clicked,this,&QDialog::hide);
    run_help::topic("queue",{this,path_,browse_,connect_,link_});
    run_help::topic("queue-start",{description,prepare_,confirm_,interactive_,paused_,reject_});
    run_help::topic("queue-control",{table_,detailsScroll_,details_,pause_,resume_,cancel_,
                                     confirmCancel_,close});
    run_help::topic("schedule",{stimulus_,scheduled_,confirmed_,applied_,tick_,amplitude_,
                                stimulate_,hint_});
    run_help::topic("queue-recovery",{notice_,retry_,forget_});
    run_help::topic("queue-replay",{replayPaused_,replay_,confirmReplay_});
    run_help::install(*this);
    setProperty("online",false);
    state("idle");
}

void NativeQueueDialog::showEvent(QShowEvent* event)
{
    QDialog::showEvent(event);
    if (!endpoint_.isEmpty()) {
        timer_.start();
        poll();
    }
}

void NativeQueueDialog::hideEvent(QHideEvent* event)
{
    timer_.stop();
    ++generation_;
    polling_=false;
    // Only the list request is invalidated. Pending commands still own
    // their callbacks and their original identifiers until acknowledged.
    if (phase_=="confirm" || phase_=="cancel" || phase_=="replay") state("idle");
    if (!endpoint_.isEmpty()) online(false,local("Проверка соединения…","Checking connection…"));
    QDialog::hideEvent(event);
}

void NativeQueueDialog::resetConnection()
{
    timer_.stop();
    ++generation_;
    polling_=false;
    workspace_.clear();
    refreshing_=false;
    endpoint_.clear();
    owner_.clear();
    machine_.clear();
    focusId_.clear();
    rows_={};
    table_->setRowCount(0);
    setProperty("acceptedId",QString{});
    state("idle");
    online(false,local("Подключитесь к выбранной рабочей папке.","Connect to the selected workspace."));
}

void NativeQueueDialog::openWorkspace()
{
    resetConnection();
    const auto text=QDir::fromNativeSeparators(path_->text());
    if (!text.isEmpty() && QDir::isAbsolutePath(text) && !text.startsWith("//")) {
        const QDir folder(text);
        if (folder.exists() && !folder.isRoot()) workspace_=folder.canonicalPath();
    }
    if (workspace_.isEmpty() || workspace_.startsWith("//") || QDir(workspace_).isRoot()) {
        online(false,local("Укажите полный путь к существующей локальной папке.",
                           "Enter the full path of an existing local directory."));
        return;
    }
    const QSignalBlocker block(path_);
    path_->setText(QDir::toNativeSeparators(workspace_));
    endpoint_=dispatcherName(workspace_);
    online(false,local("Подключение…","Connecting…"));
    timer_.start();
    poll();
}

void NativeQueueDialog::online(bool connected,const QString& message)
{
    connected_=connected;
    setProperty("online",connected);
    link_->setText(message);
    controls();
}

void NativeQueueDialog::poll()
{
    if (!isVisible() || endpoint_.isEmpty() || polling_ || phase_=="sending") return;
    polling_=true;
    const auto generation=generation_;
    dispatch(this,endpoint_,compact({{"action","windowList"}}),
             [this,generation](const QByteArray& status,const QByteArray& bytes) {
        if (generation!=generation_) return;
        polling_=false;
        const auto response=QJsonDocument::fromJson(bytes).object();
        if (status!="200 OK" || !validList(response)) {
            online(false,local("Диспетчер недоступен. Данные не обновляются. Ожидается подключение…",
                               "Dispatcher unavailable. Displayed data may be stale. Reconnecting…"));
            return;
        }
        const auto owner=response.value("owner").toString();
        const auto machine=response.value("machine").toString();
        if (!owner_.isEmpty() && (owner_!=owner || machine_!=machine)) {
            timer_.stop();
            if (phase_=="confirm" || phase_=="cancel" || phase_=="replay") state("idle");
            online(false,reason("workspace_changed"));
            return;
        }
        owner_=owner;
        machine_=machine;
        refreshing_=false;
        updateRows(response.value("runs").toArray());
        online(true,local("Диспетчер на связи. Заданий в рабочей папке — %1.",
                          "Dispatcher connected. Runs in this workspace — %1.").arg(rows_.size()));
    });
}

QJsonObject NativeQueueDialog::selection() const
{
    const int row=table_->currentRow();
    if (row<0 || row>=rows_.size() || !table_->item(row,0) || !table_->item(row,0)->isSelected()) return {};
    return rows_.at(rows_.size()-1-row).toObject();
}

void NativeQueueDialog::updateRows(const QJsonArray& rows)
{
    if (rows_==rows && focusId_.isEmpty()) return;
    const auto selected=focusId_.isEmpty() ? selection().value("id").toString() : focusId_;
    const QSignalBlocker block(table_);
    table_->setUpdatesEnabled(false);
    table_->clearSelection();
    table_->setRowCount(rows.size());
    rows_=rows;
    int target=-1;
    for (int i=0;i<rows.size();++i) {
        const auto row=rows.at(rows.size()-1-i).toObject();
        const auto id=row.value("id").toString();
        const auto source=row.value("source").toObject();
        const auto state=row.value("state").toString();
        auto origin=row.value("initiatedBy")=="window" ? local("Окно","Window")
                                                        : local("Браузер","Browser");
        if (row.contains("replayOf")) origin+=local("\nповтор","\nreplay");
        // Keep both the phase and the mode readable on compact displays.
        const auto status=interactive(row) ? stateText(state)+local("\nИнтерактивный","\nInteractive")
                                           : stateText(state);
        const auto single=table_->verticalHeader()->defaultSectionSize();
        const auto height=interactive(row) || row.contains("replayOf")
            ? std::max(single,2*table_->fontMetrics().height()+16) : std::max(single,table_->fontMetrics().height()+8);
        if (table_->rowHeight(i)!=height) table_->setRowHeight(i,height);
        const QStringList values{id, origin,
            QString::number(source.value("amplitude").toDouble(1),'g',17),
            status,QString::number(row.value("ticks").toInt())};
        for (int j=0;j<values.size();++j) {
            auto* item=table_->item(i,j);
            if (!item) {
                item=new QTableWidgetItem;
                table_->setItem(i,j,item);
            }
            item->setText(values[j]);
        }
        table_->item(i,0)->setData(Qt::UserRole,id);
        table_->item(i,0)->setData(Qt::UserRole+1,state);
        table_->item(i,0)->setData(Qt::UserRole+2,row.value("mode").toString("fixed"));
        table_->item(i,0)->setData(Qt::UserRole+3,row.value("scheduled").toVariant());
        table_->item(i,0)->setData(Qt::UserRole+4,row.value("confirmed").toVariant());
        table_->item(i,0)->setData(Qt::UserRole+5,row.value("applied").toVariant());
        table_->item(i,0)->setData(Qt::UserRole+6,row.value("replayOf").toVariant());
        table_->item(i,0)->setData(Qt::UserRole+7,row.value("receiptSha256").toVariant());
        table_->item(i,0)->setData(Qt::UserRole+8,row.value("comparison").toVariant());
        table_->item(i,0)->setData(Qt::UserRole+9,row.value("originalReceiptSha256").toVariant());
        table_->item(i,0)->setData(Qt::UserRole+10,row.value("firstDifference").toVariant());
        table_->item(i,1)->setToolTip(row.value("initiatedBy")=="window" ?
            local("Запуск из Проектировщика","Started in Designer") :
            local("Запуск из браузера","Started in the browser"));
        table_->item(i,3)->setToolTip(status);
        table_->item(i,4)->setToolTip(QStringLiteral("%1 / 3200").arg(row.value("ticks").toInt()));
        if (id==selected) target=i;
    }
    if (target>=0) {
        const bool follow=!focusId_.isEmpty();
        focusId_.clear();
        table_->setCurrentCell(target,0);
        table_->selectRow(target);
        if (follow) table_->scrollToItem(table_->item(target,0));
    }
    table_->setUpdatesEnabled(true);
    if (phase_=="replay" && !matchesPrimary(selection(),pending_))
        rejectCommand("replay_changed");
    if (phase_=="cancel") {
        const auto row=selection();
        if (row.value("id")!=pending_.value("id") || !canCancel(row.value("state").toString()) ||
            awaitingSchedule(row))
            state("idle",local("Состояние изменилось. Команда отмены не отправлена.",
                               "The state changed. No cancellation was sent."));
    }
}

QString NativeQueueDialog::runPath(const QString& id) const
{
    return QDir::toNativeSeparators(QDir(workspace_).filePath("runs/"+id));
}

bool NativeQueueDialog::stimulusValues(const QJsonObject& row,int& tick,double& amplitude) const
{
    bool integer=false, number=false;
    const auto text=tick_->text().trimmed();
    if (text.isEmpty() || text.size()>4 || amplitude_->text().size()>32) return false;
    tick=text.toInt(&integer);
    amplitude=amplitude_->text().trimmed().replace(',', '.').toDouble(&number);
    return integer && QString::number(tick)==text && tick>=row.value("ticks").toInt() && tick<3200 &&
           number && std::isfinite(amplitude) && amplitude>=0 && amplitude<=1;
}

void NativeQueueDialog::stimulusControls(const QJsonObject& row,bool ready)
{
    const auto id=interactive(row) ? row.value("id").toString() : QString{};
    if (stimulusId_!=id) {
        // Never carry an edited draft over to a different run.
        stimulusId_=id;
        const QSignalBlocker blockTick(tick_), blockAmplitude(amplitude_);
        tick_->clear();
        amplitude_->clear();
    }
    stimulus_->setEnabled(!id.isEmpty());
    stimulus_->setVisible(!id.isEmpty());
    if (id.isEmpty()) return;

    const int scheduled=row.value("scheduled").toInt();
    const int completed=row.value("ticks").toInt();
    const auto count=[](QLabel* field,const QString& message,int value) {
        field->setProperty("value",value);
        field->setText(message.arg(value));
    };
    count(scheduled_,local("Запланировано %1 из 128","Scheduled %1 of 128"),scheduled);
    count(confirmed_,local("Подтверждено исполнителем %1","Confirmed by worker %1"),row.value("confirmed").toInt());
    count(applied_,local("Исполнено %1","Applied %1"),row.value("applied").toInt());

    const auto status=row.value("state").toString();
    const bool paused=status=="paused" && completed<3200;
    const bool replay=row.contains("replayOf");
    inputs_->setVisible(!replay && canCancel(status));
    const bool editable=ready && !replay && paused && !awaitingSchedule(row) && scheduled<scheduleLimit;
    tick_->setPlaceholderText(paused ? QStringLiteral("%1…3199").arg(completed) : QString{});
    tick_->setEnabled(editable);
    amplitude_->setEnabled(editable);
    int tick;
    double amplitude;
    const bool valid=stimulusValues(row,tick,amplitude);
    stimulate_->setEnabled(editable && valid);
    QString hint;
    if (!connected_) hint=local("Показаны последние полученные данные.","Showing the last known counts.");
    else if (row.contains("unconfirmed"))
        hint=local("Исполнение команды №%1 не подтверждено.","The application of command %1 is unconfirmed.")
            .arg(row.value("unconfirmed").toString());
    else if (replay) hint=reason("replay_read_only");
    else if (!canCancel(status)) hint=local("Новые команды не принимаются.","No more commands can be scheduled.");
    else if (refreshing_) hint=local("Обновляем состояние расчёта…","Refreshing run state…");
    else if (awaitingSchedule(row)) hint=reason("schedule_pending");
    else if (scheduled>=scheduleLimit) hint=reason("schedule_full");
    else if (!paused) hint=local("Для изменения амплитуды дождитесь паузы.","Wait for a pause to change the amplitude.");
    else if (!valid && (!tick_->text().isEmpty() || !amplitude_->text().isEmpty()))
        hint=local("Укажите целый номер такта от %1 до 3199 и амплитуду от 0 до 1.",
                   "Enter an integer tick from %1 to 3199 and an amplitude from 0 to 1.").arg(completed);
    else
        hint=local("Команда действует перед указанным тактом. Генератор считывает амплитуду в начале импульсов на тактах 800 и 2400.",
                   "The command runs before the chosen tick. The generator samples amplitude at pulse starts on ticks 800 and 2400.");
    hint_->setText(hint);
}

void NativeQueueDialog::controls()
{
    const bool sending=phase_=="sending", unknown=phase_=="unknown";
    const bool confirm=phase_=="confirm", cancelling=phase_=="cancel";
    const bool replay=phase_=="replay";
    const bool locked=sending || unknown || confirm || cancelling || replay;
    const bool ready=connected_ && !locked && !refreshing_;
    newRun_->setVisible(pending_.value("action")!="replay");
    path_->setReadOnly(locked);
    browse_->setEnabled(!locked);
    connect_->setEnabled(!locked && !path_->text().isEmpty());
    prepare_->setEnabled(ready && !presence_.id().isEmpty());
    interactive_->setEnabled(ready);
    paused_->setEnabled((ready || confirm) && !interactive_->isChecked());
    confirm_->setVisible(confirm);
    confirm_->setEnabled(connected_ && confirm);
    confirmCancel_->setVisible(cancelling);
    reject_->setVisible(confirm || cancelling || replay);
    retry_->setVisible(unknown);
    retry_->setEnabled(connected_ && unknown);
    forget_->setVisible(unknown);
    table_->setEnabled(!cancelling && !sending && !unknown && !replay);
    const auto selected=selection();
    const bool primary=canReplay(selected);
    replay_->setVisible(primary);
    replay_->setEnabled(primary && ready);
    replayPaused_->setVisible(primary);
    replayPaused_->setEnabled(primary && ready);
    for (auto* widget:{pause_,resume_,cancel_}) widget->setVisible(!primary);
    confirmReplay_->setVisible(replay);
    confirmReplay_->setEnabled(replay && connected_ && matchesPrimary(selected,pending_));
    const auto status=selected.value("state").toString();
    const bool pending=awaitingSchedule(selected);
    confirmCancel_->setEnabled(connected_ && cancelling && !pending &&
                               selected.value("id")==pending_.value("id") && canCancel(status));
    pause_->setEnabled(ready && !pending && status=="running");
    resume_->setEnabled(ready && !pending && status=="paused");
    cancel_->setEnabled(ready && !pending && canCancel(status));
    stimulusControls(selected,ready);
    if (selected.isEmpty()) {
        details_->setText(local("Выберите расчёт, чтобы увидеть его источник и папку результатов.",
                                "Select a run to see its source and results folder."));
        return;
    }
    const auto source=selected.value("source").toObject();
    const QString origin=source.isEmpty() ? local("Исходный Fig5","Original Fig5") :
        local("Снимок Fig5 · процесс %1 · редакция %2","Fig5 snapshot · process %1 · revision %2")
            .arg(source.value("pid").toString(),source.value("revision").toString());
    const auto diagnostic=selected.value("diagnostic").toString();
    const auto created=QDateTime::fromString(selected.value("created").toString(),Qt::ISODateWithMs)
                           .toLocalTime().toString("yyyy-MM-dd HH:mm:ss");
    const auto key=selected.value("id").toString();
    QStringList lines;
    if (selected.contains("replayOf")) lines<<comparisonText(selected);
    if (!diagnostic.isEmpty()) lines<<reason(diagnostic);
    lines<<created+" · "+origin<<runPath(key);
    if (selected.contains("replayOf"))
        lines<<local("Исходная квитанция SHA-256 · ","Original receipt SHA-256 · ")+
               selected.value("originalReceiptSha256").toString();
    if (selected.contains("receiptSha256"))
        lines<<local("Квитанция SHA-256 · ","Receipt SHA-256 · ")+selected.value("receiptSha256").toString();
    details_->setText(lines.join('\n'));
    if (details_->property("runId").toString()!=key) {
        details_->setProperty("runId",key);
        detailsScroll_->verticalScrollBar()->setValue(0);
        detailsScroll_->horizontalScrollBar()->setValue(0);
    }
}

void NativeQueueDialog::state(const QString& phase,const QString& message,const QString& error)
{
    phase_=phase;
    if (phase=="idle" || phase=="accepted" || phase=="rejected") pending_={};
    setProperty("commandState",phase);
    setProperty("errorCode",error);
    setProperty("revision",pending_.value("revision").toString());
    setProperty("amplitude",pending_.value("amplitude").toVariant());
    notice_->setText(message);
    notice_->setVisible(!message.isEmpty());
    controls();
}

void NativeQueueDialog::rejectCommand(const QString& code)
{
    state("rejected",local("Команда отклонена. ","Request rejected. ")+reason(code),code);
}

void NativeQueueDialog::prepare()
{
    if (!connected_ || !pending_.isEmpty()) return;
    const auto snapshot=inspect_();
    if (!snapshot.value("ok").toBool()) return rejectCommand(snapshot.value("error").toString());
    const auto channels=snapshot.value("channels").toArray();
    if (channels.size()!=1) return rejectCommand("unsupported_model");
    const auto first=channels.at(0).toObject();
    const auto amplitude=first.value("amplitude");
    if (!designer::validNumber(amplitude)) return rejectCommand("unsupported_model");
    QString error;
    if (!FixedFig5Stimulus{amplitude.toDouble()}.valid(error)) return rejectCommand("invalid_amplitude");
    pending_={{"action","submit"},{"experiment","project:variant:Fig5"},{"command",uuid()},
              {"paused",interactive_->isChecked() || paused_->isChecked()},{"id",presence_.id()},
              {"pid",QString::number(QCoreApplication::applicationPid())},
              {"project",snapshot.value("project")},{"revision",snapshot.value("revision")},
              {"channel",first.value("channel")},{"amplitude",amplitude}};
    if (interactive_->isChecked()) pending_.insert("mode","interactive");
    if (!designer::validSubmission(pending_)) return rejectCommand("instance_unavailable");
    const auto dirty=snapshot.value("dirty").toBool() ? local("есть несохранённые правки","unsaved changes")
                                                        : local("без правок","no unsaved changes");
    // Interpolate the user-controlled label last. QLabel is always plain text.
    state("confirm",local("Канал 0 · амплитуда %1 · %2\nРедакция %3 · проект %4",
                          "Channel 0 · amplitude %1 · %2\nRevision %3 · project %4")
                    .arg(QString::number(amplitude.toDouble(),'g',17),dirty,
                         snapshot.value("revision").toString(),snapshot.value("label").toString()));
}

void NativeQueueDialog::control(const QString& action)
{
    if (!connected_ || refreshing_ || !pending_.isEmpty()) return;
    const auto row=selection();
    const auto id=row.value("id").toString();
    if (!designer::validId(id)) return;
    if (awaitingSchedule(row)) return rejectCommand("schedule_pending");
    pending_={{"action",action},{"command",uuid()},{"id",id}};
    if (action=="stimulate") {
        if (row.contains("replayOf")) return rejectCommand("replay_read_only");
        int tick;
        double amplitude;
        if (!interactive(row)) return rejectCommand("interactive_only");
        if (row.value("state")!="paused" || stimulusId_!=id) return rejectCommand("invalid_transition");
        if (row.value("scheduled").toInt()>=scheduleLimit) return rejectCommand("schedule_full");
        if (!stimulusValues(row,tick,amplitude)) return rejectCommand("invalid_stimulus");
        pending_.insert("tick",tick);
        pending_.insert("amplitude",amplitude);
    }
    if (action=="cancel") {
        state("cancel",local("Отменить расчёт №%1? Будут сохранены только полученные отсчёты.",
                             "Cancel run %1? Only samples already produced will be kept.").arg(id));
        return;
    }
    send();
}

void NativeQueueDialog::send()
{
    if (!connected_ || phase_=="sending" || pending_.isEmpty()) return;
    ++generation_;
    polling_=false;
    state("sending",local("Ожидаем подтверждения диспетчера…","Waiting for dispatcher acknowledgement…"));
    const QJsonObject envelope{{"action","window"},{"owner",owner_},{"machine",machine_},{"request",pending_}};
    dispatch(this,endpoint_,compact(envelope),[this](const QByteArray& status,const QByteArray& bytes) {
        const auto reply=QJsonDocument::fromJson(bytes).object();
        const auto id=reply.value("id").toString();
        const auto action=pending_.value("action").toString();
        const auto error=reply.value("error").toString();
        if (status=="200 OK" && reply.size()==2 && reply.value("ok")==true && designer::validId(id) &&
            (action=="submit" || (action=="replay" && pending_.value("replayOf")!=id) ||
             pending_.value("id")==id)) {
            focusId_=id;
            setProperty("acceptedId",id);
            // The acknowledgement contains no counters. Wait for a fresh list
            // before acting on the selected run, even if it was paused before.
            refreshing_=true;
            if (action=="stimulate") {
                stimulusId_.clear();
                state("accepted",describe(pending_)+local(" · принято диспетчером"," · accepted by dispatcher"));
            } else {
                state("accepted",action=="submit" || action=="replay"
                    ? local("Диспетчер принял расчёт №%1. Следите за состоянием в очереди.",
                            "Run %1 was accepted. Check its state in the queue.").arg(id)
                    : local("Команда для расчёта №%1 принята. Проверьте текущее состояние в очереди.",
                            "Command accepted for run %1. Check the current state in the queue.").arg(id));
            }
        } else if (status=="409 Conflict" && reply.size()==2 && reply.value("ok")==false &&
                   !error.isEmpty() && error!="submission_pending" && error!="outcome_unknown") {
            if (error=="workspace_changed") online(false,reason(error));
            if (error=="schedule_pending" || error=="schedule_late" || error=="schedule_full" ||
                error=="invalid_transition" || error=="replay_unavailable" || error=="replay_changed" ||
                error=="replay_read_only") refreshing_=true;
            rejectCommand(error);
        } else {
            online(false,local("Проверка соединения…","Checking connection…"));
            state("unknown",describe(pending_)+"\n"+local("Ответ не получен. Повторите ту же команду после подключения. Прекращение ожидания не отменяет расчёт.",
                                  "No reply. Retry the same command after reconnecting. Stopping the wait does not cancel a run."));
        }
        poll();
    });
}

} // namespace

void installNativeQueue(QMainWindow& host, DesktopPresence& presence, Inspect inspect)
{
    auto* menu=host.findChild<QMenu*>("menuCalculate");
    if (!menu) return;
    menu->addSeparator();
    auto* action=menu->addAction(local("Фоновые расчёты…","Background runs…"));
    action->setObjectName("nmBackgroundQueue");
    run_help::topic("queue",{action});
    QObject::connect(action,&QAction::triggered,&host,
        [&host,&presence,inspect=std::move(inspect),dialog=QPointer<NativeQueueDialog>{}]() mutable {
            if (!dialog) dialog=new NativeQueueDialog(host,presence,inspect);
            dialog->showNormal();
            dialog->raise();
            dialog->activateWindow();
        });
}

} // namespace NMSDK::portal
