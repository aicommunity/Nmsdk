#include <gtest/gtest.h>
#include "../Support/ConsoleLikeInit.h"
#include "../Support/AxoneP8ScientificFiles.h"
#include "TimeLearner/AxoneArborManagedSequence.h"
#include "TimeLearner/AxoneArborLocalSequence.h"
#include "TimeLearner/AxoneArborInterleavedTraining.h"
#include "TimeLearner/AxoneArborThresholdCalibration.h"
#include "TimeLearner/AxoneArborObservationStore.h"

namespace {
using namespace NmsdkTests::P8Scientific;
class AxoneP8ScientificTrainCal:public ::testing::Test {
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> environment;UEPtr<UNet> model;
    AxoneArborBindings arbor;QJsonObject condition,binding,calibrationDeclaration;ULongTime originalTime=0;
    std::unique_ptr<NmsdkTests::AxoneStudyArtifacts> files;std::unique_ptr<DenseWindow> dense;
    unsigned windows=0;QJsonArray trainingJournal;QJsonObject trainingReport;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        Require(storage&&environment,"p8_science_engine");originalTime=environment->GetTime().GetTime();
        environment->DestroyModel();environment->SetUseIndTimeStepFlag(false);Fresh();
    }
    void Fresh(){arbor={};model=0;environment->DestroyModel();Require(environment->CreateModel("NModel"),"p8_science_fresh_owner");
        model=dynamic_pointer_cast<UNet>(environment->GetModel());Require(bool(model),"p8_science_network");model->SetGlobalTimeStep(20000);environment->GetTime().SetTime(0);}
    void TearDown()override{dense.reset();files.reset();arbor={};model=0;if(environment){environment->DestroyModel();environment->GetTime().SetTime(originalTime);}}
    void Load(){
        condition=JsonInput("P8_private_train_cal_case");Require(condition["kind"]==QJsonValue("axone_p8_private_train_cal_case")&&
            condition["schema_version"]==QJsonValue(1)&&condition["topology"]==QJsonValue("common_stem_private_leaves")&&
            condition["independent_Test_available_to_training"]==QJsonValue(false),"p8_science_private_case_scope");
        binding=condition["training_binding"].toObject();calibrationDeclaration=condition["calibration_declaration"].toObject();
        Require(calibrationDeclaration["kind"]==QJsonValue("axone_p8_joint_calibration_source")&&
            calibrationDeclaration["receiver_count"]==binding["receiver_count"]&&calibrationDeclaration["frequency_hz"]==QJsonValue(20000)&&
            calibrationDeclaration["end_tick"]==QJsonValue(30000),"p8_science_calibration_declaration");
        const auto raw=Read(Input("P8_receiver_reference"),128*1024*1024);
        Require(Sha(raw)==binding["physical_and_algorithm_parameters"].toObject()["receiver_reference"].toObject()["archive_sha256"].toString(),"p8_science_exact_P5_receiver_archive");
        arbor=ConstructPrivateArbor(*model,binding,ParseStrictNativeJsonBytes(raw,128*1024*1024),"P8Scientific");
    }
    VerificationProtocol Protocol(unsigned index){
        const auto target=binding["receiver_targets"].toArray()[int(index)].toObject();const auto row=target["original_row"].toObject();
        VerificationProtocol p;p.schemaVersion=3;p.routing=ProbeRouting::AxoneFullBurst;p.revision="P8_private_M4_scientific_v1";
        p.sampleId=target["target_sample_id"].toString().toStdString();p.originStimulusId="pulse0";
        p.patternHash=NmsdkTools::CanonicalModelDataSha256(row["isi_s"]).toStdString();p.maximumSampleGap=1./20000;
        auto source=arbor.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Require(bool(source),"p8_science_training_generator");
        p.stimulusProfile=StimulusProfile{source->GetCompClassName(),1.,.001,20000.,0.,false,false};
        for(unsigned i=0;i<4;++i){const auto stimulus="pulse"+std::to_string(i);p.inputs.push_back({"axon_"+arbor.receivers[index].paths[i].port,stimulus});p.stimulusIds.push_back(stimulus);}
        p.waveAssignment=WaveAssignmentPolicy::OrderedWholeBurst;p.peakSelection=PeakSelectionPolicy::AssignedBurstWave;return p;
    }
    AxoneArborTrainingControllerSpec Controller(unsigned index,bool local){AxoneArborTrainingControllerSpec c;c.receiverId=arbor.receivers[index].id;
        c.controllerName="P8Trainer_"+c.receiverId;c.controllerVersion=local?3:2;c.maximumPresentations=128;c.maximumInternodeDelay=.6;return c;}
    AxoneManagedTrainingConfig Managed(unsigned index){
        AxoneManagedTrainingConfig c;c.protocol=Protocol(index);c.sourceIsi=Doubles(binding["receiver_targets"].toArray()[int(index)].toObject()["original_row"].toObject()["isi_s"].toArray());
        c.endTick=30000;c.maximumPresentations=128;c.maximumDelayTicks=12000;c.normalization=Normalization::SynapseCount;
        c.maximumSynapses=1;c.minimumResistance=c.maximumResistance=86e6;c.tolerances={0.,.01,.0001};
        c.onSample=[this](const AxoneNativeSample& s){dense->Sample(s.tick,s.time,s.source);};return c;
    }
    AxoneLocalTrainingConfig Local(unsigned index){
        const auto p=binding["physical_and_algorithm_parameters"].toObject(),target=binding["receiver_targets"].toArray()[int(index)].toObject();
        const auto method=binding["method"].toString();AxoneLocalTrainingConfig c;c.protocol=Protocol(index);
        c.sourceIsi=Doubles(target["original_row"].toObject()["isi_s"].toArray());c.endTick=30000;c.maximumPresentations=128;c.learningPresentations=120;c.maximumDelayTicks=12000;
        c.plasticityEnabled=target["plasticity_enabled"].toBool();c.feedbackMode=method.startsWith("teacher_")?AxoneLocalFeedbackMode::PhysicalTeacher:AxoneLocalFeedbackMode::ReceiverActivity;
        c.teacherFirstIsi=target["teacher_first_isi_s"].toDouble();c.tolerances={0.,.01,.0001};const auto rule=p["rule"].toObject();
        c.rules.assign(4,AxoneLocalTimingParameters{rule["trace_time_constant_s"].toDouble(),rule["learning_rate_s"].toDouble(),rule["desired_lead_s"].toDouble(),rule["declared_feedback_latency_s"].toDouble()});
        c.onSample=[this](const AxoneLocalSample& s){dense->Local(s);};return c;
    }
    void Calculate(unsigned endTick){const auto marker=model->OperationFailureSequence();
        for(unsigned tick=0;tick<=endTick;++tick){model->Calculate();NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);environment->IncreaseModelTimeByStep();}}
    void SaveTraining(const std::string& actor,const std::string& purpose,std::size_t input,const AxoneNativeProbeResult& result){
        const auto name="train"+std::to_string(windows++);auto record=TrainJson(result);record["receiver_id"]=QString::fromStdString(actor);
        record["purpose"]=QString::fromStdString(purpose);record["input_index"]=int(input);record["traces"]=dense->Close();
        trainingJournal.append(files->Json(name+".json",record));Require(result.captureComplete,"p8_science_incomplete_training_window");
        Require(windows<=128*arbor.receivers.size(),"p8_science_training_budget");
    }
    void FreshJoint(){
        Reset(arbor,true);const auto frozen=Fingerprints(arbor);const auto recipients=frozen["recipients"].toArray();
        for(unsigned i=0;i<arbor.receivers.size();++i){const auto row=binding["receiver_targets"].toArray()[int(i)].toObject()["original_row"].toObject();
            const auto isi=Doubles(row["isi_s"].toArray());Packet(arbor,isi);Reset(arbor,true);AxoneArborReadoutRequest q;
            q.runId="P8_fresh_after_training";q.trialId="target"+std::to_string(i);q.sourceIsi=isi;q.expectedSourceTicks=Ticks(row["expected_source_ticks"].toArray());
            q.endTick=30000;q.maximumSamples=30001;q.expectedTreeSha256=frozen["tree_sha256"].toString().toStdString();
            for(const auto& r:recipients)q.expectedReceiverSha256.push_back(r.toObject()["model_sha256"].toString().toStdString());
            const auto name="joint"+std::to_string(i);dense->Open(arbor,name);q.onSample=[this](const AxoneArborSample& s){dense->Sample(s.tick,s.time,s.source);};
            AxoneArborReadout readout;readout.Begin(arbor,q);const auto marker=model->OperationFailureSequence();
            for(unsigned tick=0;tick<=30000;++tick){model->Calculate();NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);Require(readout.Observe(),"p8_science_joint_observe");environment->IncreaseModelTimeByStep();}
            const auto result=readout.Finish();auto record=JointJson(result);record["traces"]=dense->Close();files->Json(name+".json",record);
            Require(result.captureComplete&&result.samples==30001,"p8_science_joint_complete");}
    }
    void Train(){
        const bool local=binding["method"]!=QJsonValue("managed");const auto schedule=condition["schedule"].toString();
        if(schedule=="complete_sessions"){
            if(!local){std::vector<AxoneArborManagedSequenceItem> items;for(unsigned i=0;i<arbor.receivers.size();++i)items.push_back({Controller(i,false),Managed(i)});
                AxoneArborManagedSequence sequence("P8_scientific_managed",arbor,items);
                for(unsigned i=0;i<items.size();++i){Packet(arbor,items[i].training.sourceIsi);Reset(arbor,true);sequence.StartNextReceiver();
                    while(const auto p=sequence.Next()){dense->Open(arbor,"train"+std::to_string(windows));Reset(arbor,true);sequence.Begin();Calculate(p->presentation.request.endTick);
                        SaveTraining(p->receiverId,p->presentation.purpose,p->presentation.inputIndex,sequence.Finish());}
                    sequence.CompleteReceiver();Require(!sequence.RecoveryRequired(),"p8_science_managed_detachment");}
                trainingReport=sequence.Report();Require(sequence.Complete(),"p8_science_managed_sequence_terminal");
            }else{std::vector<AxoneArborLocalSequenceItem> items;for(unsigned i=0;i<arbor.receivers.size();++i){AxoneArborLocalSequenceItem item;
                    item.controller=Controller(i,true);item.training=Local(i);item.feedbackDelaySeconds.assign(4,.002);item.auxiliaryPrefix="P8Feedback_"+arbor.receivers[i].id;items.push_back(item);}
                AxoneArborLocalSequence sequence("P8_scientific_local",arbor,items);
                for(unsigned i=0;i<items.size();++i){Packet(arbor,items[i].training.sourceIsi);Reset(arbor,true);sequence.StartNextReceiver();
                    while(const auto p=sequence.Next()){dense->Open(arbor,"train"+std::to_string(windows),true);Reset(arbor,true);sequence.Begin();Calculate(p->presentation.request.endTick);
                        SaveTraining(p->receiverId,p->presentation.purpose,p->presentation.inputIndex,sequence.Finish());}
                    sequence.CompleteReceiver();Require(!sequence.RecoveryRequired(),"p8_science_local_detachment");}
                trainingReport=sequence.Report();Require(sequence.Complete(),"p8_science_local_sequence_terminal");}
            FreshJoint();
        }else{
            Require(schedule=="safe_step_round_robin","p8_science_known_schedule");std::vector<AxoneArborInterleavedItem> items;
            for(unsigned i=0;i<arbor.receivers.size();++i){AxoneArborInterleavedItem item;item.controller=Controller(i,local);
                item.expectedSourceTicks=Ticks(binding["receiver_targets"].toArray()[int(i)].toObject()["original_row"].toObject()["expected_source_ticks"].toArray());
                if(local){item.training=Local(i);item.feedbackDelaySeconds.assign(4,.002);item.auxiliaryPrefix="P8Feedback_"+arbor.receivers[i].id;}else item.training=Managed(i);items.push_back(item);}
            AxoneArborInterleavedTraining sequence("P8_scientific_round_robin",arbor,items,
                [this](const AxoneArborSample& s){dense->Sample(s.tick,s.time,s.source);});sequence.Start();
            while(const auto p=sequence.Next()){dense->Open(arbor,"train"+std::to_string(windows),local);Reset(arbor,true);sequence.Begin();Calculate(p->request.endTick);
                SaveTraining(p->receiverId,p->purpose,p->inputIndex,sequence.Finish());}
            Reset(arbor,true);sequence.CompleteTraining();Require(sequence.TrainingComplete()&&!sequence.RecoveryRequired(),"p8_science_round_robin_terminal");
            // Use one common readout implementation for both schedules. The
            // coordinator's own mandatory final barrier is consumed here.
            unsigned joint=0;while(const auto p=sequence.NextJoint()){
                dense->Open(arbor,"joint"+std::to_string(joint));Reset(arbor,true);sequence.BeginJoint();const auto marker=model->OperationFailureSequence();
                for(unsigned tick=0;tick<=p->endTick;++tick){model->Calculate();NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);Require(sequence.ObserveJoint(),"p8_science_interleaved_joint");environment->IncreaseModelTimeByStep();}
                const auto result=sequence.FinishJoint();auto record=JointJson(result);record["traces"]=dense->Close();files->Json("joint"+std::to_string(joint++)+".json",record);
                Require(result.captureComplete,"p8_science_interleaved_joint_complete");}
            Require(sequence.Complete(),"p8_science_round_robin_final_barrier");trainingReport=sequence.Report();
        }
        files->Json("training-report.json",trainingReport);files->Json("training-windows.json",QJsonObject{{"windows",trainingJournal}});
    }
    QJsonObject Calibrate(){
        AxoneArborThresholdCalibrationConfig c;c.runId="P8_scientific_Cal";
        for(const auto& value:calibrationDeclaration["trials"].toArray()){const auto row=value.toObject();c.trials.push_back({row["sample_id"].toString().toStdString(),Doubles(row["isi_s"].toArray()),Ticks(row["source_ticks"].toArray()),30000});}
        for(const auto& id:calibrationDeclaration["foil_sample_ids"].toArray())c.foilSampleIds.push_back(id.toString().toStdString());
        for(const auto& value:calibrationDeclaration["recipients"].toArray()){const auto row=value.toObject();AxoneArborCalibrationRecipient r;
            r.receiverId=row["receiver_id"].toString().toStdString();r.targetSampleId=row["target_sample_id"].toString().toStdString();r.minimumThreshold=row["minimum_threshold"].toDouble();r.maximumThreshold=row["maximum_threshold"].toDouble();
            r.response.anchor=CalibrationAnchor::LastStimulus;r.response.beginOffset=0.;r.response.endOffset.reset();r.response.rejectTargetOutsideWindow=true;c.recipients.push_back(r);}
        c.maximumGlobalPresentations=unsigned(calibrationDeclaration["maximum_global_presentations"].toInt());
        Require(c.foilSampleIds.size()==16&&c.maximumGlobalPresentations==3*c.trials.size(),"p8_science_exact_Cal_inventory");
        const char* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");AxoneArborObservationStore store(QDir(QString::fromLocal8Bit(output)).filePath("P8ScientificCalStore"));
        c.onSample=[this](const AxoneArborSample& s,const std::vector<NativeRecognitionTrialSample>&){dense->Sample(s.tick,s.time,s.source);};
        c.storeWindow=[&](const std::string& phase,unsigned ordinal,const AxoneArborRecognitionResult& result){
            const auto trace=dense->Close();const auto reference=store.StoreWindow(phase,ordinal,result);files->Json("cal-window"+std::to_string(ordinal)+".json",QJsonObject{
                {"phase",QString::fromStdString(phase)},{"ordinal",int(ordinal)},{"window_reference",QString::fromStdString(reference)},{"traces",trace},{"capture_complete",result.captureComplete}});return reference;};
        c.loadObservation=[&](const std::string& reference,const std::string& receiver){return store.LoadObservation(reference,receiver);};
        AxoneArborThresholdCalibration calibration(arbor,c);
        while(const auto p=calibration.Next()){
            Packet(arbor,p->trial.isi);store.DeclareWindow(p->purpose,p->ordinal,DeclareAxoneArborCalibrationRequests(c,*p,20000));
            dense->Open(arbor,"cal"+std::to_string(p->ordinal));calibration.Queue();Reset(arbor,false);calibration.Begin();const auto marker=model->OperationFailureSequence();
            for(unsigned tick=0;tick<=p->trial.endTick;++tick){model->Calculate();NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);Require(calibration.Observe(),"p8_science_Cal_observe");environment->IncreaseModelTimeByStep();}
            calibration.Finish();}
        const auto report=calibration.Report();files->Json("calibration-report.json",report);files->Json("calibration-store.json",store.Report());
        Require(calibration.Done()&&report["state"]==QJsonValue("Finished"),"p8_science_terminal_Cal_required");return report;
    }
};
TEST_F(AxoneP8ScientificTrainCal, BuildsSymmetricM4ArborWithoutCalculations){
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("P8ScientificBuild");
    const auto packet=JsonInput("P8_private_build_cases");const auto cases=packet["cases"].toArray();ASSERT_EQ(cases.size(),5);QJsonArray reports;
    const auto referenceRaw=Read(Input("P8_receiver_reference"),128*1024*1024);const auto reference=ParseStrictNativeJsonBytes(referenceRaw,128*1024*1024);
    unsigned position=0;for(unsigned count:{1,2,4,8,16}){Fresh();const auto recipe=cases[int(position++)].toObject();
        ASSERT_EQ(recipe["receiver_count"].toInt(),int(count));ASSERT_EQ(recipe["physical_and_algorithm_parameters"].toObject()["receiver_reference"].toObject()["archive_sha256"].toString(),Sha(referenceRaw));
        arbor=ConstructPrivateArbor(*model,recipe,reference,"P8BuildR"+std::to_string(count));const auto description=NmsdkTools::InspectAxoneArborBindings(arbor);
        ASSERT_EQ(arbor.receivers.size(),count);EXPECT_EQ(NAxoneTreeChain::ParseTopology(arbor.tree->Topology.GetData()).sections.size(),1+4*count);
        reports.append(QJsonObject{{"receiver_count",int(count)},{"bindings",description},{"fingerprints",Fingerprints(arbor)},
            {"physical_calculations",0},{"common_stem_nodes",1},{"private_nodes_per_path",3},{"paths_per_receiver",4}});}
    files->Finish(QJsonObject{{"kind","axone_p8_symmetric_M4_construction"},{"schema_version",1},{"complete",true},{"reports",reports},{"physical_calculations",0},{"scientific_P8_complete",false}});
}
TEST_F(AxoneP8ScientificTrainCal, ExecutesPublishedTrainingAndJointCalibration){
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("P8ScientificTrainCal");dense=std::make_unique<DenseWindow>(*files);
    QJsonObject summary{{"kind","axone_p8_private_training_calibration_run"},{"schema_version",1},{"complete",false},{"scientific_P8_complete",false},{"independent_Test_executed",false}};
    try{
        Load();files->Json("case.json",condition,false);files->Json("initial-fingerprints.json",Fingerprints(arbor));
        Train();const auto report=Calibrate();Reset(arbor,false);
        const auto fingerprints=Fingerprints(arbor);const auto archive=NmsdkTools::ExportAxoneArborArchive(arbor,QJsonObject{{"run_id",condition["id"]}});
        const auto archiveRecord=files->Json("frozen-archive.json",archive);const auto calibrationRecord=files->Json("frozen-calibration-report.json",report);
        const QJsonObject manifest{{"kind","axone_p8_actual_post_Cal_export"},{"schema_version",1},{"case_id",condition["id"]},
            {"case_sha256",NmsdkTools::CanonicalModelDataSha256(condition)},
            {"archive",archiveRecord},{"archive_sha256",archive["sha256"]},{"calibration_report",calibrationRecord},
            {"fingerprints",fingerprints},{"training_report_sha256",NmsdkTools::CanonicalModelDataSha256(trainingReport)}};
        files->Json("export-manifest.json",manifest,false);QJsonArray recipients;const auto expected=fingerprints["recipients"].toArray(),states=report["recipients"].toArray(),targets=binding["receiver_targets"].toArray();
        Require(expected.size()==states.size()&&expected.size()==targets.size(),"p8_science_frozen_roster");
        for(int i=0;i<expected.size();++i){auto row=expected[i].toObject();Require(states[i].toObject()["receiver_id"]==row["receiver_id"]&&targets[i].toObject()["receiver_id"]==row["receiver_id"],"p8_science_frozen_recipient_order");
            row["target_sample_id"]=targets[i].toObject()["target_sample_id"];row["calibration_state"]=states[i].toObject()["state"];recipients.append(row);}
        const QJsonObject freeze{{"kind","axone_p8_external_evaluation_freeze"},{"schema_version",1},{"run_id",condition["id"]},
            {"source_evaluation_record",condition["source_evaluation_record"]},{"export_manifest_sha256",NmsdkTools::CanonicalModelDataSha256(manifest)},
            {"calibration_report_sha256",NmsdkTools::CanonicalModelDataSha256(report)},{"tree_sha256",fingerprints["tree_sha256"]},
            {"source_model_sha256",fingerprints["source_model_sha256"]},{"bindings_sha256",fingerprints["bindings_sha256"]},{"recipients",recipients}};
        files->Json("evaluation-freeze.json",freeze,false);Require(Fingerprints(arbor)==fingerprints,"p8_science_export_changed_live_physics");
        summary["complete"]=true;summary["case_id"]=condition["id"];summary["training_windows"]=int(windows);summary["calibration"]=report;
        summary["export_manifest_sha256"]=NmsdkTools::CanonicalModelDataSha256(manifest);files->Finish(summary);
    }catch(const std::exception& e){summary["error"]=QString::fromUtf8(e.what());summary["training_report"]=trainingReport;files->Finish(summary);throw;}
}
}
