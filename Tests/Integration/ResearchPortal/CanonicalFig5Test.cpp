#include "rdk_cpp_initdll.h"
#include "Application/UAppCore.h"
#include "Application/UEngineControl.h"
#include "Application/UServerTransportTcp.h"
#include "Application/UProjectDeployer.h"
#include "Engine/ProjectRevision.h"
#include "Engine/TProjectLoadDiagnostics.h"
#include "../../../App/ResearchPortal/CanonicalFig5.h"
#include "../../../App/ResearchPortal/RunFiles.h"

#include <QCoreApplication>
#include <QDir>
#include <QTemporaryDir>
#include <cmath>
#include <cstdio>
#include <stdexcept>

namespace {
using namespace NMSDK::portal;
using Core = RDK::UAppCore<RDK::UApplication, RDK::UEngineControl, RDK::UProject,
    RDK::UServerControl, RDK::UTestManager, RDK::URpcDispatcher, RDK::URpcDecoderInternal,
    RDK::URpcDecoderCommon, RDK::UServerTransportTcp, RDK::UProjectDeployer>;

void check(bool valid, const QString& why)
{
    if (!valid) throw std::runtime_error(why.toUtf8().constData());
}

std::string encoded(const QString& path)
{
    const auto bytes = path.toLocal8Bit();
    check(QString::fromLocal8Bit(bytes) == path,"Unrepresentable test path");
    return bytes.toStdString();
}

// Use the worker's independently pinned input set. Open only disposable
// copies, so even the RDK project log cannot touch the shipped Fig5.
void exercise(const QString& input, const QTemporaryDir& workspace)
{
    const auto exe = QCoreApplication::applicationFilePath();
    const auto frozen = workspace.filePath("1");
    ExperimentRecord approved;
    approved.run = {1,2,{5,1},{3,4},Interface::Browser,Execution::Background,ExperimentMode::Fixed,{}};
    approved.initial.experiment = "neuron:variant:Fig5";
    approved.initial.publication = "neuron:publication:2022";
    approved.channels = {{1,8000.,{},3200}};
    QString error;
    if (!createJob(frozen,input,exe,approved,error) || !loadJob(frozen,approved,error)) check(false,error);

    Core core;
    auto& app = core.application;
    app.SetWorkDirectory(encoded(workspace.path() + '/'));
    check(core.Init(encoded(exe),encoded(workspace.filePath("Fixture.ini")),
                    encoded(workspace.filePath("EventsLog/")),"CanonicalFig5",0,nullptr) == 0 &&
          app.IsInit(),"Cannot initialize RDK");
    core.startProjectName.clear();
    core.autoexecLastProjectFlag = core.autoStartProjectFlag = core.serverAutostartFlag = 0;
    check(core.PostInit() == 0 && !app.GetProjectOpenFlag(),"Unexpected project at startup");

    // Mutate only the input bytes of a fresh fixture, never a live property.
    const auto verify = [&](const QString& name, double amplitude, bool expected) {
        const auto dir = workspace.filePath(name);
        check(QDir().mkdir(dir),name);
        for (const auto* file : {"project.ini","README.md","Interface.xml","Model_00.xml","Parameters_00.xml"}) {
            const auto part = QString::fromLatin1(file);
            auto bytes = readLimited(frozen + "/snapshot/" + part,1024 * 1024);
            check(!bytes.isEmpty(),part);
            const auto once = [&](const QByteArray& from, const QByteArray& to) {
                check(bytes.count(from) == 1,name + ": missing mutation in " + part);
                bytes.replace(from,to);
            };
            const bool model = part == "Model_00.xml";
            if (model || part == "Parameters_00.xml") {
                if (amplitude != 1.)
                    once(">1</Amplitude>",">" + QByteArray::number(amplitude,'g',17) + "</Amplitude>");
                if (name == "gain") once(">0.3</Gain>",">0.25</Gain>");
                if (name == "one-ulp" && !model) once(">0.3</Gain>",">0.30000000000000004</Gain>");
                if (name == "recorder") once(">0</NumSkipSteps>",">1</NumSkipSteps>");
                if (name == "wiring" && model) {
                    const QByteArray link =
                        "<Connector Type=\"ULinkSide\" Index=\"-1\" Name=\"InputMatrixData\">Recorder</Connector>";
                    check(bytes.count(link) == 3,"Unexpected recorder topology");
                    bytes.remove(bytes.indexOf(link),link.size());
                }
                if (name == "foreign") bytes.replace("Recorder","OtherRecorder");
                if (name == "crlf") bytes.replace("\r\n","\n").replace("\n","\r\n");
            }
            if (!atomicWrite(dir + '/' + part,bytes,error)) check(false,error);
        }
        RDK::TProjectLoadDiagnostics report;
        check(app.OpenProject(encoded(dir + "/project.ini"),&report) && app.GetProjectOpenFlag() &&
              report.isValid && report.channelsLoaded == 1 && report.errors.empty() &&
              report.missingFiles.empty() && app.GetNumChannels() == 1 &&
              Core_GetSelectedChannelIndex() == 0 && !app.GetProjectConfig().ProjectAutoSaveFlag,
              name + ": cannot open test project");
        const auto before = fig5ModelDigest();
        const auto time = MModel_GetDoubleTime(0);
        const auto edits = RDK::ProjectRevision::edits();
        const auto opening = RDK::ProjectRevision::opening();
        check(!before.isEmpty() && checkFig5Model({amplitude},error),
              name + ": ordinary stimulus check must pass");
        const bool ok = canonicalFig5({amplitude},error);
        std::printf("%s live=%s accepted=%d %s\n",qPrintable(name),qPrintable(before),int(ok),qPrintable(error));
        check(ok == expected && error.isEmpty() == ok,name + ": unexpected decision " + error);
        if (expected && amplitude == 1.)
            check(before.toLatin1() == canonical_fig5::reference(),name + ": raw reference mismatch");
        if (!expected)
            check(error.contains(before),name + ": mismatched model not identified");
        check(!canonicalFig5({std::nextafter(amplitude,amplitude == 1. ? 0. : 1.)},error) &&
              !error.isEmpty(),name + ": different requested amplitude accepted");
        check(time == MModel_GetDoubleTime(0) && before == fig5ModelDigest() &&
              edits == RDK::ProjectRevision::edits() && opening == RDK::ProjectRevision::opening(),
              name + ": validation changed the live model");
        check(app.CloseProject(),name + ": cannot close project");
    };
    verify("original",1.,true);
    verify("crlf",1.,true);
    verify("off",0.,true);
    verify("half",0.5,true);
    verify("fraction",std::nextafter(1.,0.),true);
    verify("scientific",1.25e-8,true);
    verify("gain",1.,false);
    verify("one-ulp",1.,false);
    verify("wiring",1.,false);
    verify("recorder",1.,false);
    verify("foreign",1.,false);
    if (!loadJob(frozen,approved,error)) check(false,error);
}
} // namespace

int main(int argc, char** argv)
{
    QCoreApplication app(argc,argv);
    const auto args = app.arguments();
    if (args.size() != 2 || !QDir::isAbsolutePath(args[1])) return 2;
    const auto previous = QDir::currentPath();
    QTemporaryDir workspace;
    if (!workspace.isValid() || !QDir::setCurrent(workspace.path())) return 2;
    try {
        exercise(args[1],workspace);
        check(QDir::setCurrent(previous),"Cannot restore working directory");
        std::printf("CanonicalFig5Test passed (Qt %s)\n",qVersion());
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr,"%s\n",e.what());
    } catch (...) {
        std::fprintf(stderr,"Unexpected RDK exception\n");
    }
    QDir::setCurrent(previous);
    return 1;
}
