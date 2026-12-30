#include "DesignerCommands.h"

#include "DesktopPresence.protocol.h"
#include "../ResearchPortal/Fig5Model.h"
#include "UGEngineControlWidget.h"
#include "../../Rdk/Core/Application/UEngineControlThread.h"
#include "../../Rdk/Core/Engine/ProjectRevision.h"
#include "../../Rdk/Deploy/Include/rdk_cpp_initdll.h"

#include "SavedProjectReview.h"
#include "../../Rdk/Core/Application/ProjectDisk.h"
#include <QCoreApplication>
#include <QDir>
#include <QFileInfo>
#include <QScopedValueRollback>
#include <QStandardPaths>
#include <QThread>
#include <algorithm>
#include <cstdint>
#include <deque>
#include <optional>
#include <vector>

namespace NMSDK::portal {
namespace {
QString uuid() { return QUuid::createUuid().toString(QUuid::WithoutBraces); }

QJsonObject failure(const QString& code)
{
    return {{"ok",false},{"error",code}};
}

// A pointer by itself is not a native identity. The observation outlives
// deletion, so the allocator can safely reuse an old address.
struct Watched {
    const RDK::UModule* pointer = nullptr;
    RDK::UModuleLifecycleObservation life;
    explicit Watched(const RDK::UModule* module = nullptr) : pointer(module)
    {
        if (module) life = module->ObserveLifecycle();
    }
    bool owns(const RDK::UModule* module) const
    {
        return module ? life.IsAlive() && pointer == module : !pointer;
    }
    bool matches(const Watched& current) const
    {
        return owns(current.pointer) && (!pointer || life.IsCurrent());
    }
};

struct Channel {
    QString id;
    Watched engine, model, component;
    std::optional<double> amplitude;

    bool unchanged(const Channel& current) const
    {
        return engine.matches(current.engine) && model.matches(current.model)
               && component.matches(current.component) && amplitude == current.amplitude;
    }
};

// Resolve the stored root-relative address afresh with the indicated channel
// locked. Never interpret a browser string as an RDK expression or XML.
struct Target {
    Channel row;
    RDK::UVBaseDataProperty<double>* field = nullptr;
    explicit Target(RDK::UEngine* engine)
    {
        row.engine = Watched(engine);
        auto* model = engine->GetModel();
        row.model = Watched(model);
        if (!model) return;
        const auto component = model->GetComponentL("PGenerator",true);
        if (!component || component->GetCompClassName() != "NPGenerator") return;
        row.component = Watched(component.Get());
        const auto property = component->FindProperty("Amplitude");
        auto* value = dynamic_cast<RDK::UVBaseDataProperty<double>*>(property.Get());
        if (!value || value->GetType() != ::ptPubParameter || value->IsConnected() ||
            value->UsesExternalDataSource()) return;
        const double current = value->GetData();
        if (!std::isfinite(current)) return;
        row.amplitude = current;
        field = value;
    }
};

// The browser supplies a command UUID, never a path. Create the parent
// only after checking that it is outside the source project. ProjectSnapshot
// reserves the leaf under its directory lock and refuses existing contents.
QByteArray copyPath(const RDK::UApplication& app,const QString& name)
{
    auto root=QDir::fromNativeSeparators(qEnvironmentVariable("NMSDK_PORTAL_COPIES"));
    if (root.isEmpty()) {
        root=QStandardPaths::writableLocation(QStandardPaths::DocumentsLocation);
        if (root.isEmpty()) return {};
        root+="/NeuroModeler/Copies";
    }
    if (!QDir::isAbsolutePath(root) || root.startsWith("//")) return {};
    root=QDir::cleanPath(root);
    if (QDir(root).isRoot()) return {};
    const auto source=QFileInfo(QString::fromLocal8Bit(app.GetProjectPath().c_str())).canonicalFilePath();
    if (source.isEmpty()) return {};
    for (QString path=root;;) {
        const QFileInfo dir(path);
        if (dir.isSymLink() || dir.isJunction() ||
            (dir.exists() && (!dir.isDir() || dir==QFileInfo(source)))) return {};
        if (QDir(path).isRoot()) break;
        const auto parent=dir.absolutePath();
        if (parent==path) return {};
        path=parent;
    }
    const auto folder=QDir(root).filePath(name);
    if (QFileInfo::exists(folder) || !QDir().mkpath(root)) return {};
    const auto path=folder+"/project.ini";
    const auto encoded=path.toLocal8Bit();
    return QString::fromLocal8Bit(encoded)==path?encoded:QByteArray();
}

struct Receipt {
    QJsonObject request, reply;
};

bool stopped(RDK::UApplication& app, int i)
{
    auto* thread = app.GetEngineControl()->GetEngineThread(i);
    return thread && !thread->IsCalcStarted() && thread->WaitForCalculationComplete(0) &&
           app.CheckCalcState(i) == RDK::UEngineControl::csStopped;
}
} // namespace

struct DesignerCommands::State {
    std::uint64_t opening = 0, edits = 0;
    QString project, revision;
    std::string folder, file;
    QByteArray signature;
    bool dirty = false;
    std::vector<Channel> channels;
    std::deque<Receipt> recent;
    bool active=false;

    QString inspect(UGEngineControlWidget& host, RDK::UApplication& app)
    {
        namespace rev = RDK::ProjectRevision;
        if (!app.GetProjectOpenFlag()) return "no_project";
        if (host.calculationScheduled()) return "calculation_active";
        if (host.hasPendingEditor()) return "editor_busy";
        const int count = app.GetNumChannels();
        if (count > 128) return "too_many_channels";
        const auto& config = app.GetProjectConfig();
        if (count < 1 || config.NumChannels != count || int(config.ChannelsConfig.size()) != count)
            return "unavailable";
        const auto session = rev::opening(), before = rev::edits();
        const bool changedProject = project.isEmpty() || opening != session ||
                                    folder != app.GetProjectPath() || file != app.GetProjectFileName();
        bool changed = changedProject || edits != before || int(channels.size()) != count;
        std::vector<Channel> next;
        next.reserve(count);
        for (int i=0; i<count; ++i) {
            if (!stopped(app,i)) return "calculation_active";
            if (!MCore_IsChannelInit(i)) return "unavailable";
            const auto engine = RDK::GetEngineLock(i);
            if (!engine || engine->GetChannelIndex()!=i) return "unavailable";
            auto row = Target(engine.Get()).row;
            if (!changedProject) {
                for (const auto& previous:channels) {
                    if (previous.engine.owns(engine.Get())) {
                        row.id = previous.id;
                        break;
                    }
                }
            }
            if (row.id.isEmpty()) row.id = uuid();
            if (!changed && !channels[i].unchanged(row)) changed = true;
            next.push_back(std::move(row));
        }
        // Includes the model, public parameters, diagram and Watch documents.
        // Perform this work only on an explicit inspection of the selected GUI.
        const auto current = host.projectSignature();
        if (current.isEmpty() || rev::opening()!=session || rev::edits()!=before)
            return "unavailable";
        if (changedProject) project = uuid();
        if (changed || current != signature) revision = uuid();
        dirty = current != host.property("savedProjectSignature").toByteArray();
        signature = current;
        opening = session;
        edits = before;
        folder = app.GetProjectPath();
        file = app.GetProjectFileName();
        channels = std::move(next);
        return {};
    }

    QJsonObject snapshot(const QString& label) const
    {
        QJsonArray rows;
        for (const auto& row:channels) {
            const QJsonValue value = row.amplitude ? QJsonValue(*row.amplitude) : QJsonValue(QJsonValue::Null);
            rows.append(QJsonObject{{"channel",row.id},{"index",int(rows.size())},{"amplitude",value}});
        }
        return {{"ok",true},{"label",label},{"project",project},{"revision",revision},
                {"dirty",dirty},{"channels",rows}};
    }

    QJsonObject store(UGEngineControlWidget& host,RDK::UApplication& app,
                      const QString& label,const QJsonObject& request)
    {
        namespace files=RDK::project_files;
        namespace rev=RDK::ProjectRevision;
        if (request.value("revision")!=revision) return failure("revision_conflict");
        const auto operation=request.value("action");
        const auto command=request.value("command").toString();
        const bool copy=operation=="copy";
        const auto destination=copy?QStringLiteral("NM-")+command:QStringLiteral("original");
        const auto rows=snapshot(label).value("channels").toArray();
        const auto selected=Core_GetSelectedChannelIndex();
        if (selected<0 || selected>=rows.size()) return failure("unavailable");
        const auto destinationPath=copy?copyPath(app,destination):QByteArray();
        if (copy && destinationPath.isEmpty()) return failure("copy_unavailable");

        // No event loop or user confirmation under a project lock. Capture
        // all channel IDs, then verify the same live objects and the actual
        // files before RDK retires the recovery journal.
        const auto live=[&] {
            if (opening!=rev::opening() || edits!=rev::edits() || !app.GetProjectOpenFlag() ||
                app.GetProjectPath()!=folder || app.GetProjectFileName()!=file ||
                app.GetNumChannels()!=int(channels.size()) || host.hasPendingEditor() ||
                host.calculationScheduled() || selected!=Core_GetSelectedChannelIndex()) return false;
            for (int i=0;i<app.GetNumChannels();++i) {
                if (!stopped(app,i)) return false;
                const auto engine=RDK::GetEngineLock(i);
                if (!engine || !channels[i].engine.owns(engine.Get()) ||
                    !channels[i].unchanged(Target(engine.Get()).row)) return false;
            }
            return host.projectSignature()==signature && opening==rev::opening() && edits==rev::edits();
        };
        bool checked=false;
        stored::Proof proof;
        const files::SaveReview review=[&](const RDK::TProjectConfig& config,const auto& paths) {
            checked=true;
            return stored::Reader(paths,copy).verify(config,rows,selected,proof) && live();
        };
        if (!live()) return failure("revision_conflict");
        const bool saved=copy ? files::copyVerified(app,destinationPath.toStdString(),review)
                              : files::saveVerified(app,review);
        if (!saved) {
            const auto code=files::lastSaveStatus(app);
            if (code=="disk_conflict" || code=="busy") return failure(QString::fromStdString(code));
            return failure(checked?"verification_failed":"save_failed");
        }

        // Even a copy consumes the old revision. Once a receipt ages out,
        // re-sending the original request cannot write a second time.
        revision=uuid();
        if (!copy && live()) host.setProperty("savedProjectSignature",signature);
        return {{"ok",true},{"operation",operation},{"command",command},{"project",project},
                {"revision",request.value("revision")},{"destination",destination},
                {"sha256",proof.digest},{"files",proof.files},{"channels",rows},{"replayed",false}};
    }

    QJsonObject apply(UGEngineControlWidget& host, RDK::UApplication& app,
                      const QString& label, const QJsonObject& request)
    {
        namespace rev = RDK::ProjectRevision;
        const auto error = inspect(host,app);
        if (!error.isEmpty()) return failure(error);
        if (request.value("action")=="inspect") return snapshot(label);
        if (request.value("project")!=project) return failure("project_changed");
        if (designer::saveOperation(request.value("action"))) return store(host,app,label,request);
        const auto found = std::find_if(channels.begin(),channels.end(),[&](const Channel& row) {
            return row.id == request.value("channel").toString();
        });
        if (found==channels.end()) return failure("channel_changed");
        if (request.value("revision")!=revision) return failure("revision_conflict");
        const auto index = int(found-channels.begin());
        if (request.value("action")=="capture") {
            if (index!=0 || channels.size()!=1 || !found->amplitude) return failure("unsupported_model");
            const FixedFig5Stimulus stimulus{request.value("amplitude").toDouble()};
            QString reason;
            if (!stimulus.valid(reason)) return failure("invalid_amplitude");
            if (*found->amplitude!=stimulus.amplitude) return failure("revision_conflict");
            const auto& config=app.GetProjectConfig();
            const auto& channel=config.ChannelsConfig[0];
            if (config.CalcSourceTimeMode!=0 || channel.DefaultTimeStep!=8000 ||
                channel.GlobalTimeStep!=8000 || !channel.InitAfterLoad || !channel.ResetAfterLoad ||
                channel.CalculationMode!=1 || channel.MinInterstepsInterval!=0 ||
                channel.MaxCalculationModelTime!=0 || !channel.StatesFileName.empty() ||
                channel.UseIndTimeStepFlag || channel.FractionalModelTime ||
                !checkFig5Model(stimulus,reason)) return failure("unsupported_model");
            // Timing belongs to the environment, outside the serialized model.
            // Verify live settings as well as the project values before reset.
            {
                const auto environment=RDK::GetEnvironmentLock(0);
                if (!environment || !environment->IsInit() || environment->GetMaxCalcTime()!=0 ||
                    environment->GetUseIndTimeStepFlag() || environment->GetTime().GetFractionalModelTime())
                    return failure("unsupported_model");
            }
            {
                const auto model=RDK::GetModelLock(0);
                if (!model || model->GetTimeStep()!=8000) return failure("unsupported_model");
            }
            const auto fingerprint=fig5ModelDigest();
            if (fingerprint.isEmpty()) return failure("verification_failed");
            if (!inspect(host,app).isEmpty() || request.value("project")!=project ||
                request.value("revision")!=revision || channels.size()!=1 ||
                request.value("channel")!=channels.front().id) return failure("revision_conflict");
            return {{"ok",true},{"project",project},{"revision",revision},{"channel",channels.front().id},
                    {"command",request.value("command")},{"amplitude",stimulus.amplitude},
                    {"dirty",dirty},{"modelSha256",fingerprint}};
        }
        const auto desired = request.value("value").toDouble();
        {
            const auto engine = RDK::GetEngineLock(index);
            if (!engine || !found->engine.owns(engine.Get()) || engine->GetChannelIndex()!=index)
                return failure("channel_changed");
            if (!stopped(app,index) || host.calculationScheduled()) return failure("calculation_active");
            if (opening!=rev::opening()) return failure("project_changed");
            Target live(engine.Get());
            if (!found->unchanged(live.row) || edits!=rev::edits()) return failure("revision_conflict");
            if (!live.field) return failure("property_unavailable");
            // Invalidate even a command that fails after entering a component setter.
            rev::changed();
            live.field->SetData(desired);
            if (live.field->GetData()!=desired) return failure("verification_failed");
        }
        // Let normal Qt code read the value. No engine lock while refreshing views.
        host.refreshParameterEditor(index,QStringLiteral("PGenerator"));
        if (!inspect(host,app).isEmpty() || request.value("project")!=project ||
            index>=int(channels.size()) || request.value("channel")!=channels[index].id ||
            channels[index].amplitude!=desired)
            return failure("verification_failed");
        auto reply = snapshot(label);
        reply.insert("command",request.value("command"));
        reply.insert("applied",*channels[index].amplitude);
        reply.insert("replayed",false);
        return reply;
    }
};

DesignerCommands::DesignerCommands() : state_(std::make_unique<State>()) {}
DesignerCommands::~DesignerCommands() = default;

QJsonObject DesignerCommands::handle(UGEngineControlWidget& host, const QString& label,
                                     const QJsonObject& request)
{
    if (QThread::currentThread()!=host.thread() || !host.engineApplication() ||
        !designer::validLabel(label) || !designer::validCommand(request) ||
        !designer::matchesPid(request,QString::number(QCoreApplication::applicationPid())))
        return failure("unavailable");
    if (state_->active) return failure("editor_busy");
    QScopedValueRollback<bool> guard(state_->active,true);
    // Capture is a fresh read. Only the dispatcher can acknowledge a queued job.
    const auto command = request.value("action")=="capture" ? QString{} : request.value("command").toString();
    const bool lookup=request.value("action")=="receipt";
    auto original=request;
    if (lookup) {
        const auto operation=request.value("operation");
        original.remove("operation");
        original.insert("action",operation);
    }
    if (!command.isEmpty()) {
        for (const auto& prior:state_->recent) {
            if (prior.request.value("command")!=command) continue;
            if (prior.request!=original) return failure("command_conflict");
            auto reply = prior.reply;
            if (reply.value("ok").toBool()) reply.insert("replayed",true);
            return reply;
        }
    }
    if (lookup) return failure("receipt_missing");
    QJsonObject result;
    try {
        result = state_->apply(host,*host.engineApplication(),label,request);
    } catch (...) {
        result = failure(command.isEmpty() ? "unavailable" : "verification_failed");
    }
    // Older accepted commands also carry a spent revision. Eviction can lose
    // an old acknowledgement but cannot make that old write valid again.
    if (!command.isEmpty()) {
        if (state_->recent.size()>=128) state_->recent.pop_front();
        state_->recent.push_back({request,result});
    }
    return result;
}

} // namespace NMSDK::portal
