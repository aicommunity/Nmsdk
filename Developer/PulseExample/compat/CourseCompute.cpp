#include "ComputeConfig.h"
#include "CourseProtocol.h"
#include <QCommandLineParser>
#include <QCoreApplication>
#include <QDir>
#include <QElapsedTimer>
#include <QFileInfo>
#include <QLockFile>
#include <QProcess>
#include <QTemporaryDir>
#include <QTimer>
#include <cstdio>

namespace NMSDK::portal::course {
namespace {
constexpr int processBudget = 11000;
static_assert(processBudget < network::lifetimeMs, "allow time to return the receipt");

class CourseService final : public QObject {
    const QString workspace_, engine_, engineHash_, machine_;
    const QMap<QString,QByteArray> files_;
    QJsonObject request_;
    QString folder_, command_;
    network::Answer answer_;
    std::unique_ptr<QTemporaryDir> work_;
    QProcess process_;
    QTimer deadline_;
    QElapsedTimer elapsed_;
    QByteArray diagnostics_;
    bool running_ = false, timedOut_ = false, overflow_ = false;

    QString changed() const {
        for (auto it=files_.cbegin(); it!=files_.cend(); ++it)
            if (readLimited(work_->filePath("Example01/"+it.key()),65536)!=it.value()) return "project_changed";
        if (fileDigest(program())!=engineHash_ || fileDigest(engine_)!=engineHash_) return "engine_changed";
        return {};
    }
    bool expired() const { return timedOut_ || elapsed_.elapsed()>=processBudget; }

    QString program() const {
        return work_->filePath("local/runtime/Release/"+QFileInfo(engine_).fileName());
    }

    bool prepare() {
        work_ = std::make_unique<QTemporaryDir>(folder_+"/private-XXXXXX");
        if (!work_->isValid()) return false;
        for (const auto* child : {"local/runtime/Release","Example01","profile","tmp"})
            if (!QDir(work_->path()).mkpath(child)) return false;
        QString error;
        for (auto it=files_.cbegin(); it!=files_.cend(); ++it)
            if (!atomicWrite(work_->filePath("Example01/"+it.key()),it.value(),error)) return false;
        if (!QFile::copy(engine_,program())) return false;
        auto env = QProcessEnvironment::systemEnvironment();
        for (const auto* name : {"HOME","USERPROFILE","APPDATA","LOCALAPPDATA","XDG_CONFIG_HOME",
                                 "XDG_DATA_HOME","XDG_CACHE_HOME"})
            env.insert(name,work_->filePath("profile"));
        for (const auto* name : {"TEMP","TMP","TMPDIR"}) env.insert(name,work_->filePath("tmp"));
        for (const auto* name : {"PATH","LD_LIBRARY_PATH"}) {
            const auto prior = env.value(name);
            env.insert(name,QFileInfo(engine_).absolutePath()+(prior.isEmpty()?QString():QDir::listSeparator()+prior));
        }
        env.remove("RDK_LOG_JSON_PATH");
        env.insert("QT_QPA_PLATFORM","offscreen");
        env.insert("NMSDK_TRAINING_LANGUAGE","en");
        process_.setProcessEnvironment(env);
        process_.setWorkingDirectory(QFileInfo(program()).absolutePath());
        process_.setStandardInputFile(QProcess::nullDevice());
        return true;
    }

    void finish(QJsonObject receipt) {
        deadline_.stop();
        QString error;
        if (!validResponse(request_,receipt) ||
            !atomicWrite(folder_+"/receipt.json",compact(receipt),error) ||
            readLimited(folder_+"/receipt.json",8192)!=compact(receipt))
            receipt=refusal(command_,"storage_failed");
        auto reply = std::move(answer_);
        answer_ = {};
        command_.clear();
        work_.reset();
        reply(compact(receipt));
    }

    void reject(const QString& code) { finish(refusal(command_,code)); }

    void readOutput() {
        const auto block = process_.readAllStandardOutput();
        if (block.size()>131072-diagnostics_.size()) {
            overflow_=true;
            if (process_.state()==QProcess::Running) process_.kill();
        } else diagnostics_.append(block);
    }

    void startStage(bool calculate) {
        running_=calculate;
        diagnostics_.clear();
        const auto project = work_->filePath("Example01/project.ini");
        const QStringList check{"--check-config",project};
        const QStringList run{"--config",project,"--start-calc","--calc-time","0.024","--exit-after-calc"};
        process_.start(program(),calculate?run:check);
    }

    void finishedStage(int code, QProcess::ExitStatus exit) {
        if (!answer_) return;
        readOutput();
        if (expired()) return reject("console_timeout");
        if (overflow_ || exit!=QProcess::NormalExit) return reject(running_?"calculation_failed":"preflight_failed");
        if (const auto error=changed(); !error.isEmpty()) return reject(error);
        if (!running_) {
            if (QFileInfo::exists(work_->filePath("Example01/StatisticLog"))) return reject("preflight_failed");
            if (code==1 && diagnostics_.contains("Class 'NCoursePulse' does not exist in storage"))
                return reject("missing_component");
            if (code!=0 || !diagnostics_.contains("Configuration is VALID") ||
                diagnostics_.contains("NCoursePulse::fail")) return reject("preflight_failed");
            // Do not start a new child in QProcess's finished callback.
            QTimer::singleShot(0,this,[this] {
                if (!answer_) return;
                if (const auto error=changed(); !error.isEmpty()) return reject(error);
                if (expired()) return reject("console_timeout");
                startStage(true);
            });
            return;
        }
        if (code!=0) return reject("calculation_failed");
        const auto rows = parse(readLimited(work_->filePath("Example01/StatisticLog/Stimulus.Output.txt"),8192));
        if (rows.isEmpty()) return reject("invalid_trace");
#ifdef Q_OS_WIN
        const auto platform = QStringLiteral("Windows");
#else
        const auto platform = QStringLiteral("Linux");
#endif
        finish(success(request_,rows,platform,QString::fromLatin1(qVersion())));
    }

public:
    CourseService(const QString& workspace,const QString& console,const QString& machine)
        : workspace_(workspace),engine_(console),engineHash_(fileDigest(console)),machine_(machine),files_(example()) {
        process_.setProcessChannelMode(QProcess::MergedChannels);
        deadline_.setSingleShot(true);
        deadline_.setTimerType(Qt::PreciseTimer);
        connect(&deadline_,&QTimer::timeout,this,[this] {
            timedOut_=true;
            if (process_.state()!=QProcess::NotRunning) process_.kill();
        });
        connect(&process_,&QProcess::readyReadStandardOutput,this,[this]{readOutput();});
        connect(&process_,&QProcess::errorOccurred,this,[this](QProcess::ProcessError e) {
            if (answer_ && e==QProcess::FailedToStart)
                reject(expired()?"console_timeout":running_?"calculation_failed":"preflight_failed");
        });
        connect(&process_,qOverload<int,QProcess::ExitStatus>(&QProcess::finished),
                this,&CourseService::finishedStage);
    }

    bool ready() const { return files_.size()==5 && !engineHash_.isEmpty(); }

    void receive(const QString& principal,const QByteArray& data,network::Answer answer) {
        auto body = QJsonDocument::fromJson(data).object();
        const QString command = body.value("command").toString();
        const auto fail = [&](const QString& code) {
            answer(compact(refusal(designer::validUuid(command)?command:QString(),code)));
        };
        if (compact(body)!=data) return fail("invalid_request");
        const auto error = validate(body,machine_,principal,engineHash_);
        if (!error.isEmpty()) return fail(error);
        const bool status = body.value("action")=="coursePulseStatus";
        body.insert("action","coursePulse");
        const auto folder = workspace_+"/pulse-"+command;
        const QFileInfo info(folder);
        if (info.exists() || info.isSymLink()) {
            if (!info.isDir() || info.isSymLink() || info.isJunction() ||
                readLimited(folder+"/request.json",4096)!=compact(body)) return fail("command_conflict");
            if (command==command_) return fail("busy");
            const auto bytes = readLimited(folder+"/receipt.json",8192);
            const auto result = QJsonDocument::fromJson(bytes).object();
            if (bytes!=compact(result) || !validResponse(body,result)) return fail("outcome_unknown");
            return answer(bytes);
        }
        if (status) return fail("unknown_command");
        if (answer_) return fail("busy");
        if (fileDigest(engine_)!=engineHash_) return fail("engine_changed");
        QString why;
        if (!QDir().mkdir(folder) || !atomicWrite(folder+"/request.json",compact(body),why))
            return fail("storage_failed");
        command_=command;
        answer_=std::move(answer);
        folder_=folder;
        request_=body;
        timedOut_=overflow_=false;
        if (!prepare()) return reject("storage_failed");
        if (const auto error=changed(); !error.isEmpty()) return reject(error);
        elapsed_.start();
        deadline_.start(processBudget);
        startStage(false);
    }
};
} // namespace
} // namespace NMSDK::portal::course

using namespace NMSDK::portal;
using namespace NMSDK::portal::course;

int main(int argc, char** argv) {
    QCoreApplication app(argc,argv);
    QCommandLineParser parser;
    parser.setApplicationDescription("NeuroModeler Developer. Fixed CoursePulse / Example01.");
    parser.addHelpOption();
    parser.addOptions({{"serve","Serve the approved lesson."},{"run","Request one run."},
        {"status","Read a receipt without starting a run."},{"config","Local configuration.","file"},
        {"workspace","Private service folder.","directory"},{"console","Locally approved console.","file"},
        {"server","Configured server name.","id"},{"command","Canonical UUID.","id"},
        {"out","Write to a new report file.","file"}});
    parser.process(app);
    const auto server = parser.isSet("serve");
    const auto status = parser.isSet("status");
    if (int(server)+int(status)+int(parser.isSet("run"))!=1 || !parser.positionalArguments().isEmpty())
        return 2;
    const QStringList keys = server ? QStringList{"serve","config","workspace","console"}
        : QStringList{status?"status":"run","config","server","command","out"};
    if (parser.optionNames().size()!=keys.size()) return 2;
    for (const auto& key : keys) if (!parser.isSet(key)) return 2;
    if (server) {
        network::Service local;
        const auto folder=QFileInfo(parser.value("workspace"));
        const auto console=QFileInfo(parser.value("console"));
        if (!network::serverSettings(parser.value("config"),local) ||
            !folder.isAbsolute() || !folder.isDir() || folder.isSymLink() || folder.isJunction() ||
            folder.canonicalFilePath().isEmpty() || QDir(folder.canonicalFilePath()).isRoot() ||
            !console.isAbsolute() || !console.isFile() || !console.isExecutable()) return 2;
        const auto workspace=folder.canonicalFilePath();
        QLockFile lock(workspace+"/course-pulse.lock");
        lock.setStaleLockTime(0);
        if (!lock.tryLock(0)) return 2;
        CourseService service(workspace,console.canonicalFilePath(),local.machine);
        network::Transport transport;
        if (!service.ready() || !transport.listen(local.identity,local.address,local.port,local.members,
            [&service](const QString& principal,const QByteArray& query,network::Answer reply) {
                service.receive(principal,query,std::move(reply));
            })) return 2;
        std::printf("READY %u\n",unsigned(transport.port()));
        std::fflush(stdout);
        return app.exec();
    }

    network::Identity identity;
    QHash<QString,network::Peer> peers;
    QJsonObject directory;
    network::Transport transport;
    const auto command=parser.value("command");
    const auto name=parser.value("server");
    QFile output(parser.value("out"));
    if (!network::clientSettings(parser.value("config"),identity,peers,directory) ||
        !peers.contains(name) || !designer::validUuid(command) || example().isEmpty() ||
        !transport.client(identity) || !QFileInfo(output).isAbsolute() ||
        !output.open(QIODevice::WriteOnly | QIODevice::NewOnly)) return 2;
    const auto peer=peers.value(name);
    const auto query=request(command,peer.machine,peer.member,peer.engine,status);
    QTimer::singleShot(0,&app,[&] {
        transport.send(peer.destination,compact(query),[&](network::Failure failure,QByteArray bytes,bool sent) {
            const auto result=QJsonDocument::fromJson(bytes).object();
            if (failure!=network::Failure::None || bytes!=compact(result) || !validResponse(query,result)) {
                std::fprintf(stderr,"%s\n",sent && !status ? "outcome_unknown" : "no verified response");
                app.exit(3);
                return;
            }
            if (output.write(bytes)!=bytes.size() || !output.flush()) { app.exit(4); return; }
            if (result.value("ok")!=true) {
                if (result.value("error")=="missing_component")
                    std::fprintf(stderr,"NCoursePulse is missing. Calculation was not started.\n");
                else std::fprintf(stderr,"%s\n",qPrintable(result.value("error").toString()));
                app.exit(1);
            } else {
                std::printf("Completed 24 ticks at 1000 Hz. All samples verified.\n");
                app.exit(0);
            }
        });
    });
    return app.exec();
}
