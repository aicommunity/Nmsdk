#include "NativeQueueDialog.h"

#include "DesktopPresence.h"
#include "DesktopPresence.protocol.h"
#include "PortalBridge.h"
#include "RunFiles.h"
#include "ScenarioLauncher.h"

#include <QDateTime>
#include <QFileDialog>
#include <QHeaderView>
#include <QJsonDocument>
#include <QSignalBlocker>
#include <QTableWidget>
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

QString describe(const QJsonObject& pending)
{
    const auto action=pending.value("action").toString();
    if (action=="submit")
        return local("Запуск Fig5 · амплитуда %1 · редакция %2","Submit Fig5 · amplitude %1 · revision %2")
            .arg(QString::number(pending.value("amplitude").toDouble(),'g',17),
                 pending.value("revision").toString());
    const auto title=action=="cancel" ? local("Отмена","Cancel") :
                     action=="pause" ? local("Пауза","Pause") : local("Продолжение","Resume");
    return title+local(" · расчёт №"," · run ")+pending.value("id").toString();
}

QString reason(const QString& code)
{
    if (code=="revision_conflict" || code=="channel_changed" || code=="project_changed")
        return local("Редакция или канал изменились. Прочитайте параметры заново.",
                     "The revision or channel changed. Read the parameters again.");
    if (code=="no_project") return local("Откройте проект Fig5.","Open a Fig5 project.");
    if (code=="calculation_active" || code=="editor_busy")
        return local("Остановите расчёт в окне и завершите редактирование.",
                     "Stop the in-app calculation and finish editing.");
    if (code=="invalid_amplitude")
        return local("Для Fig5 нужна амплитуда от 0 до 1.","Fig5 requires an amplitude between 0 and 1.");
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
            row.value("diagnostic").toString().size()>250 ||
            !QDateTime::fromString(row.value("created").toString(),Qt::ISODateWithMs).isValid()) return false;
        ids.insert(id);
        if (row.value("experiment")=="neuron:variant:Fig5") {
            if (row.contains("source") || row.contains("initiatedBy")) return false;
        } else {
            const auto source=row.value("source").toObject();
            const auto amplitude=source.value("amplitude").toDouble(-1);
            if (row.value("experiment")!="project:variant:Fig5" ||
                (row.contains("initiatedBy") && row.value("initiatedBy")!="window") ||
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
                *confirmCancel_, *retry_, *forget_;
    QCheckBox* paused_;
    QLabel *link_, *notice_, *details_;
    QTableWidget* table_;
    QString workspace_, endpoint_, owner_, machine_, focusId_, phase_;
    QJsonObject pending_;
    QJsonArray rows_;
    quint64 generation_=0;
    bool connected_=false, polling_=false;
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
    layout->setSpacing(10);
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
    auto* group=new QGroupBox(local("Новый расчёт по снимку Fig5","New run from a Fig5 snapshot"),this);
    auto* options=new QVBoxLayout(group);
    options->addWidget(label(local(
        "Один канал · 8 кГц · 3 200 тактов. Изменять можно только амплитуду. После передачи в очередь окна можно закрыть.",
        "One channel · 8 kHz · 3,200 ticks. Only the amplitude may change. After submission you can close the windows.")));
    auto* start=new QHBoxLayout;
    prepare_=button("nmPrepare",local("Проверить параметры","Review parameters"));
    paused_=new QCheckBox(local("Начать с паузы","Start paused"),this);
    paused_->setObjectName("nmPaused");
    start->addWidget(prepare_);
    start->addWidget(paused_);
    start->addStretch();
    confirm_=button("nmConfirm",local("Запустить в фоне","Start in background"));
    start->addWidget(confirm_);
    options->addLayout(start);
    layout->addWidget(group);
    notice_=label({});
    notice_->setObjectName("nmQueueNotice");
    layout->addWidget(notice_);
    auto* actions=new QHBoxLayout;
    reject_=button("nmReject",local("Не отправлять","Do not send"));
    confirmCancel_=button("nmConfirmCancel",local("Подтвердить отмену","Confirm cancellation"));
    retry_=button("nmRetry",local("Повторить ту же команду","Retry same command"));
    forget_=button("nmForget",local("Прекратить ожидание","Stop waiting"));
    for (auto* widget:{reject_,confirmCancel_,retry_,forget_}) actions->addWidget(widget);
    actions->addStretch();
    layout->addLayout(actions);
    table_=new QTableWidget(0,5,this);
    table_->setObjectName("nmRuns");
    table_->setAccessibleName(local("Очередь и история","Queue and history"));
    table_->setHorizontalHeaderLabels({local("Номер расчёта","Run ID"),local("Инициатор","Initiator"),
        local("Амплитуда","Amplitude"),local("Состояние","State"),local("Такты","Ticks")});
    table_->setSelectionMode(QAbstractItemView::SingleSelection);
    table_->setSelectionBehavior(QAbstractItemView::SelectRows);
    table_->setEditTriggers(QAbstractItemView::NoEditTriggers);
    table_->verticalHeader()->hide();
    table_->horizontalHeader()->setSectionResizeMode(QHeaderView::ResizeToContents);
    table_->horizontalHeader()->setSectionResizeMode(3,QHeaderView::Stretch);
    table_->setAlternatingRowColors(true);
    table_->setShowGrid(false);
    layout->addWidget(table_,1);
    details_=label({});
    details_->setObjectName("nmRunDetails");
    layout->addWidget(details_);
    auto* commands=new QHBoxLayout;
    pause_=button("nmPause",local("Пауза","Pause"));
    resume_=button("nmResume",local("Продолжить","Resume"));
    cancel_=button("nmCancel",local("Отменить расчёт…","Cancel run…"));
    for (auto* widget:{pause_,resume_,cancel_}) commands->addWidget(widget);
    commands->addStretch();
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
    connect(prepare_,&QPushButton::clicked,this,[this] {prepare();});
    connect(table_,&QTableWidget::itemSelectionChanged,this,[this] {controls();});
    connect(confirm_,&QPushButton::clicked,this,[this] {
        if (phase_!="confirm") return;
        pending_.insert("paused",paused_->isChecked());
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
    connect(confirmCancel_,&QPushButton::clicked,this,[this] {if (phase_=="cancel") send();});
    connect(close,&QPushButton::clicked,this,&QDialog::hide);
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
    if (phase_=="confirm" || phase_=="cancel") state("idle");
    if (!endpoint_.isEmpty()) online(false,local("Проверка соединения…","Checking connection…"));
    QDialog::hideEvent(event);
}

void NativeQueueDialog::resetConnection()
{
    timer_.stop();
    ++generation_;
    polling_=false;
    workspace_.clear();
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
            if (phase_=="confirm" || phase_=="cancel") state("idle");
            online(false,reason("workspace_changed"));
            return;
        }
        owner_=owner;
        machine_=machine;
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
        const auto origin=row.value("initiatedBy")=="window" ? local("Проектировщик","Designer")
                                                            : local("Браузер","Browser");
        const QStringList values{id, origin,
            QString::number(source.value("amplitude").toDouble(1),'g',17),
            stateText(state),QStringLiteral("%1 / 3200").arg(row.value("ticks").toInt())};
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
    if (phase_=="cancel") {
        const auto row=selection();
        if (row.value("id")!=pending_.value("id") || !canCancel(row.value("state").toString()))
            state("idle",local("Состояние изменилось. Команда отмены не отправлена.",
                               "The state changed. No cancellation was sent."));
    }
}

QString NativeQueueDialog::runPath(const QString& id) const
{
    return QDir::toNativeSeparators(QDir(workspace_).filePath("runs/"+id));
}

void NativeQueueDialog::controls()
{
    const bool sending=phase_=="sending", unknown=phase_=="unknown";
    const bool confirm=phase_=="confirm", cancelling=phase_=="cancel";
    const bool locked=sending || unknown || confirm || cancelling;
    const bool ready=connected_ && !locked;
    path_->setReadOnly(locked);
    browse_->setEnabled(!locked);
    connect_->setEnabled(!locked && !path_->text().isEmpty());
    prepare_->setEnabled(ready && !presence_.id().isEmpty());
    paused_->setEnabled(ready || confirm);
    confirm_->setVisible(confirm);
    confirm_->setEnabled(connected_ && confirm);
    confirmCancel_->setVisible(cancelling);
    confirmCancel_->setEnabled(connected_ && cancelling);
    reject_->setVisible(confirm || cancelling);
    retry_->setVisible(unknown);
    retry_->setEnabled(connected_ && unknown);
    forget_->setVisible(unknown);
    table_->setEnabled(!cancelling && !sending && !unknown);
    const auto selected=selection();
    const auto status=selected.value("state").toString();
    pause_->setEnabled(ready && status=="running");
    resume_->setEnabled(ready && status=="paused");
    cancel_->setEnabled(ready && canCancel(status));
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
    details_->setText(created+" · "+origin+"\n"+runPath(selected.value("id").toString())+
                      (diagnostic.isEmpty() ? QString{} : "\n"+reason(diagnostic)));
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
              {"paused",paused_->isChecked()},{"id",presence_.id()},
              {"pid",QString::number(QCoreApplication::applicationPid())},
              {"project",snapshot.value("project")},{"revision",snapshot.value("revision")},
              {"channel",first.value("channel")},{"amplitude",amplitude}};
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
    if (!connected_ || !pending_.isEmpty()) return;
    const auto id=selection().value("id").toString();
    if (!designer::validId(id)) return;
    pending_={{"action",action},{"command",uuid()},{"id",id}};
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
            (action=="submit" || pending_.value("id")==id)) {
            focusId_=id;
            setProperty("acceptedId",id);
            state("accepted",action=="submit"
                ? local("Диспетчер принял расчёт №%1. Следите за состоянием в очереди.",
                        "Run %1 was accepted. Check its state in the queue.").arg(id)
                : local("Команда для расчёта №%1 принята. Проверьте текущее состояние в очереди.",
                        "Command accepted for run %1. Check the current state in the queue.").arg(id));
        } else if (status=="409 Conflict" && reply.size()==2 && reply.value("ok")==false &&
                   !error.isEmpty() && error!="submission_pending") {
            if (error=="workspace_changed") online(false,reason(error));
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
    QObject::connect(action,&QAction::triggered,&host,
        [&host,&presence,inspect=std::move(inspect),dialog=QPointer<NativeQueueDialog>{}]() mutable {
            if (!dialog) dialog=new NativeQueueDialog(host,presence,inspect);
            dialog->showNormal();
            dialog->raise();
            dialog->activateWindow();
        });
}

} // namespace NMSDK::portal
