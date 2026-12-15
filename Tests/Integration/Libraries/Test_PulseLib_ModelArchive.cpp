#include <gtest/gtest.h>
#include "TimeLearner/ModelArchive.h"
#include "TimeLearner/NativeRecognitionTrial.h"
#include "TimeLearner/NativeCalibrationAssessment.h"
#include "TimeLearner/NativeCalibrationProposal.h"
#include "TimeLearner/NativeCalibratedState.h"
#include "TimeLearner/NativePostTuneTransaction.h"
#include "TimeLearner/NativeRecognitionRawContext.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/TimeLearner/StorageProfiles.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseNeuron.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseMembrane.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseSynapse.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseChannel.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NConstGenerator.h"
#include "../Support/ConsoleLikeInit.h"
#include "../../../Rdk/Core/Utilities/Recording/ModelObjectStore.h"
#include "../../../Rdk/Core/Utilities/Recording/TraceSemanticReader.h"
#include "../../../App/NeuroModelerConsole/TimeLearnerRecording.h"
#include "../../../App/NeuroModelerConsole/TimeLearnerControllerRecording.h"
#include "../../../App/NeuroModelerConsole/TimeLearnerProbeEvidenceWriter.h"
#include "../../../App/NeuroModelerConsole/TimeLearnerRecognitionCapture.h"
#include "../../../Libraries/Rdk-BasicLib/Core/UStatistic.h"
#include <QJsonArray>
#include <QJsonDocument>
#include <QCryptographicHash>
#include <QFile>
#include <QFileInfo>
#include <QProcess>
#include <QProcessEnvironment>
#include <QTemporaryDir>
#include <sstream>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <fstream>

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;

template<class T> void StatisticInput(const UEPtr<UStatisticMatrix<T>>& node,int rows,int columns) {
    MDMatrix<T> matrix;matrix.Assign(rows,columns,T{});
    for(int r=0;r<rows;++r)for(int c=0;c<columns;++c) {
        const auto i=std::size_t(r)*columns+c;
        if constexpr(std::is_same_v<T,double>)matrix(r,c)=i?double(i)/20000.:-0.;
        else matrix(r,c)=i%2?std::numeric_limits<int>::max():std::numeric_limits<int>::min();
    }
    auto* input=dynamic_cast<UVBaseDataProperty<std::vector<MDMatrix<T>>>*>(node->GetPropertiesList().at("InputMatrixData").Property.Get());
    if(!input)throw std::runtime_error("statistic_fixture_input_type");
    input->SetData(std::vector<MDMatrix<T>>{matrix});
}

TEST(NativeRecordingController, ChangesAndResetUseActualClockWithoutDuplicateTickEvents)
{
    QTemporaryDir directory;ASSERT_TRUE(directory.isValid());
    auto recording=std::make_shared<NmsdkWorker::NativeJobRecording>(directory.path(),QJsonObject{},RDK::Recording::RecordingPolicy{});
    NmsdkWorker::TrainingControllerCapture capture(recording);
    NMSDK::TimeLearner::NativeTrainingService service;
    capture.Observe(service,-0.);capture.Observe(service,.0005);
    service.FailConfiguration("fixture_configuration_refused");capture.Observe(service,.001);
    service.ResetControl();capture.Observe(service,.002);
    recording->Close("cancelled");
    QFile input(directory.filePath("recording.nmrec"));ASSERT_TRUE(input.open(QIODevice::ReadOnly));
    const auto bytes=input.readAll();std::istringstream wire(std::string(bytes.constData(),std::size_t(bytes.size())),std::ios::binary);
    RDK::Recording::ValidatedTraceReader reader(wire);RDK::Recording::Frame frame;
    QJsonArray events;int observations=0;
    while(reader.Next(frame)) {
        if(frame.type==RDK::Recording::RecordType::Event)events.append(RDK::Recording::RecordingJson::Decode(frame.payload));
        if(frame.type==RDK::Recording::RecordType::Observation) {
            ++observations;const auto value=RDK::Recording::RecordingJson::Decode(frame.payload);
            EXPECT_FALSE(value["complete"].toBool());EXPECT_TRUE(value["valid"].toBool());
            EXPECT_EQ(value["reason"],QJsonValue("cancelled"));EXPECT_EQ(value["sample_count"],QJsonValue(0));
        }
    }
    ASSERT_TRUE(reader.Complete());ASSERT_EQ(events.size(),3);EXPECT_EQ(observations,1);
    EXPECT_EQ(events[0].toObject()["time_binary64_le"],QJsonValue("0000000000000080"));
    EXPECT_EQ(events[1].toObject()["time"],QJsonValue(.001));EXPECT_EQ(events[2].toObject()["time"],QJsonValue(.002));
    EXPECT_EQ(events[1].toObject()["reason"],QJsonValue("fixture_configuration_refused"));
    EXPECT_EQ(events[0].toObject()["state"],events[2].toObject()["state"]);
}

TEST(NativeRecordingDocuments, JobEnvelopeAndSnapshotsShareExactModelObjects)
{
    QTemporaryDir directory;ASSERT_TRUE(directory.isValid());
    const auto model=NmsdkWorker::Signed({{"kind","fixture-model"},{"native_xml",QString(8192,'x')},
        {"identity",QJsonObject{{"name","identity"},{"data",QString(8192,'y')}}}});
    const auto job=NmsdkWorker::Signed({{"kind","fixture-job"},{"source",model}});
    const auto envelope=NmsdkWorker::Signed({{"kind","timelearner_recorded_job"},{"schema_version",1},{"job",job}});
    QJsonArray artifacts;
    auto recording=NmsdkWorker::BeginJobRecording(directory.path(),RDK::Recording::RecordingPolicy{},envelope,artifacts,job);
    ASSERT_TRUE(recording);ASSERT_EQ(artifacts.size(),2);
    const auto before=recording->Session().Status().artifacts;
    recording->WriteModel("model.json",model);
    // native_xml and identity are already stored; only the distinct model root is new.
    EXPECT_EQ(recording->Session().Status().artifacts,before+1);
    recording->Close("completed");
    for(const auto& item:std::vector<std::pair<QString,QJsonObject>>{{"job.json",job},{"recording-envelope.json",envelope},{"model.json",model}}) {
        EXPECT_EQ(NmsdkWorker::ReadNativeJobDocument(directory.filePath(item.first)),item.second);
        QFile file(directory.filePath(item.first));ASSERT_TRUE(file.open(QIODevice::ReadOnly));
        EXPECT_LT(file.size(),4096);
    }
    QTemporaryDir legacy;ASSERT_TRUE(legacy.isValid());QJsonArray oldArtifacts;
    EXPECT_FALSE(NmsdkWorker::BeginJobRecording(legacy.path(),std::nullopt,{},oldArtifacts,job));
    QFile raw(legacy.filePath("job.json"));ASSERT_TRUE(raw.open(QIODevice::ReadOnly));
    EXPECT_EQ(RDK::Recording::RecordingJson::Decode(raw.readAll()),job);
    EXPECT_FALSE(QFileInfo(legacy.filePath("recording.nmrec")).exists());
}

TEST(NativeRecordingCapture, PreTextDigestPreservesAllBinary64BitsAndTrialOrder)
{
    const std::uint64_t bits[]{0x8000000000000000ULL,0ULL,0x7ff0000000000000ULL,
        0xfff0000000000000ULL,0x7ff8000000000001ULL,0x7ff8000000000002ULL,1ULL};
    NativeProbeSample sample;sample.time=-0.;sample.stimulus=0.;sample.potentials.resize(17);
    for(std::size_t i=0;i<sample.potentials.size();++i)std::memcpy(&sample.potentials[i],&bits[i%7],8);
    NmsdkWorker::ProbeSampleDigest digest(17);QByteArray expected;
    const auto put=[&](std::uint64_t value){for(int i=0;i<8;++i)expected.append(char((value>>(8*i))&255));};
    for(const auto trial:{1ULL,257ULL}) {
        digest.Add(trial,sample);put(trial);put(bits[0]);put(bits[1]);
        for(std::size_t i=0;i<sample.potentials.size();++i)put(bits[i%7]);
    }
    EXPECT_EQ(digest.Result(),QCryptographicHash::hash(expected,QCryptographicHash::Sha256));
    NmsdkWorker::ProbeSampleDigest reordered(17);reordered.Add(257,sample);reordered.Add(1,sample);
    EXPECT_NE(digest.Result(),reordered.Result());
    sample.potentials.pop_back();EXPECT_THROW(digest.Add(1,sample),std::invalid_argument);
    EXPECT_THROW(NmsdkWorker::ProbeSampleDigest(10001),std::invalid_argument);
}

TEST(NativeRecordingCapture, RecognitionVectorAndStreamDigestPreserveRawBitsAndHistories)
{
    const std::uint64_t bits[]{0x8000000000000000ULL,0ULL,0x7ff0000000000000ULL,
        0xfff0000000000000ULL,0x7ff8000000000001ULL,0x7ff8000000000002ULL,1ULL};
    const auto value=[&](std::size_t i){double x;std::memcpy(&x,&bits[i%7],8);return x;};
    NativeRecognitionTrialObservation vector;vector.request.runId="run";vector.request.trialId="trial";
    vector.request.recordThresholdPotential=true;
    NativeRecognitionTrialSample sample;sample.time=value(0);sample.stimulus=value(1);
    sample.ltOutput=value(4);sample.thresholdPotential=value(5);
    for(std::size_t i=0;i<17;++i)sample.somaPotentials.push_back(value(i));
    sample.stimulusHistory={value(0),value(6)};sample.spikeHistory={value(4)};
    vector.samples.push_back(sample);vector.samples.push_back(sample);
    struct Reader:NativeRecognitionSampleReader {
        const std::vector<NativeRecognitionTrialSample>& rows;std::size_t i=0;
        explicit Reader(const std::vector<NativeRecognitionTrialSample>& rows):rows(rows){}
        bool Next(NativeRecognitionTrialSample& out)override {
            if(i==rows.size())return false;out=rows[i++];return true;
        }
    };
    auto stream=vector;stream.samples.clear();stream.recordedSampleCount=vector.samples.size();
    stream.request.recording=std::make_shared<NativeRecognitionRecording>();
    stream.request.recording->openSamples=[&]{return std::make_unique<Reader>(vector.samples);};
    NmsdkWorker::RecognitionSampleDigest a,b;a.Add(vector);b.Add(stream);
    const auto expected=a.Document();EXPECT_EQ(expected,b.Document());EXPECT_EQ(expected["samples"],2);
    QByteArray wire;
    const auto put=[&](std::uint64_t x){for(int i=0;i<8;++i)wire.append(char((x>>(8*i))&255));};
    put(1);put(3);wire.append("run");put(5);wire.append("trial");put(2);put(1);
    for(int row=0;row<2;++row) {
        put(bits[0]);put(bits[1]);put(17);
        for(std::size_t i=0;i<17;++i)put(bits[i%7]);
        put(bits[4]);put(bits[5]);put(2);put(bits[0]);put(bits[6]);put(1);put(bits[4]);
    }
    EXPECT_EQ(expected["sha256_samples"].toString(),QString::fromLatin1(
        QCryptographicHash::hash(wire,QCryptographicHash::Sha256).toHex()));
    // Histories, optional potential, sample order and signed zero all belong to
    // the digest, independently of scientific finite-value validation.
    vector.samples[1].stimulusHistory[0]=0.;
    NmsdkWorker::RecognitionSampleDigest changed;changed.Add(vector);
    EXPECT_NE(expected["sha256_samples"],changed.Document()["sha256_samples"]);
    stream.recordedSampleCount=3;
    NmsdkWorker::RecognitionSampleDigest truncated;
    EXPECT_THROW(truncated.Add(stream),std::invalid_argument);
    NativeRecognitionTrialObservation empty;NmsdkWorker::RecognitionSampleDigest zero;zero.Add(empty);
    EXPECT_EQ(zero.Document()["samples"],0);EXPECT_EQ(zero.Document()["trials"],1);
}

TEST(NativeRecordingStatistic, SharedDoubleIntShapeResetAndFailureBoundary)
{
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();core.environment->DestroyModel();
    ASSERT_TRUE(core.environment->CreateModel("NModel"));auto model=core.environment->GetModel();model->SetGlobalTimeStep(2000);
    auto real=dynamic_pointer_cast<UStatisticMatrix<double>>(core.storage->TakeObject("UStatisticDoubleMatrix"));
    auto integer=dynamic_pointer_cast<UStatisticMatrix<int>>(core.storage->TakeObject("UStatisticIntMatrix"));
    ASSERT_TRUE(real);ASSERT_TRUE(integer);real->Name="Real";integer->Name="Integer";
    for(UEPtr<UStatistic> node:{UEPtr<UStatistic>(real.Get()),UEPtr<UStatistic>(integer.Get())}) {
        node->Activity=true;node->RecordingFormat=1;UEPtr<UContainer> component=node;
        ASSERT_NE(model->AddComponent(component),ForbiddenId);
    }
    StatisticInput(real,1,17);StatisticInput(integer,1,17);model->Init();ASSERT_TRUE(model->Reset());
    QTemporaryDir directory;ASSERT_TRUE(directory.isValid());
    auto owner=std::make_shared<NmsdkWorker::NativeJobRecording>(directory.path(),QJsonObject{},Recording::RecordingPolicy{});
    {
        NmsdkWorker::RecordingGraphBinding binding(model,owner);
        ASSERT_TRUE(model->Calculate());core.environment->IncreaseModelTimeByStep();owner->Check();
        StatisticInput(real,1025,257);StatisticInput(integer,1025,257);
        ASSERT_TRUE(model->Calculate());core.environment->IncreaseModelTimeByStep();owner->Check();
        ASSERT_TRUE(real->Reset());ASSERT_TRUE(integer->Reset());
        ASSERT_TRUE(model->Calculate());core.environment->IncreaseModelTimeByStep();owner->Check();
        owner->Close("completed");
        EXPECT_EQ(owner->Session().Status().samples,6u);EXPECT_EQ(owner->Session().Status().observations,6u);
    }
    EXPECT_FALSE(real->HasRecordingSession());EXPECT_FALSE(integer->HasRecordingSession());
    std::ifstream input(std::filesystem::u8path(owner->Path().toUtf8().constData()),std::ios::binary);
    Recording::ValidatedTraceReader reader(input);Recording::Frame frame;
    std::map<std::uint64_t,bool> integers;std::size_t parts=0,samples=0,resets=0,shapes=0;std::set<std::uint64_t> wide;
    const auto get=[](const QByteArray& b,int at,int n) {std::uint64_t value=0;for(int i=0;i<n;++i)value|=std::uint64_t(static_cast<unsigned char>(b[at+i]))<<(i*8);return value;};
    while(reader.Next(frame)) {
        if(frame.type==Recording::RecordType::Schema) {
            const auto schema=Recording::RecordingJson::Decode(frame.payload);integers[frame.stream]=schema["value_type"]==QJsonValue("int32");
            if(schema["dimensions"]==QJsonValue(QJsonArray{1025,257}))wide.insert(frame.stream);
        }
        if(frame.type==Recording::RecordType::Observation) {
            const auto observation=Recording::RecordingJson::Decode(frame.payload);
            const QJsonValue reason=observation["reason"];
            if(reason==QJsonValue("reset"))++resets;if(reason==QJsonValue("shape_changed"))++shapes;
        }
        if(frame.type!=Recording::RecordType::Sample)continue;
        for(int at=0;at<frame.payload.size();) {
            const auto length=int(get(frame.payload,at,4));at+=4;
            const auto offset=get(frame.payload,at+16,8),total=get(frame.payload,at+24,8),count=get(frame.payload,at+32,4);
            const bool integral=integers.at(frame.stream);const int stride=integral?4:8;
            EXPECT_EQ(total,wide.count(frame.stream)?1025u*257u:17u);
            for(std::uint64_t i=0;i<count;++i) {
                const auto bits=get(frame.payload,at+36+int(i)*stride,stride),index=offset+i;
                if(integral)EXPECT_EQ(bits,index%2?0x7fffffffULL:0x80000000ULL);
                else {double expected=index?double(index)/20000.:-0.;std::uint64_t exact;std::memcpy(&exact,&expected,8);EXPECT_EQ(bits,exact);}
            }
            if(offset+count==total)++samples;++parts;at+=length;
        }
    }
    EXPECT_TRUE(reader.Complete());EXPECT_EQ(samples,6u);EXPECT_GT(parts,samples);
    EXPECT_EQ(resets,2u);EXPECT_EQ(shapes,2u);EXPECT_EQ(wide.size(),2u);
    // A changed incompatible raw setting poisons the job, while the actual
    // component lifecycle still succeeds and the outer job performs the stop.
    QTemporaryDir failedDirectory;ASSERT_TRUE(failedDirectory.isValid());
    auto failed=std::make_shared<NmsdkWorker::NativeJobRecording>(failedDirectory.path(),QJsonObject{},Recording::RecordingPolicy{});
    {
        NmsdkWorker::RecordingGraphBinding binding(model,failed);real->AverageMode=1;
        EXPECT_TRUE(model->Calculate());EXPECT_TRUE(failed->Session().Status().invalid);
        EXPECT_THROW(failed->Check(),std::runtime_error);
        EXPECT_THROW(failed->Close("completed"),std::runtime_error);
    }
    EXPECT_FALSE(real->HasRecordingSession());EXPECT_FALSE(integer->HasRecordingSession());core.environment->DestroyModel();
}

TEST(NativeRecordingStatistic, StandaloneSessionsCloseAfterReset)
{
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();core.environment->DestroyModel();
    QTemporaryDir directory;ASSERT_TRUE(directory.isValid());
    struct DataDirectory {
        UEPtr<UEnvironment> environment;std::string original;
        ~DataDirectory(){environment->SetCurrentDataDir(original);}
    } restore{core.environment,core.environment->GetCurrentDataDir()};
    core.environment->SetCurrentDataDir(directory.path().toStdString()+"/");
    ASSERT_TRUE(core.environment->CreateModel("NModel"));auto model=core.environment->GetModel();model->SetGlobalTimeStep(2000);
    auto real=dynamic_pointer_cast<UStatisticMatrix<double>>(core.storage->TakeObject("UStatisticDoubleMatrix"));
    auto integer=dynamic_pointer_cast<UStatisticMatrix<int>>(core.storage->TakeObject("UStatisticIntMatrix"));
    ASSERT_TRUE(real);ASSERT_TRUE(integer);real->Name="Real";integer->Name="Integer";
    for(UEPtr<UStatistic> node:{UEPtr<UStatistic>(real.Get()),UEPtr<UStatistic>(integer.Get())}) {
        node->Activity=true;node->RecordingFormat=1;ASSERT_TRUE(node->SetSavePath("standalone"));UEPtr<UContainer> component=node;
        ASSERT_NE(model->AddComponent(component),ForbiddenId);
    }
    StatisticInput(real,1,17);StatisticInput(integer,1,17);model->Init();ASSERT_TRUE(model->Reset());
    ASSERT_TRUE(model->Calculate());core.environment->IncreaseModelTimeByStep();
    EXPECT_TRUE(real->HasRecordingSession());EXPECT_TRUE(integer->HasRecordingSession());
    ASSERT_TRUE(real->Reset());ASSERT_TRUE(integer->Reset());
    ASSERT_TRUE(model->Calculate());core.environment->IncreaseModelTimeByStep();
    real->FinishRecording();integer->FinishRecording();
    EXPECT_FALSE(real->HasRecordingSession());EXPECT_FALSE(integer->HasRecordingSession());
    const auto paths=QDir(directory.path()+"/standalone").entryList({"*.nmrec"},QDir::Files);
    ASSERT_EQ(paths.size(),2);
    for(const auto& path:paths) {
        std::ifstream input(std::filesystem::u8path((directory.path()+"/standalone/"+path).toUtf8().constData()),std::ios::binary);
        Recording::ValidatedTraceReader reader(input);Recording::Frame frame;
        std::size_t samples=0,observations=0,resets=0;
        while(reader.Next(frame)) {
            if(frame.type==Recording::RecordType::Sample)++samples;
            if(frame.type==Recording::RecordType::Observation) {
                const auto observation=Recording::RecordingJson::Decode(frame.payload);++observations;
                EXPECT_FALSE(observation["complete"].toBool());EXPECT_FALSE(observation["valid"].toBool());
                if(observation["reason"]==QJsonValue("reset"))++resets;
            }
        }
        EXPECT_TRUE(reader.Complete());EXPECT_EQ(samples,2u);EXPECT_EQ(observations,2u);EXPECT_EQ(resets,1u);
        EXPECT_TRUE(QFileInfo::exists(directory.path()+"/standalone/"+path+".index"));
    }
    core.environment->DestroyModel();
}

TEST(NativeRecordingDiagnostics, QuotasPreserveRequiredGraphRecordingAndRejectMissingAddress)
{
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();core.environment->DestroyModel();
    ASSERT_TRUE(core.environment->CreateModel("NModel"));auto model=core.environment->GetModel();model->SetGlobalTimeStep(2000);
    auto real=dynamic_pointer_cast<UStatisticMatrix<double>>(core.storage->TakeObject("UStatisticDoubleMatrix"));
    ASSERT_TRUE(real);real->Name="Real";real->Activity=true;real->RecordingFormat=1;
    UEPtr<UContainer> component=real;ASSERT_NE(model->AddComponent(component),ForbiddenId);
    StatisticInput(real,1,17);model->Init();ASSERT_TRUE(model->Reset());
    for(bool timeBudget:{false,true}) {
        QTemporaryDir directory;ASSERT_TRUE(directory.isValid());Recording::RecordingPolicy policy;
        policy.diagnosticComponents={"$.Real"};policy.diagnosticBytes=timeBudget?1048576:64;
        policy.diagnosticModelSeconds=timeBudget?.0001:100.;
        auto owner=std::make_shared<NmsdkWorker::NativeJobRecording>(directory.path(),QJsonObject{},policy);
        {
            NmsdkWorker::RecordingGraphBinding binding(model,owner);owner->DiagnosticBegin({{"role","native_graph_fixture"}},{});
            const auto time=core.environment->GetTime().GetDoubleTime();
            ASSERT_TRUE(model->Calculate());owner->DiagnosticSample(time);owner->Check();core.environment->IncreaseModelTimeByStep();
            ASSERT_TRUE(model->Calculate());owner->DiagnosticSample(core.environment->GetTime().GetDoubleTime());owner->Check();core.environment->IncreaseModelTimeByStep();
            owner->DiagnosticEnd(true,true,"physical_window_closed");owner->Close("completed");
            EXPECT_EQ(real->RecordingFormat.GetData(),1);EXPECT_FALSE(owner->Session().Status().invalid);
        }
        EXPECT_FALSE(real->HasRecordingSession());
        QFile status(QDir(directory.path()).filePath("recording-diagnostics.json"));ASSERT_TRUE(status.open(QIODevice::ReadOnly));
        const auto value=QJsonDocument::fromJson(status.readAll()).object();
        EXPECT_EQ(value["stopped"],QJsonValue(true));
        EXPECT_EQ(value["reason"],QJsonValue(timeBudget?"diagnostic_model_time_budget_exhausted":"diagnostic_byte_budget_exhausted"));
        EXPECT_LE(value["value_and_timestamp_bytes"].toDouble(),double(policy.diagnosticBytes));
        std::ifstream input(std::filesystem::u8path(owner->Path().toUtf8().constData()),std::ios::binary);
        Recording::ValidatedTraceReader reader(input);Recording::Frame frame;std::set<std::uint64_t> diagnostic;
        std::uint64_t requiredSamples=0;
        while(reader.Next(frame)) {
            if(frame.type==Recording::RecordType::Schema && Recording::RecordingJson::Decode(frame.payload)["rest_convention"]==QJsonValue("diagnostic_raw_native"))diagnostic.insert(frame.stream);
            if(frame.type==Recording::RecordType::Observation && !diagnostic.count(frame.stream)) {
                const auto observation=Recording::RecordingJson::Decode(frame.payload);requiredSamples+=std::uint64_t(observation["sample_count"].toDouble());
            }
        }
        EXPECT_TRUE(reader.Complete());EXPECT_EQ(requiredSamples,2u);EXPECT_FALSE(diagnostic.empty());
    }
    QTemporaryDir invalidDirectory;ASSERT_TRUE(invalidDirectory.isValid());Recording::RecordingPolicy invalid;
    invalid.diagnosticComponents={"$.Missing"};invalid.diagnosticBytes=1024;invalid.diagnosticModelSeconds=1.;
    auto invalidOwner=std::make_shared<NmsdkWorker::NativeJobRecording>(invalidDirectory.path(),QJsonObject{},invalid);
    EXPECT_THROW((NmsdkWorker::RecordingGraphBinding(model,invalidOwner)),std::invalid_argument);
    EXPECT_FALSE(real->HasRecordingSession());core.environment->DestroyModel();
}

TEST(NativeRecordingProofs, CompactMatrixRejectsMissingChangedAndWritableSources)
{
    // Representation/import test only; no model calculation or fake certificate.
    struct Objects:NativeRecognitionProofStore,NativeRecognitionProofResolver {
        std::map<QString,std::vector<NativeRecognitionTrialSample>> rows;
        std::map<QString,std::string> contexts;
        bool writable=false;
        bool corruptContext=false;
        QJsonObject Store(const NativeRecognitionTrialObservation& o) override {
            const auto id=NativeRecognitionContentId(o);std::ostringstream context;
            WriteNativeRecognitionRawContext(o,context);contexts[id]=context.str();NativeRecognitionSampleCursor cursor(o);
            auto& target=rows[id];target.clear();while(const auto* s=cursor.Next())target.push_back(*s);
            return {{"kind","nmsdk_recorded_recognition_samples"},{"schema_version",2},{"content_id",id}};
        }
        std::shared_ptr<NativeRecognitionRecording> Bind(const QJsonObject& reference,
            const NativeRecognitionTrialRequest&,const QJsonObject&) override {
            const auto found=rows.find(NativeRecognitionReferenceContentId(reference));
            if(found==rows.end())return {};
            struct Reader:NativeRecognitionSampleReader {
                std::vector<NativeRecognitionTrialSample> rows;std::size_t next=0;
                explicit Reader(std::vector<NativeRecognitionTrialSample> rows):rows(std::move(rows)){}
                bool Next(NativeRecognitionTrialSample& value) override {
                    if(next==rows.size())return false;value=rows[next++];return true;
                }
            };
            auto binding=std::make_shared<NativeRecognitionRecording>();binding->reference=reference;
            binding->openSamples=[values=found->second]{return std::make_unique<Reader>(values);};
            if(writable)binding->onObservation=[](const NativeRecognitionTrialObservation&){};
            return binding;
        }
        void RestoreRawContext(NativeRecognitionTrialObservation& o) override {
            std::istringstream source(contexts.at(NativeRecognitionReferenceContentId(o.request.recording->reference)));
            RestoreNativeRecognitionRawContext(o,source);
            if(corruptContext)o.end+=.1;
        }
    } objects;
    NativeCalibrationMatrix matrix;
    for(int trial=0;trial<2;++trial) {
        NativeRecognitionTrialRequest q;q.runId="compact-matrix";q.trialId=std::to_string(trial);
        q.sampleId=q.label=trial?"foil":"target";q.duration=.001;q.maximumSamples=3;
        q.pattern.Resize(1,1);q.pattern(0,0)=-0.;
        q.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{0.}).toStdString();matrix.requests.push_back(q);
        NativeRecognitionTrialObservation o;o.request=q;o.begin=-0.;o.end=o.closedAt=.001;o.frequencyHz=2000;
        o.armed=o.complete=o.valid=true;o.reason="window_closed";o.modelBefore=o.modelAfter="fixed-model";o.stimulusTimes={-0.};
        for(int i=0;i<3;++i) {
            NativeRecognitionTrialSample s;s.time=i/2000.;s.somaPotentials={-0.,double(i)};s.stimulusHistory={0.};o.samples.push_back(s);
        }
        matrix.observations.push_back(std::move(o));
    }
    const auto legacy=EncodeNativeCalibrationMatrix(matrix);
    const auto compact=QJsonDocument::fromJson(QJsonDocument(EncodeNativeCalibrationMatrix(matrix,&objects)).toJson()).object();
    EXPECT_EQ(compact["schema_version"],QJsonValue(2));
    for(const auto& value:compact["observations"].toArray()) {
        EXPECT_FALSE(value.toObject().contains("samples"));EXPECT_EQ(value.toObject()["sample_count"],QJsonValue(3));
    }
    EXPECT_THROW(DecodeNativeCalibrationMatrix(compact),std::invalid_argument);
    auto restored=DecodeNativeCalibrationMatrix(compact,&objects);
    ASSERT_EQ(restored.observations.size(),2u);
    for(std::size_t i=0;i<2;++i) {
        EXPECT_TRUE(restored.observations[i].samples.empty());
        EXPECT_EQ(NativeRecognitionContentId(restored.observations[i]),NativeRecognitionContentId(matrix.observations[i]));
    }
    EXPECT_EQ(EncodeNativeCalibrationMatrix(restored),legacy);
    objects.writable=true;EXPECT_THROW(DecodeNativeCalibrationMatrix(compact,&objects),std::invalid_argument);objects.writable=false;
    auto missing=objects;missing.rows.clear();EXPECT_THROW(DecodeNativeCalibrationMatrix(compact,&missing),std::invalid_argument);
    auto changed=objects;changed.rows.begin()->second.front().somaPotentials[0]=0.;
    EXPECT_THROW(DecodeNativeCalibrationMatrix(compact,&changed),std::invalid_argument);
    auto changedContext=objects;changedContext.corruptContext=true;
    EXPECT_THROW(DecodeNativeCalibrationMatrix(compact,&changedContext),std::invalid_argument);
    const auto old=DecodeNativeCalibrationMatrix(legacy);
    EXPECT_EQ(EncodeNativeCalibrationMatrix(old),legacy);
}

TEST(NativeRecordingPostTune, VectorAndBoundReaderHaveSameGapAndRejectBadCounts)
{
    struct Reader:NativeRecognitionSampleReader {
        std::shared_ptr<const std::vector<NativeRecognitionTrialSample>> rows;std::size_t next=0;
        explicit Reader(std::shared_ptr<const std::vector<NativeRecognitionTrialSample>> rows):rows(std::move(rows)){}
        bool Next(NativeRecognitionTrialSample& value) override {
            if(next==rows->size())return false;value=rows->at(next++);return true;
        }
    };
    NativeCalibrationMatrix vectors,streams;
    for(bool target:{true,false}) {
        NativeRecognitionTrialRequest q;q.label=target?"target":"foil";q.maximumSamples=3;
        vectors.requests.push_back(q);streams.requests.push_back(q);
        NativeRecognitionTrialObservation o;o.request=q;
        for(int i=0;i<3;++i) {
            NativeRecognitionTrialSample sample;sample.time=i/2000.;
            sample.somaPotentials={target?double(i):.5,target?1.:.25};
            sample.thresholdPotential=target?double(i):.5;o.samples.push_back(sample);
        }
        vectors.observations.push_back(o);
        auto rows=std::make_shared<const std::vector<NativeRecognitionTrialSample>>(o.samples);
        o.samples.clear();o.recordedSampleCount=rows->size();o.request.recording=std::make_shared<NativeRecognitionRecording>();
        o.request.recording->openSamples=[rows]()->std::unique_ptr<NativeRecognitionSampleReader>{return std::make_unique<Reader>(rows);};
        streams.observations.push_back(std::move(o));
    }
    for(bool ltz:{true,false}) {
        EXPECT_DOUBLE_EQ(MeasureNativePostTuneGap(vectors,ltz),ltz?1.5:2.25);
        EXPECT_DOUBLE_EQ(MeasureNativePostTuneGap(streams,ltz),MeasureNativePostTuneGap(vectors,ltz));
        for(std::size_t count:{0u,2u,4u}) {
            streams.observations.front().recordedSampleCount=count;
            EXPECT_THROW(MeasureNativePostTuneGap(streams,ltz),std::invalid_argument);
        }
        streams.observations.front().recordedSampleCount=3;
    }
}

TEST(NativeRecordingCalibration, VectorAndBoundReaderHaveSameAssessments)
{
    // Technical representation parity; this fixture does not simulate physics.
    struct Reader:NativeRecognitionSampleReader {
        std::shared_ptr<const std::vector<NativeRecognitionTrialSample>> rows;std::size_t next=0;
        explicit Reader(std::shared_ptr<const std::vector<NativeRecognitionTrialSample>> rows):rows(std::move(rows)){}
        bool Next(NativeRecognitionTrialSample& value) override {
            if(next==rows->size())return false;value=rows->at(next++);return true;
        }
    };
    for(int phase=0;phase<3;++phase) {
        std::vector<NativeRecognitionTrialRequest> requests;
        std::vector<NativeRecognitionTrialObservation> legacy,streamed;
        const auto targetHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{0.}).toStdString();
        for(int ordinal=0;ordinal<4;++ordinal) {
            const bool target=ordinal%2==0;
            NativeRecognitionTrialRequest q;q.runId="representation-parity";q.trialId=std::to_string(ordinal);
            q.sampleId=target?"target":"foil";q.label=q.sampleId;q.duration=.001;q.maximumSamples=3;
            q.resetPolicy=ordinal<2?RecognitionResetPolicy::PerTrial:RecognitionResetPolicy::PreserveNeuronDynamics;
            q.recordThresholdPotential=true;q.pattern.Resize(1,1);q.pattern(0,0)=target?0.:.0005;
            q.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{q.pattern(0,0)}).toStdString();
            requests.push_back(q);NativeRecognitionTrialObservation o;o.request=q;
            o.begin=ordinal*.01;o.end=o.closedAt=o.begin+q.duration;o.frequencyHz=2000;
            o.armed=o.complete=o.valid=true;o.reason="window_closed";o.modelBefore=o.modelAfter="fixed-model";
            o.thresholdPotentialPath="$.LTZone.Potential";o.thresholdPotentialClass="fixture";
            o.stimulusTimes={o.begin+q.pattern(0,0)};
            if(phase==2 || (phase==1 && target))o.spikeTimes={o.begin+.0005};
            for(int i=0;i<3;++i) {
                NativeRecognitionTrialSample s;s.time=o.begin+i/2000.;s.somaPotentials={double(i),-0.};
                s.thresholdPotential=target?2.:.5;
                if(s.time>=o.stimulusTimes.front())s.stimulusHistory=o.stimulusTimes;
                if(!o.spikeTimes.empty() && s.time>=o.spikeTimes.front())s.spikeHistory=o.spikeTimes;
                o.samples.push_back(std::move(s));
            }
            legacy.push_back(o);auto rows=std::make_shared<const std::vector<NativeRecognitionTrialSample>>(o.samples);
            o.samples.clear();o.recordedSampleCount=rows->size();o.request.recording=std::make_shared<NativeRecognitionRecording>();
            o.request.recording->openSamples=[rows]()->std::unique_ptr<NativeRecognitionSampleReader>{return std::make_unique<Reader>(rows);};
            streamed.push_back(std::move(o));
        }
        CalibrationResponseWindow window;
        const auto a=AssessNativeThresholdResponses(requests,legacy,targetHash,window);
        const auto b=AssessNativeThresholdResponses(requests,streamed,targetHash,window);
        EXPECT_EQ(a.evidence,b.evidence);EXPECT_EQ(a.criterionMet,b.criterionMet);
        const auto counts=b.evidence["pooled_counts"].toObject();
        EXPECT_EQ(counts["TP"],QJsonValue(phase?2:0));EXPECT_EQ(counts["FN"],QJsonValue(phase?0:2));
        EXPECT_EQ(counts["FP"],QJsonValue(phase==2?2:0));EXPECT_EQ(counts["TN"],QJsonValue(phase==2?0:2));
        if(phase==0) {
            const auto x=ProposeNativeThreshold(requests,legacy,targetHash,window,.1,3.);
            const auto y=ProposeNativeThreshold(requests,streamed,targetHash,window,.1,3.);
            EXPECT_EQ(x.evidence,y.evidence);EXPECT_EQ(x.threshold,y.threshold);ASSERT_TRUE(y.threshold);
        }
        streamed.front().recordedSampleCount=0;
        EXPECT_THROW(AssessNativeThresholdResponses(requests,streamed,targetHash,window),std::invalid_argument);
        streamed.front().recordedSampleCount=2;
        EXPECT_THROW(AssessNativeThresholdResponses(requests,streamed,targetHash,window),std::invalid_argument);
    }
}

TEST(NativeRecordingLifecycle, DeferredRevisionReferenceCanQueueAndCancelBeforePrepare)
{
    NativeRecognitionTrialRequest request;
    request.runId="recording-unprepared";request.trialId="cancelled";request.sampleId="target";request.label="target";
    request.pattern.Resize(1,1);request.pattern(0,0)=.1;request.duration=.2;request.maximumSamples=401;
    request.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.1}).toStdString();
    auto hooks=std::make_shared<NativeRecognitionRecording>();request.recording=hooks;
    int prepared=0,observations=0,opened=0;
    hooks->onPrepared=[&](const std::string&){++prepared;};
    hooks->onSample=[](const NativeRecognitionTrialSample&){ADD_FAILURE()<<"sample before preparation";};
    struct EmptyReader: NativeRecognitionSampleReader {bool Next(NativeRecognitionTrialSample&) override{return false;}};
    hooks->openSamples=[&]()->std::unique_ptr<NativeRecognitionSampleReader>{++opened;return std::make_unique<EmptyReader>();};
    hooks->onObservation=[&,weak=std::weak_ptr<NativeRecognitionRecording>(hooks)](const NativeRecognitionTrialObservation& value) {
        ++observations;EXPECT_FALSE(value.armed);EXPECT_FALSE(value.complete);EXPECT_FALSE(value.valid);
        EXPECT_EQ(value.recordedSampleCount,0u);EXPECT_TRUE(value.samples.empty());
        const auto owner=weak.lock();ASSERT_TRUE(owner);owner->reference={{"unprepared",true}};
    };
    NativeRecognitionTrialExecutor executor;
    EXPECT_TRUE(hooks->reference.isEmpty());ASSERT_NO_THROW(executor.Queue(request));
    EXPECT_TRUE(executor.Busy());executor.Cancel("cancelled_before_preparation");
    const auto result=executor.TakeResult();ASSERT_TRUE(result);EXPECT_FALSE(executor.Busy());
    const auto packet=NativeRecognitionTrialJson(*result);
    EXPECT_EQ(packet["schema_version"],QJsonValue(3));EXPECT_EQ(packet["sample_count"],QJsonValue(0));
    EXPECT_EQ(packet["samples_ref"],QJsonValue(QJsonObject{{"unprepared",true}}));
    EXPECT_EQ(prepared,0);EXPECT_EQ(observations,1);EXPECT_EQ(opened,0);
    hooks->onObservation={};NativeRecognitionTrialExecutor incomplete;
    EXPECT_THROW(incomplete.Queue(request),std::runtime_error);
}

QJsonObject Metadata()
{
    QJsonObject metadata;
    metadata["implementation_id"] = "native-archive-fixture-v1";
    metadata["state_kind"] = "model_spec";
    metadata["training"] = QJsonObject{{"status", "not_trained"}};
    metadata["calibration"] = QJsonObject{{"status", "fixed"}, {"protocol", "declared-fixture"},
        {"ltzone_path", "$.LTZone"}, {"threshold", .0117}};
    metadata["conversion"] = QJsonObject{{"mode", "none"}};
    return metadata;
}

UEPtr<NPulseNeuron> Prepared(unsigned int frequency, bool precise = false, bool withMatrix = false)
{
    const auto& core = NmsdkTests::InitEngineForPulseLibTests();
    StorageProfileSpec spec; spec.name = "NativeArchiveFixture_" + std::to_string(frequency);
    spec.frequencyHz = frequency; spec.ltMembrane = spec.body;
    spec.ltMembrane->excChannel.capacity = .3e-9;
    if(precise)
    {
        spec.name += "_F64Precision";
        // Uniform physics belongs to immutable storage recipes; learned
        // individual changes below must survive alongside these prototypes.
        spec.body.excChannel.capacity = 1.2345678901234567e-9;
        spec.body.excChannel.resistance = 12345678.901234567;
        spec.body.excChannel.restingResistance = 11223344.556677889;
        spec.body.excSynapse.resistance = 86420975.3108642;
        spec.body.excSynapse.secretionTC = .0012345678901234567;
        spec.body.excSynapse.dissociationTC = .0009876543210987654;
        spec.body.excSynapse.pulseAmplitude = 1.2345678901234567;
        spec.ltMembrane->excChannel.capacity = .34567890123456789e-9;
    }
    spec.body.excSynapse.usePresynapticInhibition = true; spec.body.excSynapse.inhibitionCoefficient = 2.5;
    const auto classes = RegisterStorageProfile(core.storage, core.environment, spec);
    auto neuron = dynamic_pointer_cast<NPulseNeuron>(core.storage->TakeObject(classes.neuronClass));
    if(!neuron) throw std::runtime_error("fixture neuron unavailable");
    neuron->SetEnvironment(core.environment); neuron->NumSomaMembraneParts = 2;
    neuron->StructureBuildMode = 2; neuron->NumDendriteMembranePartsVec = std::vector<int>{1,3};
    neuron->Init();
    auto tip = neuron->GetComponentL<NPulseMembrane>("Dendrite2_3", true);
    if(!tip) throw std::runtime_error("fixture tip unavailable");
    tip->NumExcitatorySynapses = 3; tip->Build();
    tip->GetComponentL<NPulseSynapse>("ExcSynapse2",true)->Resistance = precise ? 333333333.12345678 : 333e6;
    tip->GetComponentL<NPulseChannel>("ExcChannel",true)->Capacity = precise ? 1.4142135623730951e-9 : 1.41e-9;
    if(precise)
    {
        auto channel = neuron->GetComponentL<NPulseChannel>("Dendrite1_1.ExcChannel",true);
        auto synapse = neuron->GetComponentL<NPulseSynapse>("Dendrite1_1.ExcSynapse1",true);
        if(!channel || !synapse || channel->Capacity.GetData()!=spec.body.excChannel.capacity ||
           channel->Resistance.GetData()!=spec.body.excChannel.resistance ||
           channel->RestingResistance.GetData()!=spec.body.excChannel.restingResistance ||
           synapse->Resistance.GetData()!=spec.body.excSynapse.resistance ||
           synapse->SecretionTC.GetData()!=spec.body.excSynapse.secretionTC ||
           synapse->DissociationTC.GetData()!=spec.body.excSynapse.dissociationTC ||
           synapse->PulseAmplitude.GetData()!=spec.body.excSynapse.pulseAmplitude)
            throw std::runtime_error("high precision storage physics differs before archive export");
    }
    if(withMatrix)
    {
        // TrainingPattern is a public matrix parameter, unlike transient soma
        // outputs. Archive identity must retain every stored reference bit.
        MDMatrix<double> pattern;pattern.Assign(2,3,0.0);
        pattern(0,0)=.0012345678901234567;pattern(0,1)=.0056789012345678901;
        pattern(0,2)=.0098765432109876543;pattern(1,0)=.0023456789012345678;
        pattern(1,1)=.0067890123456789012;pattern(1,2)=.012345678901234567;
        neuron->TrainingPattern=pattern;
        if(neuron->TrainingPattern.GetData()!=pattern)
            throw std::runtime_error("high precision matrix differs before archive export");
    }
    return neuron;
}

QJsonArray Waveform(UEPtr<UContainer> neuron, unsigned int frequency, NConstGenerator* boundary = nullptr,
                   QJsonArray* actualInputs = nullptr, QJsonArray* somaSignal = nullptr,
                   QJsonArray* sampleClock = nullptr)
{
    const auto& core = NmsdkTests::InitEngineForPulseLibTests();
    // Environment advances time using its current model's rate. A detached
    // NModel is insufficient and would leave Model null or use an old rate.
    core.environment->DestroyModel();
    if(!core.environment->CreateModel("NModel")) throw std::runtime_error("fixture environment model unavailable");
    auto model = dynamic_pointer_cast<UNet>(core.environment->GetModel());
    if(!model) throw std::runtime_error("fixture model unavailable");
    model->SetEnvironment(core.environment);
    const auto name = neuron->GetName();
    if(model->AddComponent(neuron) == ForbiddenId) throw std::runtime_error("fixture attach failed");
    core.environment->GetTime().SetTime(0); // declared probe origin, not archived dynamics
    model->SetGlobalTimeStep(frequency); model->Init(); model->Reset();
    auto channel = neuron->GetComponentL<NPulseChannel>("Soma2.ExcChannel", true);
    auto soma = neuron->GetComponentL<NPulseMembrane>("Soma2", true);
    if(!channel || !soma) throw std::runtime_error("fixture soma unavailable");
    QJsonArray trace;
    for(unsigned int tick = 0; tick < frequency / 10; ++tick)
    {
        const double time = double(tick) / frequency, stimulus = time >= .005 && time < .006 ? 1. : 0.;
        const double nativeTime=core.environment->GetTime().GetDoubleTime();
        if(!std::isfinite(nativeTime) || std::abs(nativeTime-time)>1e-12)
            throw std::runtime_error("archive fixture native clock differs from declared grid");
        if(boundary) boundary->Output.Assign(1,1,stimulus);
        for(int i = 1; i <= 3; ++i)
        {
            auto synapse = neuron->GetComponentL<NPulseSynapse>("Dendrite2_3.ExcSynapse" + std::to_string(i),true);
            if(!synapse || synapse->Input.IsConnected() != bool(boundary)) throw std::runtime_error("fixture stimulus port invalid");
            if(!boundary) synapse->Input.Assign(1,1,stimulus);
        }
        model->Calculate(); core.environment->IncreaseModelTimeByStep();
        const double value = channel->Output(0,0);
        const double somaValue = soma->SumPotential(0,0);
        const double input = neuron->GetComponentL<NPulseSynapse>("Dendrite2_3.ExcSynapse1",true)->Input(0,0);
        if(!std::isfinite(value) || !std::isfinite(somaValue) || input!=stimulus)
            throw std::runtime_error("invalid archive waveform or actual input");
        trace.append(value);
        if(actualInputs) actualInputs->append(input);
        if(somaSignal) somaSignal->append(somaValue);
        if(sampleClock) sampleClock->append(nativeTime);
    }
    model->DelComponent(name, false); core.environment->DestroyModel();
    return trace;
}

void ConnectBoundary(UEPtr<NPulseNeuron> neuron, NConstGenerator* source)
{
    for(int i=1;i<=3;++i)
    {
        auto connector = dynamic_pointer_cast<UConnector>(neuron->GetComponentL("Dendrite2_3.ExcSynapse"+std::to_string(i),true));
        ASSERT_TRUE(connector); int slot = 0;
        ASSERT_TRUE(source->Connect(connector,"Output","Input",slot));
        ASSERT_EQ(slot,0);
    }
}

void Write(const QString& path, const QJsonObject& object)
{
    QFile file(path);
    if(!file.open(QIODevice::WriteOnly | QIODevice::NewOnly)) throw std::runtime_error("fixture file exists or cannot be written");
    const auto bytes = QJsonDocument(object).toJson();
    if(file.write(bytes) != bytes.size() || !file.flush()) throw std::runtime_error("fixture write failed");
}

QJsonObject Read(const QString& path)
{
    QFile file(path); if(!file.open(QIODevice::ReadOnly)) throw std::runtime_error("fixture read failed");
    QJsonParseError error;
    auto document = QJsonDocument::fromJson(file.readAll(), &error);
    if(error.error != QJsonParseError::NoError || !document.isObject()) throw std::runtime_error("fixture JSON invalid");
    return document.object();
}

void Seal(QJsonObject& archive)
{ archive.remove("sha256"); archive["sha256"] = NmsdkTools::CanonicalModelDataSha256(archive); }

void ExpectImportFailure(const QJsonObject& archive, const char* reason)
{
    const auto& core = NmsdkTests::InitEngineForPulseLibTests();
    try {
        auto unexpected = NmsdkTools::ImportModelArchive(archive,core.storage,core.environment,"native-archive-fixture-v1");
        core.storage->ReturnObject(unexpected); ADD_FAILURE() << "invalid archive accepted";
    }
    catch(const NmsdkTools::ModelArchiveError& error) { EXPECT_EQ(error.code,reason); }
}

QJsonObject EditXml(const QJsonObject& archive, const std::vector<std::string>& path, int edit)
{
    auto result = archive; auto graph = result["graph"].toObject();
    USerStorageXML xml;
    if(!xml.Load(graph["native_xml"].toString().toStdString(),"TimeLearnerNativeGraph") ||
       !xml.SelectNode(graph["component_name"].toString().toStdString())) throw std::runtime_error("fixture native XML unavailable");
    for(const auto& node : path) if(!xml.SelectNode(node)) throw std::runtime_error("fixture XML edit path unavailable: "+node);
    if(edit==0) xml.DelNode();
    else if(edit==1) xml.SetNodeAttribute("Class","NPSynapse");
    else xml.DelNodeInternalContent();
    std::string text; if(!xml.Save(text)) throw std::runtime_error("fixture XML Save failed");
    graph["native_xml"] = QString::fromStdString(text);
    graph["native_xml_sha256"] = QString::fromLatin1(QCryptographicHash::hash(QByteArray::fromStdString(text),QCryptographicHash::Sha256).toHex());
    result["graph"] = graph; Seal(result); return result;
}

TEST(TimeLearnerModelArchive, FreshProcessImport)
{
    const char* input = std::getenv("TIMELEARNER_ARCHIVE_CHILD_INPUT");
    if(!input) GTEST_SKIP() << "Executed explicitly by the fresh-process parent or cross-host archive control";
    const auto& core = NmsdkTests::InitEngineForPulseLibTests();
    const auto fixture = Read(QString::fromLocal8Bit(input)), archive = fixture["archive"].toObject();
    const auto modelClass = archive["graph"].toObject()["component_class"].toString().toStdString();
    ASSERT_FALSE(core.storage->CheckClass(modelClass));
    UEPtr<NConstGenerator> boundary;
    NmsdkTools::ModelBoundarySources ports;
    if(fixture["stimulus_port"].isString())
    {
        boundary = dynamic_pointer_cast<NConstGenerator>(core.storage->TakeObject("NPNeuronPosCGenerator"));
        ASSERT_TRUE(boundary); boundary->SetEnvironment(core.environment); boundary->Init();
        boundary->Name = "IndependentTestStimulus";
        ports[&boundary->Output] = fixture["stimulus_port"].toString();
    }
    auto model = NmsdkTools::ImportModelArchive(archive, core.storage, core.environment, "native-archive-fixture-v1",ports);
    ASSERT_TRUE(model);
    const auto expectedIdentity = archive["graph"].toObject()["identity"].toObject();
    EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(expectedIdentity, model,ports)["match"].toBool());
    QJsonArray inputs,soma,clock;
    const auto actual = Waveform(model, static_cast<unsigned int>(fixture["frequency_hz"].toInt()),boundary.Get(),&inputs,&soma,&clock);
    const auto expected = fixture["waveform"].toArray(); ASSERT_EQ(actual.size(),expected.size());
    double error = 0., low = 0., high = 0.;
    for(int i=0;i<actual.size();++i)
    {
        error = std::max(error,std::abs(actual[i].toDouble()-expected[i].toDouble()));
        low = std::min(low,expected[i].toDouble()); high = std::max(high,expected[i].toDouble());
    }
    EXPECT_GT(high-low,1e-8); EXPECT_LE(error,1e-12);
    double somaError = 0.;
    if(fixture.contains("actual_input"))
    {
        EXPECT_EQ(inputs,fixture["actual_input"].toArray());
        if(fixture.contains("time_s")) EXPECT_EQ(clock,fixture["time_s"].toArray());
        const auto expectedSoma=fixture["soma"].toArray();ASSERT_EQ(soma.size(),expectedSoma.size());
        for(int i=0;i<soma.size();++i)
            somaError=std::max(somaError,std::abs(soma[i].toDouble()-expectedSoma[i].toDouble()));
        EXPECT_LE(somaError,1e-12);
    }
    EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(expectedIdentity,model,ports)["match"].toBool());
    const char* output = std::getenv("TIMELEARNER_ARCHIVE_CHILD_OUTPUT");
    if(output) Write(QString::fromLocal8Bit(output), QJsonObject{{"max_pairwise_error",error},{"samples",actual.size()},
        {"identity",NmsdkTools::IdentifyModel(model,ports)},{"waveform",actual},
        {"actual_input",inputs},{"soma",soma},{"time_s",clock},{"max_soma_pairwise_error",somaError},
        {"kind","native_model_archive_transfer_observation"},{"schema_version",1},{"complete",true}});
    dynamic_pointer_cast<UNet>(model)->BreakLinks();
    model->Free(); // Release boundary bindings before returning the external source.
    core.storage->ReturnObject(model);
    if(boundary) core.storage->ReturnObject(boundary);
}

class NativeArchive : public ::testing::TestWithParam<unsigned int> {};
void TransferFixture(unsigned int frequency, bool withBoundary, bool precise = false, bool withMatrix = false,
                     bool useGateOutput = false)
{
    const auto& core = NmsdkTests::InitEngineForPulseLibTests();
    const char* phase = "prepare";
    try {
    auto model = Prepared(frequency,precise,withMatrix);
    UEPtr<NConstGenerator> boundary;
    NmsdkTools::ModelBoundarySources ports;
    if(withBoundary)
    {
        boundary = dynamic_pointer_cast<NConstGenerator>(core.storage->TakeObject("NPNeuronPosCGenerator"));
        ASSERT_TRUE(boundary); boundary->SetEnvironment(core.environment); boundary->Init();
        boundary->Name = "OriginalTrainingSource";
        ports[&boundary->Output] = "training_burst";
        ConnectBoundary(model,boundary.Get());
        EXPECT_FALSE(NmsdkTools::IdentifyModel(model)["valid"].toBool());
    }
    phase = "export";
    auto archive = NmsdkTools::ExportModelArchive(model,Metadata(),ports);
    ASSERT_GT(archive["class_definitions"].toArray().size(),0);
    phase = "waveform";
    QJsonArray inputs,soma,clock;
    const auto waveform = Waveform(model,frequency,boundary.Get(),&inputs,&soma,&clock);
    EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model,ports)["match"].toBool());
    QJsonObject fixture{{"archive",archive},{"frequency_hz",int(frequency)},{"waveform",waveform},
        {"actual_input",inputs},{"soma",soma},{"time_s",clock},
        {"kind","native_model_archive_transfer_fixture"},{"schema_version",1},
        {"complete",true},{"window_begin_s",0.0},{"window_end_s",.1}};
    if(withBoundary) fixture["stimulus_port"] = "training_burst";
    phase = "child";
    QTemporaryDir temporary; ASSERT_TRUE(temporary.isValid());
    QString directory = temporary.path();
    if(const char* artifacts = std::getenv("TIMELEARNER_ARCHIVE_TEST_DIR"))
    {
        directory = QString::fromLocal8Bit(artifacts); std::filesystem::create_directories(directory.toStdString());
    }
    if(useGateOutput)
        if(const char* artifacts = std::getenv("TIMELEARNER_EXECUTION_OUTPUT"))
        {
            directory = QString::fromLocal8Bit(artifacts); std::filesystem::create_directories(directory.toStdString());
        }
    const QString prefix = QString(useGateOutput ? "/telemetry-matrix-precise-" : withMatrix ? "/matrix-precise-" : precise ? "/precise-" : "/") + (withBoundary ? "boundary-" : "archive-");
    const auto input = directory + prefix + "fixture-" + QString::number(frequency) + ".json";
    const auto output = directory + prefix + "import-verification-" + QString::number(frequency) + ".json";
    Write(input,fixture);
    QProcess child; auto environment = QProcessEnvironment::systemEnvironment();
    // InitEngine reserves <execution-output>.test-events-log exclusively per
    // process. A native-gate child must not inherit its parent's occupied path.
    // Keep both child artifacts and its native EventsLog inside this run.
    const auto childOutput = directory + prefix + "child-" + QString::number(frequency);
    ASSERT_TRUE(std::filesystem::create_directory(childOutput.toStdString()));
    environment.insert("TIMELEARNER_EXECUTION_OUTPUT",childOutput);
    environment.insert("TIMELEARNER_COMPOSITE_OUTPUT",childOutput + "/native-composite");
    environment.insert("TIMELEARNER_ARCHIVE_CHILD_INPUT",input); environment.insert("TIMELEARNER_ARCHIVE_CHILD_OUTPUT",output);
    child.setProcessEnvironment(environment);
    child.setProgram(QString::fromStdString(NmsdkTests::PulseLibTestExecutable()));
    child.setArguments({"--gtest_filter=TimeLearnerModelArchive.FreshProcessImport"});
    child.setProcessChannelMode(QProcess::MergedChannels); child.start();
    ASSERT_TRUE(child.waitForStarted(10000));
    if(!child.waitForFinished(60000)) { child.kill(); child.waitForFinished(5000); FAIL() << "owned archive child timed out"; }
    const auto log = child.readAll();
    EXPECT_EQ(child.exitStatus(),QProcess::NormalExit) << log.constData();
    EXPECT_EQ(child.exitCode(),0) << log.constData();
    if(child.exitCode()==0) EXPECT_LE(Read(output)["max_pairwise_error"].toDouble(),1e-12);
    model->BreakLinks(); model->Free(); core.storage->ReturnObject(model);
    if(boundary) core.storage->ReturnObject(boundary);
    }
    catch(const RDK::UException& error) { FAIL() << phase << ": " << typeid(error).name() << ": " << error.what(); }
    catch(const std::exception& error) { FAIL() << phase << ": " << error.what(); }
}
TEST_P(NativeArchive, TransfersImagesAndAsymmetricModelIntoFreshNativeProcess) { TransferFixture(GetParam(),false); }
TEST_P(NativeArchive, TransfersDeclaredExternalStimulusIntoFreshNativeProcess) { TransferFixture(GetParam(),true); }
TEST_P(NativeArchive, TransfersHighPrecisionStorageAndLearnedStateIntoFreshNativeProcess) { TransferFixture(GetParam(),false,true); }
TEST_P(NativeArchive, TransfersHighPrecisionStateAndExternalStimulusIntoFreshNativeProcess) { TransferFixture(GetParam(),true,true); }
TEST_P(NativeArchive, TransfersHighPrecisionMatrixIntoFreshNativeProcess) { TransferFixture(GetParam(),false,true,true); }
TEST_P(NativeArchive, TransfersHighPrecisionMatrixAndExternalStimulusIntoFreshNativeProcess) { TransferFixture(GetParam(),true,true,true); }
TEST_P(NativeArchive, FactoredTransportPreservesNativeGraphAndRejectsBadObjects) {
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();const auto frequency=GetParam();
    auto model=Prepared(frequency,true,true);
    const auto archive=NmsdkTools::ExportModelArchive(model,Metadata());
    QTemporaryDir directory;ASSERT_TRUE(directory.isValid());
    RDK::Recording::ModelObjectStore store(directory.path());
    const auto envelope=store.Encode(archive);
    const auto decode=[&](const QJsonObject& value) {
        return store.Decode(value,[](const QByteArray& raw){return RDK::Recording::RecordingJson::Decode(raw);});
    };
    EXPECT_EQ(decode(envelope),archive);
    const auto before=QDir(directory.filePath("model-objects")).entryList(QDir::Files);
    ASSERT_GT(before.size(),1);
    const QJsonObject repeated{{"before",archive},{"after",archive}};
    const auto pair=store.Encode(repeated);EXPECT_EQ(decode(pair),repeated);
    // Both snapshots share the exact serialized objects; only the outer root
    // is new. This is byte-object reuse, not a semantic rewrite of XML/images.
    EXPECT_EQ(QDir(directory.filePath("model-objects")).entryList(QDir::Files).size(),before.size()+1);
    const auto restoredArchive=decode(pair)["after"].toObject();
    auto restored=NmsdkTools::ImportModelArchive(restoredArchive,core.storage,core.environment,"native-archive-fixture-v1");
    const auto identity=archive["graph"].toObject()["identity"].toObject();
    EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(identity,restored)["match"].toBool());
    QJsonArray originalInputs,originalSoma,originalClock,restoredInputs,restoredSoma,restoredClock;
    const auto originalWave=Waveform(model,frequency,nullptr,&originalInputs,&originalSoma,&originalClock);
    const auto restoredWave=Waveform(restored,frequency,nullptr,&restoredInputs,&restoredSoma,&restoredClock);
    EXPECT_EQ(originalWave,restoredWave);EXPECT_EQ(originalInputs,restoredInputs);
    EXPECT_EQ(originalSoma,restoredSoma);EXPECT_EQ(originalClock,restoredClock);
    EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(identity,restored)["match"].toBool());
    const auto path=directory.filePath("model-objects/"+before.front());
    QFile object(path);ASSERT_TRUE(object.rename(path+".missing"));
    EXPECT_THROW(decode(envelope),RDK::Recording::TraceError);
    ASSERT_TRUE(object.rename(path));ASSERT_TRUE(object.open(QIODevice::ReadWrite));
    const auto exact=object.readAll();ASSERT_FALSE(exact.isEmpty());auto corrupt=exact;corrupt[0]=char(corrupt[0]^1);
    ASSERT_TRUE(object.seek(0));ASSERT_EQ(object.write(corrupt),corrupt.size());ASSERT_TRUE(object.flush());object.close();
    EXPECT_THROW(decode(envelope),RDK::Recording::TraceError);
    ASSERT_TRUE(object.open(QIODevice::WriteOnly|QIODevice::Truncate));ASSERT_EQ(object.write(exact),exact.size());object.close();
    EXPECT_EQ(decode(envelope),archive);
    core.storage->ReturnObject(restored);core.storage->ReturnObject(model);
}
TEST_P(NativeArchive, PackedTransportPreservesNativeGraphAndWaveform) {
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();const auto frequency=GetParam();
    auto model=Prepared(frequency,true,true);const auto archive=NmsdkTools::ExportModelArchive(model,Metadata());
    QTemporaryDir directory;ASSERT_TRUE(directory.isValid());
    auto recording=std::make_shared<NmsdkWorker::NativeJobRecording>(directory.path(),QJsonObject{},RDK::Recording::RecordingPolicy{});
    recording->WriteModel("before.json",archive);recording->WriteModel("after.json",archive);
    recording->Close("completed");
    EXPECT_FALSE(QFileInfo(directory.filePath("model-objects")).exists());
    EXPECT_EQ(QDir(directory.path()).entryList(QDir::Files|QDir::Dirs|QDir::NoDotAndDotDot).size(),5);
    QFile input(directory.filePath("after.json"));ASSERT_TRUE(input.open(QIODevice::ReadOnly));
    const auto envelope=RDK::Recording::RecordingJson::Decode(input.readAll());input.close();
    ASSERT_EQ(envelope["schema_version"],QJsonValue(2));
    const auto decoded=RDK::Recording::ModelObjectStore(directory.path()).Decode(envelope,
        [](const QByteArray& raw){return RDK::Recording::RecordingJson::Decode(raw);},directory.path());
    ASSERT_EQ(decoded,archive);
    auto restored=NmsdkTools::ImportModelArchive(decoded,core.storage,core.environment,"native-archive-fixture-v1");
    const auto identity=archive["graph"].toObject()["identity"].toObject();
    EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(identity,restored)["match"].toBool());
    QJsonArray inputs,soma,clock,replayInputs,replaySoma,replayClock;
    EXPECT_EQ(Waveform(model,frequency,nullptr,&inputs,&soma,&clock),
              Waveform(restored,frequency,nullptr,&replayInputs,&replaySoma,&replayClock));
    EXPECT_EQ(inputs,replayInputs);EXPECT_EQ(soma,replaySoma);EXPECT_EQ(clock,replayClock);
    EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(identity,restored)["match"].toBool());
    core.storage->ReturnObject(restored);core.storage->ReturnObject(model);
}
INSTANTIATE_TEST_SUITE_P(SingleRate,NativeArchive,::testing::Values(2000u,20000u));

void TelemetryFixture(unsigned int frequency)
{
    const auto& core = NmsdkTests::InitEngineForPulseLibTests();
    auto model = Prepared(frequency,true,true);
    auto channel = model->GetComponentL<NPulseChannel>("Dendrite2_3.ExcChannel",true);
    ASSERT_TRUE(channel);
    model->MaxCalculationDuration = 234567LL;
    channel->CalculationDurationThreshold = 345678LL;
    const auto before = NmsdkTools::ExportModelArchive(model,Metadata());
    model->StepDuration = 123456789ULL;
    channel->StepDuration = 987654321ULL;
    const auto after = NmsdkTools::ExportModelArchive(model,Metadata());
    // Compare the entire live graph snapshot, including retained bindings and
    // state. Separate image instances can have different transient buffers;
    // physical archives intentionally are not dynamic checkpoints of images.
    EXPECT_EQ(before["graph"],after["graph"]);
    EXPECT_EQ(NmsdkTools::ModelImageDefinitionsFingerprint(before["class_definitions"].toArray()),
              NmsdkTools::ModelImageDefinitionsFingerprint(after["class_definitions"].toArray()));
    EXPECT_EQ(model->StepDuration.GetData(),123456789ULL);
    EXPECT_EQ(channel->StepDuration.GetData(),987654321ULL);
    EXPECT_EQ(model->MaxCalculationDuration.GetData(),234567LL);
    EXPECT_EQ(channel->CalculationDurationThreshold.GetData(),345678LL);

    // Older signed XML with measured counters remains readable. This is a
    // physical import; retaining transient timing is not a checkpoint promise.
    auto legacy = before; auto graph = legacy["graph"].toObject(); USerStorageXML xml;
    ASSERT_TRUE(xml.Load(graph["native_xml"].toString().toStdString(),"TimeLearnerNativeGraph"));
    ASSERT_TRUE(xml.SelectNode(model->GetName())); ASSERT_TRUE(xml.SelectNode("State"));
    ASSERT_TRUE(xml.SelectNode("StepDuration")); ASSERT_TRUE(xml.SetNodeText("13579"));
    std::string bytes; ASSERT_TRUE(xml.Save(bytes));
    graph["native_xml"] = QString::fromStdString(bytes);
    graph["native_xml_sha256"] = QString::fromLatin1(QCryptographicHash::hash(QByteArray::fromStdString(bytes),QCryptographicHash::Sha256).toHex());
    legacy["graph"] = graph; Seal(legacy);
    auto imported = NmsdkTools::ImportModelArchive(legacy,core.storage,core.environment,"native-archive-fixture-v1");
    ASSERT_TRUE(imported);
    EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(graph["identity"].toObject(),imported)["match"].toBool());
    EXPECT_EQ(imported->MaxCalculationDuration.GetData(),234567LL);
    EXPECT_EQ(imported->GetComponentL<NPulseChannel>("Dendrite2_3.ExcChannel",true)->CalculationDurationThreshold.GetData(),345678LL);
    const auto normalized = NmsdkTools::ExportModelArchive(imported,Metadata());
    EXPECT_EQ(normalized["graph"].toObject()["identity"],before["graph"].toObject()["identity"]);
    USerStorageXML normalizedXml;
    ASSERT_TRUE(normalizedXml.Load(normalized["graph"].toObject()["native_xml"].toString().toStdString(),"TimeLearnerNativeGraph"));
    ASSERT_TRUE(normalizedXml.SelectNode(imported->GetName())); ASSERT_TRUE(normalizedXml.SelectNode("State"));
    ASSERT_TRUE(normalizedXml.SelectNode("StepDuration")); EXPECT_EQ(normalizedXml.GetNodeText(),"0");

    model->MaxCalculationDuration = 234568LL;
    const auto changedLimit = NmsdkTools::ExportModelArchive(model,Metadata());
    EXPECT_NE(changedLimit["graph"].toObject()["identity"],before["graph"].toObject()["identity"]);
    EXPECT_NE(changedLimit["sha256"],before["sha256"]);
    if(const char* output = std::getenv("TIMELEARNER_EXECUTION_OUTPUT"))
    {
        std::filesystem::create_directories(output);
        Write(QString::fromLocal8Bit(output)+"/telemetry-witness-"+QString::number(frequency)+".json",
            QJsonObject{{"kind","native_archive_telemetry_witness"},{"schema_version",1},
            {"frequency_hz",int(frequency)},{"before",before},{"after",after},{"legacy",legacy},
            {"normalized",normalized},{"changed_limit",changedLimit},
            {"live_root_duration",QString::number(qulonglong(model->StepDuration.GetData()))},
            {"live_channel_duration",QString::number(qulonglong(channel->StepDuration.GetData()))}});
    }
    core.storage->ReturnObject(imported); core.storage->ReturnObject(model);
    // Actual asymmetric matrix/boundary reconstruction in a separate process,
    // with complete actual-input, time, channel and soma arrays saved by gate.
    TransferFixture(frequency,true,true,true,true);
}
TEST(NativeArchiveTelemetry,At2000) { TelemetryFixture(2000); }
TEST(NativeArchiveTelemetry,At20000) { TelemetryFixture(20000); }

TEST(TimeLearnerModelArchive, BoundaryMustBeDeclaredUsedAndReboundByStableId)
{
    const auto& core = NmsdkTests::InitEngineForPulseLibTests();
    auto model = Prepared(2000);
    auto source = dynamic_pointer_cast<NConstGenerator>(core.storage->TakeObject("NPNeuronPosCGenerator"));
    auto replacement = dynamic_pointer_cast<NConstGenerator>(core.storage->TakeObject("NPNeuronPosCGenerator"));
    ASSERT_TRUE(source); ASSERT_TRUE(replacement);
    source->SetEnvironment(core.environment); source->Init();
    replacement->SetEnvironment(core.environment); replacement->Init();
    NmsdkTools::ModelBoundarySources ports{{&source->Output,"burst"}};
    EXPECT_FALSE(NmsdkTools::IdentifyModel(model,ports)["valid"].toBool()); // unused declaration
    ConnectBoundary(model,source.Get());
    const auto identity = NmsdkTools::IdentifyModel(model,ports);
    ASSERT_TRUE(identity["valid"].toBool()) << QJsonDocument(identity).toJson().constData();
    source->Output.Assign(1,1,17.); // A sampled stimulus is not model identity.
    EXPECT_EQ(identity["sha256"],NmsdkTools::IdentifyModel(model,ports)["sha256"]);
    auto duplicate = ports; duplicate[&replacement->Output] = "burst";
    EXPECT_FALSE(NmsdkTools::IdentifyModel(model,duplicate)["valid"].toBool());
    EXPECT_FALSE(NmsdkTools::IdentifyModel(model,{{nullptr,"burst"}})["valid"].toBool());
    const auto listeners = source->GetNumAConnectors("Output");
    auto archive = NmsdkTools::ExportModelArchive(model,Metadata(),ports);
    EXPECT_DOUBLE_EQ(source->Output(0,0),17.);
    EXPECT_EQ(source->GetNumAConnectors("Output"),listeners);
    EXPECT_TRUE(source->IsReady()); EXPECT_TRUE(source->IsInit());
    EXPECT_THROW(NmsdkTools::ImportModelArchive(archive,core.storage,core.environment,"native-archive-fixture-v1"),NmsdkTools::ModelArchiveError);
    EXPECT_THROW(NmsdkTools::ImportModelArchive(archive,core.storage,core.environment,"native-archive-fixture-v1",{{&replacement->Output,"wrong"}}),NmsdkTools::ModelArchiveError);
    auto restored = NmsdkTools::ImportModelArchive(archive,core.storage,core.environment,"native-archive-fixture-v1",{{&replacement->Output,"burst"}});
    EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(identity,restored,{{&replacement->Output,"burst"}})["match"].toBool());
    EXPECT_FALSE(NmsdkTools::VerifyModelIdentity(identity,restored,ports)["match"].toBool());
    const auto trace = Waveform(restored,2000,replacement.Get());
    EXPECT_EQ(trace.size(),200);
    EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(identity,model,ports)["match"].toBool());
    dynamic_pointer_cast<UNet>(restored)->BreakLinks(); restored->Free(); core.storage->ReturnObject(restored);
    model->BreakLinks(); model->Free(); core.storage->ReturnObject(model);
    core.storage->ReturnObject(replacement); core.storage->ReturnObject(source);
}

TEST(TimeLearnerModelArchive, RejectsMalformedArchiveBeforeRegistration)
{
    const auto& core = NmsdkTests::InitEngineForPulseLibTests();
    auto model = Prepared(2000); const auto archive = NmsdkTools::ExportModelArchive(model,Metadata());
    const auto classes = core.storage->GetNumClasses();
    auto corrupt = archive; corrupt["schema_version"] = 2;
    EXPECT_THROW(NmsdkTools::ImportModelArchive(corrupt,core.storage,core.environment,"native-archive-fixture-v1"),NmsdkTools::ModelArchiveError);
    corrupt = archive; corrupt["sha256"] = QString(64,'0');
    EXPECT_THROW(NmsdkTools::ImportModelArchive(corrupt,core.storage,core.environment,"native-archive-fixture-v1"),NmsdkTools::ModelArchiveError);
    EXPECT_THROW(NmsdkTools::ImportModelArchive(archive,core.storage,core.environment,"another-implementation"),NmsdkTools::ModelArchiveError);
    corrupt = archive; auto definitions = corrupt["class_definitions"].toArray(); definitions.removeAt(0);
    corrupt["class_definitions"] = definitions; Seal(corrupt);
    EXPECT_THROW(NmsdkTools::ImportModelArchive(corrupt,core.storage,core.environment,"native-archive-fixture-v1"),NmsdkTools::ModelArchiveError);
    corrupt = archive; auto graph = corrupt["graph"].toObject(); graph["native_xml"] = "corrupt"; corrupt["graph"] = graph; Seal(corrupt);
    EXPECT_THROW(NmsdkTools::ImportModelArchive(corrupt,core.storage,core.environment,"native-archive-fixture-v1"),NmsdkTools::ModelArchiveError);
    EXPECT_EQ(core.storage->GetNumClasses(),classes);
    auto imported = NmsdkTools::ImportModelArchive(archive,core.storage,core.environment,"native-archive-fixture-v1");
    ASSERT_TRUE(imported);
    core.storage->ReturnObject(imported); core.storage->ReturnObject(model);
}

void RejectInconsistentExistingImagePhysics(const QString& imageName)
{
    const auto& core = NmsdkTests::InitEngineForPulseLibTests();
    auto model = Prepared(2000);
    const auto identity = NmsdkTools::IdentifyModel(model);
    auto archive = NmsdkTools::ExportModelArchive(model,Metadata());
    auto definitions = archive["class_definitions"].toArray();
    bool changed = false;
    for(int i = 0; i < definitions.size(); ++i)
    {
        auto definition = definitions[i].toObject();
        if(definition["name"].toString() != imageName) continue;
        ASSERT_TRUE(core.storage->CheckClass(imageName.toStdString()));
        auto snapshot = definition["snapshot"].toObject();
        USerStorageXML xml;
        ASSERT_TRUE(xml.Load(snapshot["native_xml"].toString().toStdString(),"TimeLearnerNativeGraph"));
        ASSERT_TRUE(xml.SelectNode(snapshot["component_name"].toString().toStdString()));
        ASSERT_TRUE(xml.SelectNode("Parameters"));
        ASSERT_TRUE(xml.SelectNode("Capacity"));
        bool valid = false;
        const double capacity = QString::fromStdString(xml.GetNodeText()).toDouble(&valid);
        ASSERT_TRUE(valid && std::isfinite(capacity) && capacity > 0.);
        ASSERT_TRUE(xml.SetNodeText(QString::number(2. * capacity,'g',17).toStdString()));
        xml.SelectRoot();
        std::string bytes;
        ASSERT_TRUE(xml.Save(bytes));
        snapshot["native_xml"] = QString::fromStdString(bytes);
        snapshot["native_xml_sha256"] = QString::fromLatin1(QCryptographicHash::hash(
            QByteArray::fromStdString(bytes),QCryptographicHash::Sha256).toHex());
        // Keep the declared identity unchanged: all file hashes are valid, but
        // the native XML describes different physics. Existing registration
        // must not make this contradictory document acceptable.
        definition["snapshot"] = snapshot;
        definitions[i] = definition;
        changed = true;
        break;
    }
    ASSERT_TRUE(changed) << imageName.toStdString();
    archive["class_definitions"] = definitions;
    Seal(archive);
    const auto classes = core.storage->GetNumClasses();
    if(const char* output = std::getenv("TIMELEARNER_EXECUTION_OUTPUT"))
    {
        std::filesystem::create_directories(output);
        Write(QString::fromLocal8Bit(output) + "/contradictory-image-" + imageName + ".json",archive);
    }
    ExpectImportFailure(archive,"archive_model_mismatch");
    EXPECT_EQ(core.storage->GetNumClasses(),classes);
    EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(identity,model)["match"].toBool());
    model->BreakLinks();
    model->Free();
}

TEST(TimeLearnerModelArchive, RejectsContradictoryNativeImageXmlWithExistingClass)
{ RejectInconsistentExistingImagePhysics("NPChannel"); }

TEST(TimeLearnerModelArchive, RejectsContradictoryDerivedImageXmlWithExistingClass)
{ RejectInconsistentExistingImagePhysics("NPExcChannelBio"); }

TEST(TimeLearnerModelArchive, RejectsLostGraphInformationEvenWithUpdatedFileHashes)
{
    const auto& core = NmsdkTests::InitEngineForPulseLibTests(); auto model = Prepared(2000);
    auto archive = NmsdkTools::ExportModelArchive(model,Metadata());
    const auto classes = core.storage->GetNumClasses();
    ExpectImportFailure(EditXml(archive,{"Components","Dendrite2_3","Components","ExcSynapse2","Parameters","Resistance"},0),"missing_archive_parameter");
    ExpectImportFailure(EditXml(archive,{"Components","Dendrite2_2"},0),"archive_child_count_mismatch");
    ExpectImportFailure(EditXml(archive,{"Components","Dendrite2_3","Components","ExcSynapse2"},1),"archive_node_class_mismatch");
    EXPECT_EQ(core.storage->GetNumClasses(),classes);
    // Switching an automatic layout to a manual graph invalidates cached
    // soma and membrane indices. Publish only the rebuilt, initialized graph.
    const auto marker = model->OperationFailureSequence();
    model->StructureBuildMode = 0;
    ASSERT_FALSE(model->IsReady());
    ASSERT_TRUE(model->CreateLink("PosGenerator","Output","Dendrite1_1.ExcSynapse1","Input"));
    model->Build();
    model->Init();
    ASSERT_TRUE(model->IsReady() && model->IsInit());
    ASSERT_FALSE(model->HasOperationFailureSince(marker));
    archive = NmsdkTools::ExportModelArchive(model,Metadata());
    ExpectImportFailure(EditXml(archive,{"Links"},2),"archive_model_mismatch");
    core.storage->ReturnObject(model);
}

TEST(TimeLearnerModelArchive, CalibrationMustMatchActualZoneWithoutInventingAThresholdSignRule)
{
    const auto& core = NmsdkTests::InitEngineForPulseLibTests(); auto model = Prepared(2000);
    auto metadata = Metadata(); auto calibration = metadata["calibration"].toObject();
    calibration["threshold"] = .123; metadata["calibration"] = calibration;
    EXPECT_THROW(NmsdkTools::ExportModelArchive(model,metadata),NmsdkTools::ModelArchiveError);
    model->GetLTZone()->Threshold = 0.; calibration["threshold"] = 0.; metadata["calibration"] = calibration;
    const auto archive = NmsdkTools::ExportModelArchive(model,metadata);
    auto imported = NmsdkTools::ImportModelArchive(archive,core.storage,core.environment,"native-archive-fixture-v1");
    ASSERT_TRUE(imported); EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),imported)["match"].toBool());
    core.storage->ReturnObject(imported); core.storage->ReturnObject(model);
}

void RepeatedPrivateImageRestRoundtrip(unsigned int frequency)
{
    const auto& core = NmsdkTests::InitEngineForPulseLibTests();
    core.environment->DestroyModel();
    ASSERT_TRUE(core.environment->CreateModel("NModel"));
    auto clock = dynamic_pointer_cast<UNet>(core.environment->GetModel());
    ASSERT_TRUE(clock);
    clock->SetEnvironment(core.environment);
    clock->SetGlobalTimeStep(frequency);
    auto source = Prepared(frequency, true, true);
    ASSERT_TRUE(source);
    EXPECT_EQ(source->GetTimeStep(), frequency);
    const auto before = NmsdkTools::IdentifyModel(source);
    const auto original = NmsdkTools::ExportModelArchive(source, Metadata());
    ASSERT_FALSE(original["class_definitions"].toArray().isEmpty());
    for(int cycle = 0; cycle < 3; ++cycle)
    {
        auto imported = NmsdkTools::ImportModelArchive(original, core.storage, core.environment,
            "native-archive-fixture-v1");
        ASSERT_TRUE(imported) << "cycle=" << cycle;
        const auto again = NmsdkTools::ExportModelArchive(imported, Metadata());
        if(again != original)
        {
            // Preserve the actual production archives before reporting the
            // comparison failure. A shared-storage/order-dependent difference
            // must be diagnosed from its fields, without weakening equality.
            if(const char* output = std::getenv("TIMELEARNER_EXECUTION_OUTPUT"))
            {
                std::filesystem::create_directories(output);
                const auto prefix = QString::fromLocal8Bit(output) + "/image-rest-" +
                    QString::number(frequency) + "-cycle-" + QString::number(cycle);
                Write(prefix + "-before.json", original);
                Write(prefix + "-after.json", again);
            }
        }
        EXPECT_EQ(again["class_definitions"], original["class_definitions"])
            << "private image rest state must survive native import and pool reuse; cycle=" << cycle;
        EXPECT_EQ(again, original) << "cycle=" << cycle;
        EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(before, imported)["match"].toBool());
        // Keep the raw archive comparison above: a disconnected input shape
        // difference is evidence to diagnose, not permission to discard state.
        // Independently check whether that difference changes a native probe.
        QJsonArray sourceInputs, sourceSoma, sourceClock;
        QJsonArray importedInputs, importedSoma, importedClock;
        const auto sourceResponse = Waveform(source, frequency, nullptr,
            &sourceInputs, &sourceSoma, &sourceClock);
        const auto importedResponse = Waveform(imported, frequency, nullptr,
            &importedInputs, &importedSoma, &importedClock);
        EXPECT_EQ(importedInputs, sourceInputs) << "cycle=" << cycle;
        EXPECT_EQ(importedClock, sourceClock) << "cycle=" << cycle;
        EXPECT_EQ(importedResponse, sourceResponse) << "cycle=" << cycle;
        EXPECT_EQ(importedSoma, sourceSoma) << "cycle=" << cycle;
        double peak = 0.;
        for(const auto& value : sourceSoma) peak = std::max(peak, std::abs(value.toDouble()));
        EXPECT_GT(peak, 0.) << "silent fixture cannot confirm response preservation";
        if(const char* output = std::getenv("TIMELEARNER_EXECUTION_OUTPUT"))
        {
            std::filesystem::create_directories(output);
            Write(QString::fromLocal8Bit(output) + "/image-rest-response-" +
                QString::number(frequency) + "-cycle-" + QString::number(cycle) + ".json",
                QJsonObject{{"frequency_hz", int(frequency)}, {"cycle", cycle},
                    {"source_inputs", sourceInputs}, {"imported_inputs", importedInputs},
                    {"source_clock", sourceClock}, {"imported_clock", importedClock},
                    {"source_channel_response", sourceResponse}, {"imported_channel_response", importedResponse},
                    {"source_soma_response", sourceSoma}, {"imported_soma_response", importedSoma}});
        }
        core.storage->ReturnObject(imported);
    }
    EXPECT_EQ(NmsdkTools::IdentifyModel(source), before);
    core.storage->ReturnObject(source);
}

TEST(NativeImageRestSnapshot, RepeatedArchiveAndPoolReuseAt2000)
{
    RepeatedPrivateImageRestRoundtrip(2000);
}

TEST(NativeImageRestSnapshot, RepeatedArchiveAndPoolReuseAt20000)
{
    RepeatedPrivateImageRestRoundtrip(20000);
}

QJsonObject RewriteFeedbackBuffer(QJsonObject snapshot,const std::vector<std::string>& componentPath,
                                 const char* rows,const char* cols,const char* value)
{
    USerStorageXML xml;
    if(!xml.Load(snapshot["native_xml"].toString().toStdString(),"TimeLearnerNativeGraph") ||
       !xml.SelectNode(snapshot["component_name"].toString().toStdString()))
        throw std::runtime_error("fixture feedback XML root missing");
    for(const auto& name:componentPath)
        if(!xml.SelectNode(name))throw std::runtime_error("fixture feedback component missing");
    if(!xml.SelectNode("State") || !xml.SelectNode("InputFeedbackSignal") ||
       !xml.SetNodeAttribute("Rows",rows) || !xml.SetNodeAttribute("Cols",cols) || !xml.SetNodeText(value))
        throw std::runtime_error("fixture feedback buffer missing");
    xml.SelectRoot();std::string bytes;
    if(!xml.Save(bytes))throw std::runtime_error("fixture feedback XML Save failed");
    snapshot["native_xml"]=QString::fromStdString(bytes);
    snapshot["native_xml_sha256"]=QString::fromLatin1(QCryptographicHash::hash(
        QByteArray::fromStdString(bytes),QCryptographicHash::Sha256).toHex());
    return snapshot;
}

QJsonObject WithPrivateFeedbackBuffer(QJsonObject archive,const char* rows,const char* cols,const char* value)
{
    auto definitions=archive["class_definitions"].toArray();bool changed=false;
    for(int i=0;i<definitions.size();++i)
    {
        auto definition=definitions[i].toObject();
        if(definition["kind"]!=QJsonValue("derived_image") ||
           definition["base_class"]!=QJsonValue("NPMembraneBio"))continue;
        definition["snapshot"]=RewriteFeedbackBuffer(definition["snapshot"].toObject(),{},rows,cols,value);
        definitions[i]=definition;changed=true;break;
    }
    if(!changed)throw std::runtime_error("fixture native membrane image missing");
    archive["class_definitions"]=definitions;Seal(archive);return archive;
}

TEST(NativeImageRestSnapshot, LegacyNeutralPrivateFeedbackCacheHasCanonicalDefinition)
{
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();auto source=Prepared(2000,true,true);
    const auto identity=NmsdkTools::IdentifyModel(source);
    const auto original=NmsdkTools::ExportModelArchive(source,Metadata());
    const auto empty=WithPrivateFeedbackBuffer(original,"0","0","");
    const auto legacy=WithPrivateFeedbackBuffer(original,"1","1","0");
    const auto originalBytes=QJsonDocument(original).toJson(QJsonDocument::Compact);
    const auto emptyBytes=QJsonDocument(empty).toJson(QJsonDocument::Compact);
    const auto legacyBytes=QJsonDocument(legacy).toJson(QJsonDocument::Compact);
    const auto unchanged=[&] {
        EXPECT_EQ(QJsonDocument(original).toJson(QJsonDocument::Compact),originalBytes);
        EXPECT_EQ(QJsonDocument(empty).toJson(QJsonDocument::Compact),emptyBytes);
        EXPECT_EQ(QJsonDocument(legacy).toJson(QJsonDocument::Compact),legacyBytes);
        EXPECT_EQ(NmsdkTools::IdentifyModel(source),identity);
    };
    EXPECT_EQ(original,empty) << "new class image definitions must already use the canonical empty cache";
    EXPECT_NE(legacy,empty);
    for(unsigned repeat=0;repeat<2;++repeat){
        EXPECT_TRUE(NmsdkTools::SamePortableModelArchive(empty,legacy));unchanged();
        EXPECT_TRUE(NmsdkTools::SamePortableModelArchive(legacy,empty));unchanged();
        EXPECT_TRUE(NmsdkTools::SamePortableModelArchive(empty,empty));unchanged();
        EXPECT_TRUE(NmsdkTools::SamePortableModelArchive(legacy,legacy));unchanged();
    }
    // Comparison leaves both signed documents and the live model untouched.
    EXPECT_NE(legacy,empty);
    EXPECT_EQ(NmsdkTools::IdentifyModel(source),identity);
    core.storage->ReturnObject(source);
}

TEST(NativeImageRestSnapshot, NonNeutralAndWiderPrivateFeedbackBuffersRemainDistinct)
{
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();auto source=Prepared(2000,true,true);
    const auto original=NmsdkTools::ExportModelArchive(source,Metadata());
    EXPECT_FALSE(NmsdkTools::SamePortableModelArchive(original,WithPrivateFeedbackBuffer(original,"1","1","0.5")));
    EXPECT_FALSE(NmsdkTools::SamePortableModelArchive(original,WithPrivateFeedbackBuffer(original,"1","2","0 0")));
    auto legacy=WithPrivateFeedbackBuffer(original,"1","1","0");
    legacy["sha256"]="unverified";
    EXPECT_FALSE(NmsdkTools::SamePortableModelArchive(original,legacy));
    core.storage->ReturnObject(source);
}

TEST(NativeImageRestSnapshot, GraphInputStateIsNotAClassImageCache)
{
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();auto source=Prepared(2000,true,true);
    const auto original=NmsdkTools::ExportModelArchive(source,Metadata());auto empty=original,one=original;
    empty["graph"]=RewriteFeedbackBuffer(original["graph"].toObject(),{"Components","Soma1"},"0","0","");Seal(empty);
    one["graph"]=RewriteFeedbackBuffer(original["graph"].toObject(),{"Components","Soma1"},"1","1","0");Seal(one);
    EXPECT_FALSE(NmsdkTools::SamePortableModelArchive(empty,one));
    core.storage->ReturnObject(source);
}
}
