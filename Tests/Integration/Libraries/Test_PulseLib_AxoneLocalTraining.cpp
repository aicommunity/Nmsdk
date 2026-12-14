#include <gtest/gtest.h>
#include "TimeLearner/AxoneLocalTraining.h"
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/ModelIdentity.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "NNeuronAxoneTimeLearner.h"
#include "NPulseLTZone.h"
#include "NPulseSynapseCommon.h"
#include "../../../Rdk/Core/Engine/UClassImageRegistry.h"
#include "../Support/ConsoleLikeInit.h"
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <locale>
#include <sstream>

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
constexpr unsigned Frequency=2000,EndTick=600;
void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
class AxoneLocalPhysicalCheck:public ::testing::Test {
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> environment;UEPtr<UNet> model;ULongTime oldTime=0;
    UEPtr<NDatasetMatrix> dataset;UEPtr<NAxoneTreeChain> tree;UEPtr<NPulseNeuron> receiver;UEPtr<NNeuronAxoneTimeLearner> trainer;
    AxoneNativeProbeBindings physical;AxoneLocalFeedbackBindings feedback;AxoneLocalTrainingConfig configuration;
    std::ostringstream csv;unsigned samples=0,trials=0;double maximumFeedbackOrigin=0.;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(environment);oldTime=environment->GetTime().GetTime();environment->DestroyModel();
        environment->SetUseIndTimeStepFlag(false);ASSERT_TRUE(environment->CreateModel("NModel"));
        model=dynamic_pointer_cast<UNet>(environment->GetModel());ASSERT_TRUE(model);model->SetGlobalTimeStep(Frequency);environment->GetTime().SetTime(0);
    }
    void TearDown()override{if(trainer)trainer->CancelSession("local_fixture_teardown");if(model)model->BreakLinks();
        if(environment){environment->DestroyModel();environment->GetTime().SetTime(oldTime);}}
    template<class T> UEPtr<T> Attach(const std::string& image,const std::string& name){
        auto object=dynamic_pointer_cast<T>(storage->TakeObject(image));Need(bool(object),"local_fixture_factory");object->Name=name;
        object->SetEnvironment(environment);object->UnInit();object->SetGlobalTimeStep(Frequency);UEPtr<UContainer> base=object;
        Need(model->AddComponent(base)!=ForbiddenId,"local_fixture_attach");return object;
    }
    void Save(const std::string& name,const QByteArray& bytes){
        const auto output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");if(!output)return;
        const auto folder=QDir(QString::fromLocal8Bit(output)).filePath("AxoneLocalTraining/"+QString::fromLatin1(::testing::UnitTest::GetInstance()->current_test_info()->name()));
        Need(QDir().mkpath(folder),"local_fixture_directory");QFile file(QDir(folder).filePath(QString::fromStdString(name)));
        Need(file.open(QIODevice::WriteOnly|QIODevice::NewOnly) && file.write(bytes)==bytes.size() && file.flush(),"local_fixture_save");
    }
    void Generator(UEPtr<NDatasetMatrix> data){
        auto source=data->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Need(bool(source),"local_fixture_generator");
        data->StateGeneration=2;data->Delay=2.;data->LoopSamples=false;data->AdvanceSampleAfterBurst=false;
        source->Amplitude=1.;source->PulseLength=.001;source->FrequencyDeviation=0.;source->UseTransitSignal=false;source->UsePatternOutput=false;
    }
    void Prepare(unsigned count=2,AxoneLocalFeedbackMode mode=AxoneLocalFeedbackMode::PhysicalTeacher,bool plasticity=true,
                 unsigned learning=1,bool sharedRoute=false,double maxDelay=.1){
        const std::string suffix=::testing::UnitTest::GetInstance()->current_test_info()->name();
        StorageProfileSpec profile;profile.name="AxoneLocalPhysical_"+suffix;profile.neuronBaseClass="NSPNeuronGen";profile.frequencyHz=Frequency;
        profile.initialThreshold=1.;profile.body.feedbackGain=2.;profile.body.excChannel.capacity=1e-9;profile.body.inhChannel.capacity=1e-9;
        const auto images=RegisterStorageProfile(storage,environment,profile);
        NativeModelSpec spec;spec.frequencyHz=Frequency;spec.neuronClass=images.neuronClass;spec.initialIsi.assign(count,.08);spec.initialIsi[0]=.01;
        spec.inputs.assign(count,NativeInitialInput{1,1,86e6});spec.allocatedCableLengths.assign(count,1);spec.editPolicy.maximumCableLength=1;
        const auto built=ConstructNativeLearnerModel(*model,spec);Need(built.status==NativeModelBuildStatus::Constructed,built.reason.c_str());
        dataset=model->GetComponentL<NDatasetMatrix>("DatasetMatrix",true);receiver=model->GetComponentL<NPulseNeuron>("Neuron",true);Need(dataset && receiver,"local_fixture_receiver");Generator(dataset);
        auto zone=dynamic_pointer_cast<NPulseLTZone>(storage->TakeObject("NPLTZone"));Need(bool(zone),"local_fixture_lt");
        zone->SetEnvironment(environment);zone->SetGlobalTimeStep(Frequency);zone->Threshold=.02;zone->ThresholdOff=0.;zone->TimeConstant=.00144;
        zone->UseLTZIntegtation=true;zone->UseSpikeStabilizer=true;zone->PulseAmplitude=1.;zone->Init();zone->Reset();
        const auto ltName="AxoneLocalPhysicalLT_"+suffix;UEPtr<UContainer> ltImage=zone;RegisterClassImage(storage,ltName,ltImage);storage->ReturnObject(zone);
        tree=Attach<NAxoneTreeChain>("NAxoneTreeChain","Axon");QJsonArray sections{QJsonObject{{"id","Stem"},{"parent",""},{"attach_segment",0},{"carrier","NAxoneChain"},{"segments",1}}};
        QJsonObject ports;QJsonArray bindings;
        for(unsigned i=0;i<count;++i){const auto leaf="Leaf"+std::to_string(i+1),port="p"+std::to_string(i+1),bank="Dendrite"+std::to_string(i+1)+"_1";
            sections.append(QJsonObject{{"id",QString::fromStdString(leaf)},{"parent","Stem"},{"attach_segment",1},{"carrier","NAxoneChainAndDelay"},{"segments",3},{"internode_delay_s",.002}});
            ports[QString::fromStdString(port)]=QString::fromStdString(leaf);bindings.append(QJsonObject{{"port",QString::fromStdString(port)},{"membrane",QString::fromStdString(bank)},{"internode",1}});
            physical.paths.push_back({"axon_"+port,port,bank,"Soma"+std::to_string(i+1)});}
        tree->Topology=QJsonDocument(QJsonObject{{"schema_version",1},{"sections",sections},{"ports",ports},{"output_port",QString::fromStdString("p"+std::to_string(count))}}).toJson(QJsonDocument::Compact).toStdString();
        tree->Build();auto stem=tree->GetComponentL<NAxoneChain>("Stem",true);Need(bool(stem),"local_fixture_stem");stem->LTZoneClassName=ltName;stem->Build();
        for(const auto& p:physical.paths){auto leaf=dynamic_pointer_cast<NAxoneChainAndDelay>(tree->GetPortComponent(p.port));Need(bool(leaf),"local_fixture_leaf");leaf->LTZoneClassName=ltName;leaf->Build();
            const auto destination="Neuron."+p.membranePath+".ExcSynapse1";model->BreakLink("DatasetMatrix.Generator1","Output",destination,"Input");
            auto synapse=model->GetComponentL<NPulseSynapseCommon>(destination,true);Need(bool(synapse),"local_fixture_synapse");synapse->Input.DetachFrom();
            const auto output=tree->ResolvePortPath(p.port);const auto dot=output.rfind('.');Need(dot!=std::string::npos,"local_fixture_port");
            Need(model->CreateLink("Axon."+output.substr(0,dot),output.substr(dot+1),destination,"Input"),"local_fixture_terminal_link");}
        Need(model->CreateLink("DatasetMatrix.Generator1","Output","Axon","Input"),"local_fixture_tree_source");
        if(mode==AxoneLocalFeedbackMode::PhysicalTeacher){
            feedback.teacherDataset=Attach<NDatasetMatrix>("NDatasetMatrix","Teacher");auto data=feedback.teacherDataset;
            data->NumSamples=1;data->NumFeatures=1;data->MaxSpikesPerFeature=1;data->PulseGeneratorClassName="NPulseGeneratorTransit";
            MDMatrix<double> pattern;pattern.Assign(1,1,.03);MDMatrix<int> classes;classes.Assign(1,1,1);data->MatrixData=pattern;data->MatrixClasses=classes;
            data->Iteration=0;data->TimeGeneration=1.;data->Build();Generator(data);
        }
        for(unsigned i=0;i<count;++i){
            if(sharedRoute && i){feedback.routes.push_back(feedback.routes.front());continue;}
            auto route=Attach<NAxoneDelay>("NAxoneDelay","Feedback"+std::to_string(i+1));route->DelayTime=.002;route->Build();feedback.routes.push_back(route);
            Need(model->CreateLink(mode==AxoneLocalFeedbackMode::PhysicalTeacher?"Teacher.Generator1":"Neuron","Output",route->GetName(),"Input"),"local_fixture_feedback_link");
        }
        trainer=Attach<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","Trainer");trainer->ControllerVersion=3;
        trainer->MaximumPresentations=int(2*count+learning);trainer->MaximumInternodeDelay=maxDelay;
        trainer->PathBindings=QJsonDocument(QJsonObject{{"schema_version",1},{"paths",bindings}}).toJson(QJsonDocument::Compact).toStdString();
        Need(model->SetComponentPosition("DatasetMatrix",0) && model->SetComponentPosition("Axon",1) && model->SetComponentPosition("Neuron",2) &&
            model->SetComponentPosition("Trainer",model->GetNumComponents()-1),"local_fixture_root_order");
        const auto marker=model->OperationFailureSequence();model->Init();model->Reset();Need(!model->HasOperationFailureSince(marker),"local_fixture_initialization");
        physical.network=model;physical.dataset=dataset;physical.tree=tree;physical.receiver=receiver;
        configuration.sourceIsi=spec.initialIsi;configuration.endTick=EndTick;configuration.maximumPresentations=2*count+learning;
        configuration.learningPresentations=learning;configuration.maximumDelayTicks=unsigned(std::floor(maxDelay*Frequency));configuration.feedbackMode=mode;
        configuration.plasticityEnabled=plasticity;configuration.teacherFirstIsi=.03;configuration.tolerances={1e-5,0.,.0001};
        configuration.rules.assign(count,AxoneLocalTimingParameters{.02,.005,.001,.002});
        auto& p=configuration.protocol;p.schemaVersion=3;p.routing=ProbeRouting::AxoneFullBurst;p.revision="axone_local_physical_v1";p.sampleId=suffix;
        p.patternHash=NmsdkTools::CanonicalModelDataSha256([&]{QJsonArray values;for(double value:spec.initialIsi)values.append(value);return values;}()).toStdString();
        p.originStimulusId="pulse0";for(unsigned i=0;i<count;++i){const auto stimulus="pulse"+std::to_string(i);p.inputs.push_back({physical.paths[i].id,stimulus});p.stimulusIds.push_back(stimulus);}
        p.maximumSampleGap=1./Frequency;p.stimulusProfile=StimulusProfile{"NPulseGeneratorTransit",1.,.001,double(Frequency),0.,false,false};
        p.waveAssignment=WaveAssignmentPolicy::OrderedWholeBurst;p.peakSelection=PeakSelectionPolicy::AssignedBurstWave;
        configuration.onSample=[this](const AxoneLocalSample& sample){Need(sample.physical.tick==samples++,"local_fixture_sample_tick");
            maximumFeedbackOrigin=std::max(maximumFeedbackOrigin,std::abs(sample.feedbackOrigin));
            csv<<sample.physical.tick<<','<<sample.physical.time<<','<<sample.physical.source;
            for(double value:sample.physical.terminals)csv<<','<<value;for(double value:sample.physical.somas)csv<<','<<value;
            csv<<','<<sample.physical.decisionPotential<<','<<sample.physical.neuronOutput<<','<<sample.feedbackOrigin;
            for(double value:sample.feedback)csv<<','<<value;csv<<'\n';};
    }
    std::vector<unsigned> DelayTicks(){std::vector<unsigned> result;for(unsigned i=1;i<=physical.paths.size();++i){
        auto delay=tree->GetComponentL<NAxoneDelay>("Leaf"+std::to_string(i)+".Delay1",true);Need(bool(delay),"local_fixture_delay");
        result.push_back(unsigned(std::floor(delay->DelayTime.GetData()*Frequency)));}return result;}
    void Run(){
        trainer->BeginLocalTraining(::testing::UnitTest::GetInstance()->current_test_info()->name(),feedback,configuration);
        while(const auto request=trainer->NextLocalPresentation()){
            ASSERT_LT(trials,configuration.maximumPresentations);samples=0;csv.str("");csv.clear();csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"tick,time,source";
            for(unsigned i=1;i<=physical.paths.size();++i)csv<<",path"<<i;for(unsigned i=1;i<=physical.paths.size();++i)csv<<",soma"<<i;
            csv<<",lt_input,neuron_output,feedback_origin";for(unsigned i=1;i<=physical.paths.size();++i)csv<<",feedback"<<i;csv<<'\n';
            environment->GetTime().SetTime(0);model->Reset();trainer->BeginLocalPresentation();const auto marker=model->OperationFailureSequence();
            for(unsigned tick=0;tick<=EndTick;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
            auto result=trainer->FinishLocalPresentation();ASSERT_FALSE(model->HasOperationFailureSince(marker));ASSERT_EQ(samples,EndTick+1);
            ASSERT_TRUE(result.captureComplete);ASSERT_TRUE(result.packetPreserved);
            NativeProbeResult transport;transport.status=NativeProbeStatus::Completed;transport.prepared=result.evidence.prepared;
            transport.observation=result.evidence.observation;transport.currentBaseRevision=result.evidence.prepared.baseModelRevision;transport.requestedSpecification=result.requestedSpecification;
            transport.reasons=result.reasons;transport.requiresFreshVerification=!result.evidence.observation.valid;
            const auto artifact="probe"+std::to_string(trials++);Save(artifact+".csv",QByteArray::fromStdString(csv.str()));
            Save(artifact+".json",QJsonDocument(QJsonObject{{"kind","axone_local_native_probe"},{"purpose",QString::fromStdString(request->purpose)},
                {"evidence",EncodeNativeProbeEvidence(transport)},{"tree_model_identity",result.treeModelIdentity},{"receiver_model_identity",result.receiverModelIdentity},
                {"identity",result.identity},{"capture_complete",result.captureComplete},{"packet_preserved",result.packetPreserved}}).toJson());
        }
        const auto report=trainer->LocalTrainingReport();Save("attempt.json",QJsonDocument(report).toJson());
        EXPECT_EQ(trials,configuration.maximumPresentations);EXPECT_EQ(report["complete_physical_windows"].toInt(),int(trials));
    }
    void RevisionMode(bool observed,AxoneLocalFeedbackMode mode){
        Prepare(2,mode,true,2);configuration.feedbackRevisionObservers=observed;Run();
        const auto checks=trainer->LocalTrainingReport()["feedback_identity_checks"].toObject();
        EXPECT_EQ(checks["mode"].toString(),observed?QString("revision_observers"):QString("full_reference"));
        EXPECT_TRUE(checks["every_sample_checked"].toBool());EXPECT_TRUE(checks["forced_full_boundary_checks"].toBool());
        const auto reads=checks["route_full_reads"].toString().toULongLong(),hits=checks["route_cache_hits"].toString().toULongLong();
        if(observed){EXPECT_GT(hits,qulonglong(trials*EndTick));EXPECT_LT(reads,hits);
            EXPECT_EQ(checks["full_auxiliary_reads"].toString().toULongLong(),1u);
            if(mode==AxoneLocalFeedbackMode::PhysicalTeacher){
                EXPECT_GT(checks["teacher_cache_hits"].toString().toULongLong(),qulonglong(trials*EndTick/2));
                EXPECT_LT(checks["teacher_normalizations"].toString().toULongLong(),qulonglong(trials*20));}}
        else{EXPECT_EQ(reads,0u);EXPECT_EQ(hits,0u);
            EXPECT_GT(checks["full_auxiliary_reads"].toString().toULongLong(),qulonglong(trials*EndTick));}
        QJsonArray ticks;for(unsigned value:DelayTicks())ticks.append(int(value));
        Save("observer-mode.json",QJsonDocument(QJsonObject{{"checks",checks},{"final_delay_ticks",ticks},
            {"windows",int(trials)},{"samples_per_window",int(EndTick+1)},{"classification_evaluated",false}}).toJson());
    }
};
TEST_F(AxoneLocalPhysicalCheck, PhysicalTeacherUpdatesOnlyThePrivateNonreferenceDelay){
    Prepare();const auto before=DelayTicks();Run();const auto after=DelayTicks();ASSERT_EQ(after.size(),2u);
    EXPECT_NE(after[0],before[0]);EXPECT_EQ(after[1],before[1]);const auto report=trainer->LocalTrainingReport();
    EXPECT_EQ(report["learning_presentations"].toInt(),1);EXPECT_EQ(report["model_epoch"].toInt(),1);EXPECT_FALSE(trainer->IsTrained());
}
TEST_F(AxoneLocalPhysicalCheck, FrozenPlasticityRetainsPhysicalDelaysDespiteMeasuredLocalProposals){
    Prepare(2,AxoneLocalFeedbackMode::PhysicalTeacher,false);const auto before=DelayTicks();Run();EXPECT_EQ(DelayTicks(),before);
    const auto report=trainer->LocalTrainingReport();EXPECT_EQ(report["model_epoch"].toInt(),0);EXPECT_FALSE(trainer->IsTrained());
}
TEST_F(AxoneLocalPhysicalCheck, ReceiverActivityModeKeepsSilenceWithoutInventingATeacher){
    Prepare(2,AxoneLocalFeedbackMode::ReceiverActivity);const auto before=DelayTicks();Run();EXPECT_EQ(DelayTicks(),before);
    EXPECT_DOUBLE_EQ(maximumFeedbackOrigin,0.);
    const auto report=trainer->LocalTrainingReport();EXPECT_EQ(report["model_epoch"].toInt(),0);EXPECT_FALSE(trainer->IsTrained());
}
TEST_F(AxoneLocalPhysicalCheck, IdenticalPlasticPathsRemainIdenticalWithACommonDeliveredTeacher){
    Prepare(3,AxoneLocalFeedbackMode::PhysicalTeacher,true,2,true);Run();const auto delays=DelayTicks();ASSERT_EQ(delays.size(),3u);
    EXPECT_EQ(delays[0],delays[1]);EXPECT_EQ(delays[2],4u);const auto edits=trainer->LocalTrainingReport()["edit_journal"].toArray();
    ASSERT_EQ(edits.size(),2);for(const auto& entry:edits){const auto delta=entry.toObject()["increments_s"].toArray();EXPECT_EQ(delta[0],delta[1]);}
}
TEST_F(AxoneLocalPhysicalCheck, ChangedFeedbackRouteDuringAWindowInvalidatesTheLocalObservation){
    Prepare();trainer->BeginLocalTraining("changed_feedback",feedback,configuration);ASSERT_TRUE(trainer->NextLocalPresentation());
    model->Reset();trainer->BeginLocalPresentation();feedback.routes[0]->DelayTime=.003;model->Calculate();
    const auto result=trainer->FinishLocalPresentation();EXPECT_FALSE(result.evidence.observation.valid);EXPECT_EQ(trainer->State.GetData(),"InvalidObservation");EXPECT_FALSE(trainer->IsTrained());
    Save("changed-feedback.json",QJsonDocument(trainer->LocalTrainingReport()).toJson());
}
TEST_F(AxoneLocalPhysicalCheck, CoordinatorMustResetActualFeedbackNodesBeforeEachPresentation){
    Prepare();trainer->BeginLocalTraining("missing_aux_reset",feedback,configuration);ASSERT_TRUE(trainer->NextLocalPresentation());
    dataset->Reset();tree->Reset();receiver->Reset();EXPECT_THROW(trainer->BeginLocalPresentation(),std::invalid_argument);EXPECT_FALSE(trainer->IsTrained());
    Save("missing-feedback-reset.json",QJsonDocument(trainer->LocalTrainingReport()).toJson());
}
TEST_F(AxoneLocalPhysicalCheck, LocalAndTerminalControllersUseTheSameExclusiveLeaseRegistry){
    Prepare();trainer->BeginLocalTraining("local_lease_owner",feedback,configuration);model->Reset();
    // Exercise the shared lease registry at a quiescent boundary. The extra
    // controller is not part of the declared local-training network: do not
    // calculate that network or start another local presentation after adding it.
    auto other=Attach<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","OtherTrainer");other->ControllerVersion=1;other->PathBindings=trainer->PathBindings.GetData();
    other->MaximumInternodeDelay=.1;other->Init();other->Reset();
    try{other->BeginSession("conflicting_terminal_owner");FAIL()<<"A second controller acquired an occupied terminal delay";}
    catch(const std::invalid_argument& error){EXPECT_STREQ(error.what(),"NNeuronAxoneTimeLearner: another_controller_owns_terminal_delay");}
    trainer->CancelSession("release_for_control");EXPECT_NO_THROW(other->BeginSession("terminal_owner_after_release"));other->CancelSession("control_done");
}
TEST_F(AxoneLocalPhysicalCheck, FrozenManuallyAlignedControlNeedsItsOwnFreshFinalVerification){
    Prepare(2,AxoneLocalFeedbackMode::PhysicalTeacher,false);auto delay=tree->GetComponentL<NAxoneDelay>("Leaf1.Delay1",true);ASSERT_TRUE(delay);delay->DelayTime=.082;model->Reset();
    Run();EXPECT_TRUE(trainer->IsTrained());const auto report=trainer->LocalTrainingReport();EXPECT_EQ(report["model_epoch"].toInt(),0);
    EXPECT_TRUE(report["final_certificate"].toObject()["exact"].toBool());EXPECT_EQ(DelayTicks()[0],164u);EXPECT_EQ(DelayTicks()[1],4u);
}
// Paired physical traces are compared independently after the native gate.
// The distinct class-image names belong to these fixtures, not to dynamics.
TEST_F(AxoneLocalPhysicalCheck, FullReferenceTeacherIdentityTrace){RevisionMode(false,AxoneLocalFeedbackMode::PhysicalTeacher);}
TEST_F(AxoneLocalPhysicalCheck, RevisionObserverTeacherIdentityTrace){RevisionMode(true,AxoneLocalFeedbackMode::PhysicalTeacher);}
TEST_F(AxoneLocalPhysicalCheck, FullReferenceActivityIdentityTrace){RevisionMode(false,AxoneLocalFeedbackMode::ReceiverActivity);}
TEST_F(AxoneLocalPhysicalCheck, RevisionObserverActivityIdentityTrace){RevisionMode(true,AxoneLocalFeedbackMode::ReceiverActivity);}
TEST_F(AxoneLocalPhysicalCheck, ChangedTeacherDatasetDelayIsRejectedByRevisionObservers){
    Prepare();configuration.feedbackRevisionObservers=true;trainer->BeginLocalTraining("changed_teacher_dataset",feedback,configuration);
    ASSERT_TRUE(trainer->NextLocalPresentation());model->Reset();trainer->BeginLocalPresentation();feedback.teacherDataset->Delay=3.;model->Calculate();
    trainer->FinishLocalPresentation();EXPECT_EQ(trainer->State.GetData(),"InvalidObservation");EXPECT_FALSE(trainer->IsTrained());
    Save("changed-teacher-dataset.json",QJsonDocument(trainer->LocalTrainingReport()).toJson());
}
TEST_F(AxoneLocalPhysicalCheck, ChangedTeacherPulseWidthIsRejectedByRevisionObservers){
    Prepare();configuration.feedbackRevisionObservers=true;trainer->BeginLocalTraining("changed_teacher_width",feedback,configuration);
    ASSERT_TRUE(trainer->NextLocalPresentation());model->Reset();trainer->BeginLocalPresentation();
    auto source=feedback.teacherDataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(source);source->PulseLength=.002;model->Calculate();
    trainer->FinishLocalPresentation();EXPECT_EQ(trainer->State.GetData(),"InvalidObservation");EXPECT_FALSE(trainer->IsTrained());
    Save("changed-teacher-width.json",QJsonDocument(trainer->LocalTrainingReport()).toJson());
}
TEST_F(AxoneLocalPhysicalCheck, ReboundFeedbackInputIsRejectedByRevisionObservers){
    Prepare();configuration.feedbackRevisionObservers=true;trainer->BeginLocalTraining("rebound_feedback",feedback,configuration);
    ASSERT_TRUE(trainer->NextLocalPresentation());model->Reset();trainer->BeginLocalPresentation();
    ASSERT_TRUE(model->BreakLink("Teacher.Generator1","Output","Feedback1","Input"));feedback.routes[0]->Input.DetachFrom();
    ASSERT_TRUE(model->CreateLink("Neuron","Output","Feedback1","Input"));model->Calculate();trainer->FinishLocalPresentation();
    EXPECT_EQ(trainer->State.GetData(),"InvalidObservation");EXPECT_FALSE(trainer->IsTrained());
    Save("rebound-feedback.json",QJsonDocument(trainer->LocalTrainingReport()).toJson());
}
TEST_F(AxoneLocalPhysicalCheck, NormalizedTeacherFrequencyStillRequiresActualOneShotState){
    Prepare();configuration.feedbackRevisionObservers=true;const auto base=configuration.onSample;
    auto source=feedback.teacherDataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(source);
    configuration.onSample=[base,source](const AxoneLocalSample& sample){base(sample);if(sample.physical.tick==EndTick)source->Frequency=17.;};
    trainer->BeginLocalTraining("changed_teacher_one_shot",feedback,configuration);ASSERT_TRUE(trainer->NextLocalPresentation());
    model->Reset();trainer->BeginLocalPresentation();for(unsigned tick=0;tick<=EndTick;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
    trainer->FinishLocalPresentation();const auto report=trainer->LocalTrainingReport();
    EXPECT_EQ(trainer->State.GetData(),"InvalidObservation");EXPECT_EQ(report["reason"].toString(),QString("axone_local_teacher_one_shot_control_changed"));
    EXPECT_FALSE(trainer->IsTrained());Save("changed-teacher-one-shot.json",QJsonDocument(report).toJson());
}
TEST_F(AxoneLocalPhysicalCheck, ZeroTeacherRequiresExplicitReferenceDiagnostic){
    Prepare();configuration.teacherAmplitude=0.;
    auto teacher=feedback.teacherDataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(teacher);teacher->Amplitude=0.;
    EXPECT_THROW(trainer->BeginLocalTraining("unadmitted_zero_teacher",feedback,configuration),std::invalid_argument);
    EXPECT_FALSE(trainer->IsTrained());
}
TEST_F(AxoneLocalPhysicalCheck, DiagnosticZeroTeacherCapturesOneWindowWithoutUpdatesOrCertificate){
    Prepare();configuration.diagnosticReferenceOnly=true;configuration.teacherAmplitude=0.;
    auto teacher=feedback.teacherDataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(teacher);teacher->Amplitude=0.;
    const auto before=DelayTicks();trainer->BeginLocalTraining("diagnostic_zero_teacher",feedback,configuration);
    const auto request=trainer->NextLocalPresentation();ASSERT_TRUE(request);EXPECT_EQ(request->purpose,"CapturingReferences");EXPECT_EQ(request->inputIndex,0u);
    model->Reset();trainer->BeginLocalPresentation();
    for(unsigned tick=0;tick<=EndTick;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
    const auto result=trainer->FinishLocalPresentation();EXPECT_TRUE(result.captureComplete);
    EXPECT_EQ(samples,EndTick+1);EXPECT_DOUBLE_EQ(maximumFeedbackOrigin,0.);EXPECT_EQ(DelayTicks(),before);
    EXPECT_FALSE(trainer->NextLocalPresentation());EXPECT_FALSE(trainer->IsTrained());
    const auto report=trainer->LocalTrainingReport();EXPECT_EQ(report["state"].toString(),QString("DiagnosticReferenceOnly"));
    EXPECT_EQ(report["learning_presentations"].toInt(),0);EXPECT_TRUE(report["edit_journal"].toArray().isEmpty());
    EXPECT_FALSE(report["training_complete"].toBool());EXPECT_FALSE(report.contains("final_certificate"));
    EXPECT_TRUE(report["diagnostic_reference_only"].toBool());EXPECT_DOUBLE_EQ(report["declared_teacher_amplitude"].toDouble(),0.);
    Save("diagnostic-reference.json",QJsonDocument(report).toJson());
}
TEST_F(AxoneLocalPhysicalCheck, DiagnosticTeacherAmplitudeTamperingIsRejected){
    Prepare();configuration.diagnosticReferenceOnly=true;configuration.teacherAmplitude=0.;
    auto teacher=feedback.teacherDataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(teacher);teacher->Amplitude=0.;
    trainer->BeginLocalTraining("changed_diagnostic_teacher",feedback,configuration);ASSERT_TRUE(trainer->NextLocalPresentation());
    model->Reset();teacher->Amplitude=1.;EXPECT_THROW(trainer->BeginLocalPresentation(),std::invalid_argument);
    EXPECT_FALSE(trainer->IsTrained());
}
}
