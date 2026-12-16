#include <gtest/gtest.h>
#include "../Support/ConsoleLikeInit.h"
#include "../Support/AxoneP8ScientificFiles.h"
#include "TimeLearner/AxoneArborManagedSequence.h"
#include "TimeLearner/AxoneArborLocalSequence.h"
#include "TimeLearner/AxoneArborInterleavedTraining.h"
#include "TimeLearner/AxoneArborThresholdCalibration.h"
#include "TimeLearner/AxoneArborObservationStore.h"
#include "TimeLearner/AxoneTreeDependencies.h"
#include "../../../Rdk/Core/Engine/UExceptionLogger.h"
#include <cstdint>
#include <cstring>
#include <cmath>
#include <functional>
#include <limits>
#include <set>

namespace {
using namespace NmsdkTests::P8Scientific;
class AxoneP8ScientificTrainCal:public ::testing::Test {
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> environment;UEPtr<UNet> model;
    AxoneArborBindings arbor;QJsonObject condition,binding,calibrationDeclaration;ULongTime originalTime=0;
    std::unique_ptr<NmsdkTests::AxoneStudyArtifacts> files;std::unique_ptr<DenseWindow> dense;
    unsigned windows=0;QJsonArray trainingJournal;QJsonObject trainingReport;
    enum class Probe { ThresholdSeries, Displaced, Initial, TerminalAlignment, TerminalReference };
    void ReceiverFeedbackProbe(Probe mode);
    QJsonObject ReceiverProbeRow(const QJsonObject& expected,const QJsonObject& traces,bool valid){
        // A cold import replaces the entire graph, including its LTZone.
        Require(arbor.receivers.size()==1 && Fingerprints(arbor)==expected,"a5_restoration");
        auto current=arbor.receivers.front().receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
        Require(bool(current),"receiver_probe_missing_zone");
        const double value=current->Threshold.GetData();
        const auto recipients=expected["recipients"].toArray();
        Require(recipients.size()==1 && recipients.first().toObject()["threshold"]==QJsonValue(value),
                "receiver_probe_inconsistent_threshold");
        return QJsonObject{{"threshold",value},{"traces",traces},{"reference_valid",valid},{"fingerprints",expected}};
    }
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
    // The simulator only receives intervals and expected physical onsets.
    // Identities, class membership and split assignment stay with the reader.
    QJsonObject CommonPacket(const QJsonObject& row){
        const auto ticks=Ticks(row["expected_source_ticks"].toArray());
        const auto isi=Doubles(row["isi_s"].toArray());
        Require(row.size()==2 && ticks.size()==4 && isi.size()==4 &&
                ticks.front()==20 && ticks.back()==520,"common_packet_shape");
        for(unsigned j=0;j<4;++j){
            const auto prior=j?ticks[j-1]:0u;
            Require(ticks[j]>=prior+(j?40u:20u) && ticks[j]<=520 &&
                    isi[j]==double(ticks[j]-prior)/20000.,"common_packet_grid");
        }
        return QJsonObject{{"target_sample_id","common_input"},{"original_row",row}};
    }
    // Only the two development inputs may enable passive taps inside the arbor.
    void ObserveDevelopmentStages(){
        struct Stage {
            QString name;
            UEPtr<NAxoneCommon> component;
            QJsonArray edges;
            bool high=false;
        };
        std::vector<Stage> stages;
        auto add=[&](const QString& name,auto component){
            Require(bool(component) && component->GetTimeStep()==20000,"stage_binding");
            stages.push_back({name,component,{},false});
        };
        auto stem=arbor.tree->GetComponentL<NAxoneChain>("Stem",true);
        Require(bool(stem),"stage_stem");
        add("stem",stem->GetComponentL<NAxoneSegment>("Segment1",true));
        unsigned index=0;
        for(const auto& path:arbor.receivers.front().paths){
            auto leaf=dynamic_pointer_cast<NAxoneChainAndDelay>(arbor.tree->GetPortComponent(path.port));
            Require(bool(leaf),"stage_leaf");
            const auto prefix=QString("branch%1.").arg(++index);
            for(int i=1;i<=3;++i){
                add(prefix+"segment"+QString::number(i),
                    leaf->GetComponentL<NAxoneSegment>("Segment"+std::to_string(i),true));
                if(i<3)add(prefix+"delay"+QString::number(i),
                    leaf->GetComponentL<NAxoneDelay>("Delay"+std::to_string(i),true));
            }
        }
        // All transitions use the same post-Calculate sample as the dense trace.
        FreshJoint([&](unsigned tick){
            for(auto& stage:stages){
                const auto& value=stage.component->Output.GetData();
                Require(value.GetSize()==1 && (value(0,0)==0. || value(0,0)==1.),"stage_binary");
                const bool high=value(0,0)==1.;
                if(high!=stage.high)stage.edges.append(int(tick));
                stage.high=high;
            }
        });
        QJsonObject edges;
        for(const auto& stage:stages){
            Require(!stage.high && !edges.contains(stage.name),"stage_incomplete");
            edges[stage.name]=stage.edges;
        }
        files->Json("stages.json",QJsonObject{{"edges",edges},{"end_exclusive",true}});
    }
    void FreshJoint(const std::function<void(unsigned)>& observe={}){
        Reset(arbor,true);const auto frozen=Fingerprints(arbor);const auto recipients=frozen["recipients"].toArray();
        for(unsigned i=0;i<arbor.receivers.size();++i){const auto row=binding["receiver_targets"].toArray()[int(i)].toObject()["original_row"].toObject();
            const auto isi=Doubles(row["isi_s"].toArray());Packet(arbor,isi);Reset(arbor,true);AxoneArborReadoutRequest q;
            q.runId="P8_fresh_after_training";q.trialId="target"+std::to_string(i);q.sourceIsi=isi;q.expectedSourceTicks=Ticks(row["expected_source_ticks"].toArray());
            q.endTick=30000;q.maximumSamples=30001;q.expectedTreeSha256=frozen["tree_sha256"].toString().toStdString();
            for(const auto& r:recipients)q.expectedReceiverSha256.push_back(r.toObject()["model_sha256"].toString().toStdString());
            const auto name="joint"+std::to_string(i);dense->Open(arbor,name);q.onSample=[this](const AxoneArborSample& s){dense->Sample(s.tick,s.time,s.source);};
            AxoneArborReadout readout;readout.Begin(arbor,q);const auto marker=model->OperationFailureSequence();
            for(unsigned tick=0;tick<=30000;++tick){model->Calculate();NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);Require(readout.Observe(),"p8_science_joint_observe");
                if(observe)observe(tick);
                environment->IncreaseModelTimeByStep();}
            const auto result=readout.Finish();auto record=JointJson(result);record["traces"]=dense->Close();files->Json(name+".json",record);
            Require(result.captureComplete&&result.samples==30001,"p8_science_joint_complete");}
    }
    void Train(bool limitSingleManaged=false){
        const bool local=binding["method"]!=QJsonValue("managed");const auto schedule=condition["schedule"].toString();
        if(limitSingleManaged)Require(!local && schedule=="complete_sessions" && arbor.receivers.size()==1,"a2_single_managed_scope");
        if(schedule=="complete_sessions"){
            if(!local){std::vector<AxoneArborManagedSequenceItem> items;for(unsigned i=0;i<arbor.receivers.size();++i)items.push_back({Controller(i,false),Managed(i)});
                AxoneArborManagedSequence sequence("P8_scientific_managed",arbor,items);
                for(unsigned i=0;i<items.size();++i){Packet(arbor,items[i].training.sourceIsi);Reset(arbor,true);sequence.StartNextReceiver();
                    while(const auto p=sequence.Next()){
                        if(limitSingleManaged)Require(windows<128,"a2_window_limit");
                        dense->Open(arbor,"train"+std::to_string(windows));Reset(arbor,true);sequence.Begin();Calculate(p->presentation.request.endTick);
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
            if(!limitSingleManaged || windows<128)FreshJoint();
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
    QJsonObject RestoreTarget(const QJsonArray& isi,const QJsonArray& commonTicks={}){
        if(commonTicks.isEmpty()){
            Require(isi==QJsonArray{.00104167,.0416667,.00416667,.00416667} ||
                    isi==QJsonArray{.000520833,.0208333,.00208333,.00208333},"a2_export_development_only");
        }else CommonPacket({{"isi_s",isi},{"expected_source_ticks",commonTicks}});
        Reset(arbor,true);
        const auto before=Fingerprints(arbor);
        Packet(arbor,Doubles(isi));
        Reset(arbor,true);
        Require(Fingerprints(arbor)==before,"a2_export_model_changed");
        return NmsdkTools::ExportAxoneArborArchive(arbor);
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
    void Export(const QJsonObject& report,QJsonObject summary){
        Reset(arbor,false);const auto fingerprints=Fingerprints(arbor);
        const auto archive=NmsdkTools::ExportAxoneArborArchive(arbor,QJsonObject{{"run_id",condition["id"]}});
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
    }
    QJsonObject RestoreRetained(){
        // Authority comes from a distinct Cal-only resource/primary admission.
        // The original Train case is read verbatim, never executed again.
        const auto admission=JsonInput("P8_Cal_continuation_admission");
        Require(admission["kind"]==QJsonValue("axone_p8_Cal_continuation_runtime_admission")&&admission["schema_version"]==QJsonValue(1)&&
            admission["Train_reexecution_allowed"]==QJsonValue(false)&&admission["Cal_execution_allowed"]==QJsonValue(true)&&
            admission["independent_Test_allowed"]==QJsonValue(false),"p8_science_explicit_Cal_only_admission");
        const auto raw=Read(Input("P8_retained_training_physics"),128*1024*1024);
        const auto sourceRecord=admission["rest_physics_source"].toObject();
        Require(sourceRecord["bytes"].toDouble()==double(raw.size())&&sourceRecord["sha256"]==QJsonValue(Sha(raw)),"p8_science_bound_retained_physics_bytes");
        const auto saved=ParseStrictNativeJsonBytes(raw,128*1024*1024);
        Require(saved["kind"]==QJsonValue("axone_p8_retained_training_rest_physics_source")&&saved["schema_version"]==QJsonValue(1)&&
            saved["dynamic_checkpoint"]==QJsonValue(false)&&saved["actual_native_archive"]==QJsonValue(false)&&
            saved["Train_reexecution_allowed"]==QJsonValue(false)&&saved["Cal_continuation_execution_admitted"]==QJsonValue(false)&&
            saved["requires_fresh_empty_owner"]==QJsonValue(true)&&saved["requires_exact_all_physical_images_before_Cal"]==QJsonValue(true),
            "p8_science_explicit_retained_rest_scope");
        Load();Require(saved["original_case_id"]==condition["id"]&&admission["original_case_id"]==condition["id"]&&
            saved["original_case_record"]==admission["original_case_record"]&&
            saved["independent_training_reading"]==admission["independent_training_reading"]&&
            saved["original_sealed_pointer"]==admission["original_sealed_pointer"],"p8_science_bound_original_training_lineage");
        const auto originalCase=Read(Input("P8_private_train_cal_case"));const auto caseRecord=saved["original_case_record"].toObject();
        Require(caseRecord["bytes"].toDouble()==double(originalCase.size())&&caseRecord["sha256"]==QJsonValue(Sha(originalCase)),"p8_science_exact_original_case_bytes");
        trainingReport=JsonInput("P8_retained_training_report",128*1024*1024);
        Require(trainingReport["kind"]==QJsonValue("axone_arbor_managed_sequential_training")&&trainingReport["sessions_complete"]==QJsonValue(true)&&
            NmsdkTools::CanonicalModelDataSha256(trainingReport)==admission["training_report_sha256"].toString(),"p8_science_actual_original_training_report");
        const auto image=saved["final_tree_identity"].toObject();const auto nodes=image["model"].toObject()["nodes"].toArray();
        const auto marker=model->OperationFailureSequence();
        for(const auto& receiver:arbor.receivers)for(const auto& path:receiver.paths){
            auto leaf=dynamic_pointer_cast<NAxoneChainAndDelay>(arbor.tree->GetPortComponent(path.port));Require(bool(leaf),"p8_science_retained_private_leaf");
            const auto wanted=QString::fromStdString("$."+leaf->GetName()+".Delay1");QJsonObject parameter;unsigned found=0;
            for(const auto& row:nodes){const auto node=row.toObject();if(node["path"]==QJsonValue(wanted)){++found;parameter=node["parameters"].toObject()["DelayTime"].toObject();}}
            const auto data=parameter["data"].toObject();const auto bits=data["value"].toString();bool ok=false;
            const std::uint64_t encoded=bits.toULongLong(&ok,16);double seconds=0.;static_assert(sizeof(seconds)==sizeof(encoded));std::memcpy(&seconds,&encoded,sizeof(seconds));
            Require(found==1&&parameter["binding"]==QJsonValue(false)&&data["type"]==QJsonValue("binary64")&&bits.size()==16&&ok&&
                std::isfinite(seconds)&&std::floor(seconds*20000)>=1&&std::floor(seconds*20000)<=12000,"p8_science_retained_binary64_delay");
            auto delay=leaf->GetComponentL<NAxoneDelay>("Delay1",true);Require(bool(delay),"p8_science_retained_delay_component");
            delay->DelayTime=seconds;Require(delay->Build(),"p8_science_retained_delay_build");
        }
        model->Init();Reset(arbor,false);NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
        const auto actual=Fingerprints(arbor);Require(actual==saved["fingerprints"].toObject()&&
            NmsdkTools::InspectAxoneArborBindings(arbor)==saved["bindings"].toObject(),"p8_science_retained_all_fingerprints_and_bindings");
        const auto generator=arbor.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
        const auto actualTree=NmsdkTools::IdentifyModel(arbor.tree.Get(),{{&generator->Output,"source"}});
        Require(actualTree==image&&NmsdkTools::CanonicalModelDataSha256(saved["source_profile"])==actual["source_model_sha256"].toString(),
            "p8_science_retained_full_tree_and_source_image");
        const auto receivers=saved["receivers"].toArray();Require(receivers.size()==int(arbor.receivers.size()),"p8_science_retained_complete_roster");
        QJsonArray actualReceivers;
        for(unsigned i=0;i<arbor.receivers.size();++i){const auto& own=arbor.receivers[i];const auto row=receivers[int(i)].toObject();NmsdkTools::ModelBoundarySources ports;
            for(const auto& path:own.paths)ports[&arbor.tree->GetPortComponent(path.port)->Output]=QString::fromStdString(path.id);
            const auto actualReceiver=NmsdkTools::IdentifyModel(own.receiver.Get(),ports);
            Require(row["receiver_id"]==QJsonValue(QString::fromStdString(own.id))&&
                actualReceiver==row["model"].toObject(),"p8_science_retained_each_full_receiver_image");
            actualReceivers.append(QJsonObject{{"receiver_id",QString::fromStdString(own.id)},{"model",actualReceiver}});}
        const auto witness=files->Json("restored-physics.json",QJsonObject{{"kind","axone_p8_actual_retained_Train_physics"},{"schema_version",1},
            {"tree",actualTree},{"source",NmsdkTools::IdentifyModel(generator.Get())},{"receivers",actualReceivers},
            {"bindings",NmsdkTools::InspectAxoneArborBindings(arbor)},{"fingerprints",actual},{"physical_calculations",0},{"Train_reexecuted",false}});
        // ModelArchive permits run_id lineage. The reconstruction role belongs
        // to our report, rather than an unsupported archive lineage field.
        const auto archive=NmsdkTools::ExportAxoneArborArchive(arbor,QJsonObject{{"run_id",condition["id"]}});
        const auto archiveRecord=files->Json("pre-Cal-archive.json",archive);
        QJsonObject report{{"kind","axone_p8_actual_retained_Train_reconstruction"},{"schema_version",1},{"case_id",condition["id"]},
            {"source",sourceRecord},{"fingerprints",actual},{"full_tree_image_matches",true},{"all_full_receiver_images_match",true},
            {"bindings_match",true},{"physical_calculations_before_Cal",0},{"Train_reexecuted",false},{"dynamic_checkpoint",false},
            {"restored_physics",witness},{"pre_Cal_archive",archiveRecord},{"pre_Cal_archive_sha256",archive["sha256"]},{"admission",admission},{"full_P8_accepted",false}};
        files->Json("reconstruction.json",report);return report;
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
        QJsonArray dependencies;
        for(const auto& receiver:arbor.receivers){
            std::vector<UEPtr<UContainer>> changed;
            for(const auto& path:receiver.paths){
                auto leaf=dynamic_pointer_cast<NAxoneChainAndDelay>(arbor.tree->GetPortComponent(path.port));
                ASSERT_TRUE(leaf);auto delay=leaf->GetComponentL<NAxoneDelay>("Delay1",true);
                ASSERT_TRUE(delay);changed.push_back(delay.Get());
            }
            const auto audit=DiscoverAxoneTreeDependencies(*model,*arbor.tree,changed);
            ASSERT_TRUE(audit.complete)<<QJsonDocument(audit.evidence).toJson(QJsonDocument::Compact).toStdString();
            EXPECT_TRUE(audit.feedForwardSafe);ASSERT_EQ(audit.affectedReceivers.size(),1u);
            EXPECT_EQ(audit.affectedReceivers.front().Get(),receiver.receiver.Get());
            dependencies.append(QJsonObject{{"receiver_id",QString::fromStdString(receiver.id)},{"audit",audit.evidence}});
        }
        reports.append(QJsonObject{{"receiver_count",int(count)},{"bindings",description},{"fingerprints",Fingerprints(arbor)},
            {"dependencies",dependencies},{"physical_calculations",0},{"common_stem_nodes",1},{"private_nodes_per_path",3},{"paths_per_receiver",4}});}
    files->Finish(QJsonObject{{"kind","axone_p8_symmetric_M4_construction"},{"schema_version",1},{"complete",true},{"reports",reports},{"physical_calculations",0},{"scientific_P8_complete",false}});
}
// Separate the managed search from calibration. Inputs consist solely of an
// untrained passive graph, its initial identity and one declared target.
TEST_F(AxoneP8ScientificTrainCal, BoundedManagedRecoveryFromPassiveArbor){
    const bool common=std::getenv("TIMELEARNER_COMMON_TRAIN")!=nullptr;
    if(!common && !std::getenv("TIMELEARNER_A2_SEARCH"))GTEST_SKIP()<<"Explicit training case required";
    Require(!common || !std::getenv("TIMELEARNER_A2_SEARCH"),"ambiguous_training_case");
    auto logger=environment->GetLogger();ASSERT_TRUE(logger);
    struct RestoreMask {
        UEPtr<UExceptionLogger> logger;
        unsigned mask;
        ~RestoreMask(){logger->SetDebugSysEventsMask(mask);}
    } restore{logger.Get(),logger->GetDebugSysEventsMask()};
    logger->SetDebugSysEventsMask(restore.mask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("A2Managed");
    dense=std::make_unique<DenseWindow>(*files);
    const auto request=JsonInput("case.json");
    const auto raw=Read(Input("arbor.json"),32*1024*1024);
    Require(request["kind"]==QJsonValue(common?"common_axone_train_v1":"a2_single_managed_recovery") &&
            request["archive_sha256"]==Sha(raw),"a2_archive_binding");
    if(common)Require(request.size()==4 &&
            Sha(raw)=="5e369478296d7c49bd94664481975f895034f26cf46e98cbec6e393214e818de",
            "common_passive_start");
    const auto archive=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    Require(archive["training_attested"]==QJsonValue(false) &&
            archive["classifier_attested"]==QJsonValue(false),"a2_passive_input_required");
    arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
    Require(arbor.receivers.size()==1 && arbor.receivers.front().paths.size()==4 &&
            Fingerprints(arbor)==request["initial"].toObject(),"a2_initial_graph");
    auto stem=arbor.tree->GetComponentL<NAxoneChain>("Stem",true);
    Require(bool(stem),"a2_stem");
    CheckAxoneSectionRecovery(*stem,1,.00025);
    for(const auto& path:arbor.receivers.front().paths){
        auto leaf=arbor.tree->GetPortComponent(path.port);
        Require(bool(leaf),"a2_leaf");
        CheckAxoneSectionRecovery(*leaf,3,.00025);
    }
    const auto target=common?CommonPacket(request["input"].toObject()):request["target"].toObject();
    const auto row=target["original_row"].toObject();
    // Both rows are historical development targets. Never mix a row with
    // another span's expected source ticks or a held-out target.
    const auto isi=row["isi_s"].toArray();
    const auto ticks=row["expected_source_ticks"].toArray();
    const bool span50=isi==QJsonArray{.00104167,.0416667,.00416667,.00416667} &&
                      ticks==QJsonArray{21,855,938,1021};
    const bool span25=isi==QJsonArray{.000520833,.0208333,.00208333,.00208333} &&
                      ticks==QJsonArray{11,428,469,511};
    if(!common)Require(target["target_sample_id"]==QJsonValue("matrix_7") && (span50 || span25),
                       "a2_target_mismatch");
    condition["schedule"]="complete_sessions";
    binding["method"]="managed";binding["receiver_targets"]=QJsonArray{target};
    files->Json("case.json",request,false);
    QJsonObject summary{{"kind",common?"common_managed_search_v1":"a2_managed_search"},{"complete",false},
        {"threshold_fitted",false},{"independent_test",false},{"maximum_windows",128}};
    try{
        Train(true);
        Reset(arbor,true);
        const auto final=Fingerprints(arbor);
        const auto saved=NmsdkTools::ExportAxoneArborArchive(arbor);
        files->Json("final-arbor.json",saved);
        files->Json("final-fingerprints.json",final);
        Fresh();
        arbor=NmsdkTools::ImportAxoneArborArchive(saved,*model);
        NmsdkTools::VerifyModelIdentity(saved["graph"].toObject()["identity"].toObject(),model.Get());
        Require(Fingerprints(arbor)==final,"a2_final_import_changed");
        summary["complete"]=true;
        summary["training_windows"]=int(windows);
        summary["fresh_target_windows"]=int(windows<128);
        summary["restored"]=true;
    }catch(const std::exception& e){
        summary["error"]=QString::fromUtf8(e.what());summary["windows_recorded"]=int(windows);
        files->Finish(summary);throw;
    }
    files->Finish(summary);
}

// Calibrate a restored model in a separate process without a controller.
// Neither calibration panel contains any independent negative inputs.
TEST_F(AxoneP8ScientificTrainCal, CalibratesRestoredManagedDevelopmentModel){
    const bool common=std::getenv("TIMELEARNER_COMMON_CAL")!=nullptr;
    if(!common && !std::getenv("TIMELEARNER_A2_CAL"))GTEST_SKIP()<<"Explicit calibration required";
    Require(!common || !std::getenv("TIMELEARNER_A2_CAL"),"ambiguous_calibration_case");
    auto logger=environment->GetLogger();ASSERT_TRUE(logger);
    struct RestoreMask {
        UEPtr<UExceptionLogger> logger;
        unsigned mask;
        ~RestoreMask(){logger->SetDebugSysEventsMask(mask);}
    } restore{logger.Get(),logger->GetDebugSysEventsMask()};
    logger->SetDebugSysEventsMask(restore.mask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("A2Cal");
    dense=std::make_unique<DenseWindow>(*files);
    const auto request=JsonInput("case.json");
    const auto raw=Read(Input("arbor.json"),32*1024*1024);
    const auto panel=Read(Input(common?"common-cal.json":"historical-cal.json"));
    Require(request["kind"]==QJsonValue(common?"common_axone_cal_v1":"a2_development_calibration") &&
            request["archive_sha256"]==Sha(raw) && request["panel_sha256"]==Sha(panel) &&
            request["training_verified"]==QJsonValue(true) &&
            request["independent_test"]==QJsonValue(false),"a2_cal_binding");
    const auto archive=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
    const auto before=Fingerprints(arbor);
    Require(arbor.receivers.size()==1 && before==request["trained"].toObject(),"a2_cal_wrong_model");
    calibrationDeclaration=ParseStrictNativeJsonBytes(panel,1024*1024);
    const auto targets=calibrationDeclaration["recipients"].toArray();
    const auto trials=calibrationDeclaration["trials"].toArray();
    Require(calibrationDeclaration["kind"]==QJsonValue(common?"common_calibration_panel_v1":"axone_p8_joint_calibration_source") &&
            calibrationDeclaration["frequency_hz"]==QJsonValue(20000) &&
            calibrationDeclaration["end_tick"]==QJsonValue(30000) &&
            targets.size()==1 && trials.size()==17 &&
            trials[0].toObject()["isi_s"]==request["trained_isi_s"] &&
            trials[0].toObject()["sample_id"]==targets[0].toObject()["target_sample_id"],"a2_cal_wrong_panel");
    auto recipient=targets[0].toObject();
    if(common){
        Require(recipient["target_sample_id"]==QJsonValue("common_input") &&
                recipient["minimum_threshold"].toDouble()==1e-9 &&
                recipient["maximum_threshold"].toDouble()==1. &&
                calibrationDeclaration["maximum_global_presentations"]==QJsonValue(51),
                "common_calibration_settings");
        std::set<std::vector<unsigned>> seen;
        for(const auto& item:trials){
            const auto v=item.toObject();
            CommonPacket({{"isi_s",v["isi_s"]},{"expected_source_ticks",v["source_ticks"]}});
            Require(seen.insert(Ticks(v["source_ticks"].toArray())).second,"common_duplicate_packet");
        }
    }
    Require(recipient["receiver_id"]==QJsonValue("R01") && arbor.receivers.front().id=="R1","a2_cal_recipient_mapping");
    recipient["receiver_id"]="R1";
    calibrationDeclaration["recipients"]=QJsonArray{recipient};
    files->Json("case.json",request,false);
    QJsonObject summary{{"kind",common?"common_axone_calibration_v1":"a2_calibration_only"},{"complete",false},
        {"training_calls",0},{"independent_test",false},{"maximum_windows",51}};
    try{
        const auto report=Calibrate();
        Reset(arbor,false);
        const auto final=Fingerprints(arbor);
        Require(before["tree_sha256"]==final["tree_sha256"],"a2_cal_tree_changed");
        const auto saved=RestoreTarget(request["trained_isi_s"].toArray(),
            common?trials[0].toObject()["source_ticks"].toArray():QJsonArray{});
        files->Json("final-arbor.json",saved);
        files->Json("final-fingerprints.json",final);
        Fresh();
        arbor=NmsdkTools::ImportAxoneArborArchive(saved,*model);
        NmsdkTools::VerifyModelIdentity(saved["graph"].toObject()["identity"].toObject(),model.Get());
        Require(Fingerprints(arbor)==final,"a2_cal_restore_changed");
        summary["complete"]=true;
        summary["restored"]=true;
        summary["calibration_confirmed"]=report["recipients"].toArray().at(0).toObject()["calibration_confirmed"];
        summary["observations"]=report["completed_global_observations"];
    }catch(const std::exception& e){
        summary["error"]=QString::fromUtf8(e.what());files->Finish(summary);throw;
    }
    files->Finish(summary);
}

TEST_F(AxoneP8ScientificTrainCal, ExecutesPublishedTrainingAndJointCalibration){
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("P8ScientificTrainCal");dense=std::make_unique<DenseWindow>(*files);
    QJsonObject summary{{"kind","axone_p8_private_training_calibration_run"},{"schema_version",1},{"complete",false},{"scientific_P8_complete",false},{"independent_Test_executed",false}};
    try{
        Load();files->Json("case.json",condition,false);files->Json("initial-fingerprints.json",Fingerprints(arbor));
        Train();Reset(arbor,false);const auto report=Calibrate();Export(report,summary);
    }catch(const std::exception& e){summary["error"]=QString::fromUtf8(e.what());summary["training_report"]=trainingReport;files->Finish(summary);throw;}
}
TEST_F(AxoneP8ScientificTrainCal, DiagnosesManagedControllerAttachmentWithoutCalculations){
    // Engineering diagnostic only: preserve the nested attachment reason
    // that the scientific coordinator's outer exception cannot serialize.
    // Do not call Next/Begin/Calculate or consume a scientific first claim.
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("P8AttachmentDiagnostic");
    QJsonObject summary{{"kind","axone_p8_managed_attachment_diagnostic"},{"schema_version",1},
        {"scientific_training_performed",false},{"physical_calculations",0},
        {"Cal_executed",false},{"Test_executed",false},{"full_P8_accepted",false}};
    try{
        Load();Require(binding["method"]==QJsonValue("managed")&&arbor.receivers.size()==2,
            "p8_attachment_diagnostic_original_managed_R2_only");
        const auto schedule=condition["schedule"].toString();
        Require(schedule=="complete_sessions"||schedule=="safe_step_round_robin",
            "p8_attachment_diagnostic_known_schedule");
        Packet(arbor,Managed(0).sourceIsi);Reset(arbor,true);
        const auto before=NmsdkTools::IdentifyModel(model.Get());
        const auto clock=environment->GetTime().GetTime();
        files->Json("case.json",condition,false);files->Json("before-attachment.json",before);
        // Attachment intentionally has one conservative refusal for several
        // dependency predicates. Preserve the native audit before that guard
        // so incomplete analysis is distinguishable from an actual extra
        // recipient or cycle. This grants no mutation authority.
        QJsonArray dependencyReports;
        for(const auto& receiver:arbor.receivers){
            std::vector<UEPtr<UContainer>> changed;
            for(const auto& path:receiver.paths){
                auto leaf=dynamic_pointer_cast<NAxoneChainAndDelay>(arbor.tree->GetPortComponent(path.port));
                Require(bool(leaf),"p8_attachment_diagnostic_private_leaf");
                auto delay=leaf->GetComponentL<NAxoneDelay>("Delay1",true);
                Require(bool(delay),"p8_attachment_diagnostic_private_delay");changed.push_back(delay.Get());
            }
            const auto dependency=DiscoverAxoneTreeDependencies(*model,*arbor.tree,changed);
            dependencyReports.append(QJsonObject{{"receiver_id",QString::fromStdString(receiver.id)},
                {"complete",dependency.complete},{"feed_forward_safe",dependency.feedForwardSafe},
                {"affected_receiver_count",int(dependency.affectedReceivers.size())},{"native_evidence",dependency.evidence}});
        }
        files->Json("dependencies-before-attachment.json",QJsonObject{{"receivers",dependencyReports},
            {"physical_calculations",0},{"mutation_authority_granted",false}},false);
        bool attached=false,detached=false,recovery=false;QJsonObject report;
        if(schedule=="complete_sessions"){
            const auto result=AttachAxoneArborTrainingController(arbor,Controller(0,false));
            report=result.report;attached=result.attached;recovery=result.recoveryRequired;
            if(attached){const auto removed=DetachAxoneArborTrainingController(arbor,*result.controller);
                files->Json("detachment.json",removed.report);
                detached=removed.detached&&removed.retainedPhysicsVerified;recovery|=removed.recoveryRequired;}
        }else{
            std::vector<AxoneArborTrainingControllerSpec> specs;
            for(unsigned i=0;i<arbor.receivers.size();++i)specs.push_back(Controller(i,false));
            AxoneArborTrainingCohort cohort("P8_engineering_attachment_only",arbor,std::move(specs));
            attached=cohort.Attach();report=cohort.Report();recovery=cohort.RecoveryRequired();
            if(attached){detached=cohort.Detach();recovery|=cohort.RecoveryRequired();
                files->Json("detachment.json",cohort.Report());}
        }
        files->Json("attachment-report.json",report,false);
        const auto after=NmsdkTools::IdentifyModel(model.Get());files->Json("after-attachment.json",after);
        const bool sameClock=environment->GetTime().GetTime()==clock;
        summary["case_id"]=condition["id"];summary["schedule"]=schedule;
        summary["attached"]=attached;summary["detached_after_success"]=detached;
        summary["recovery_required"]=recovery;summary["clock_unchanged"]=sameClock;
        summary["full_physical_identity_restored"]=after==before;
        summary["diagnostic_collection_complete"]=true;files->Finish(summary);
        EXPECT_TRUE(attached)<<QJsonDocument(report).toJson(QJsonDocument::Compact).toStdString();
        EXPECT_FALSE(recovery);EXPECT_TRUE(sameClock);EXPECT_EQ(after,before);
        if(attached)EXPECT_TRUE(detached);
    }catch(const std::exception& error){
        summary["diagnostic_collection_complete"]=false;summary["reason"]=error.what();
        files->Finish(summary);throw;
    }
}
TEST_F(AxoneP8ScientificTrainCal, ReplaysRecordedReceiverBoundaryWithOneTranslatedPulse){
    if(!std::getenv("TIMELEARNER_A3_RECEIVER"))GTEST_SKIP()<<"Explicit post hoc receiver diagnostic required";
    const auto request=JsonInput("case.json");
    const auto raw=Read(Input("arbor.json"),32*1024*1024);
    const auto recorded=Read(Input("recorded.json"));
    Require(request["kind"]==QJsonValue("a3_receiver_replay") &&
            request["archive_sha256"]==Sha(raw) &&
            Sha(recorded)=="d2e155542dcc536954a42bf511b05a9dc9d4415c2fc6f4d75cfb6ea5c2bdc3df",
            "a3_recording_binding");
    const auto archive=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    const auto observed=ParseStrictNativeJsonBytes(recorded,1024*1024);
    const auto rows=observed["rows"].toArray();
    const auto job=request["operation"].toString();
    const bool intervene=(job=="translate");
    Require(rows.size()==4 && observed["window_ticks"]==QJsonValue(2001) &&
            (job=="control" || (intervene && request["control_verified"]==QJsonValue(true) &&
              request["control_audit_sha256"].toString().size()==64)),"a3_scope");
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("A3Receiver");
    files->Json("case.json",request,false);
    QJsonArray windows;
    const auto replay=[&](int index,int offset){
        Fresh();
        const auto row=rows[index].toObject();
        const int ordinal=row["ordinal"].toInt(-1);
        const auto ports=row["ports"].toArray();
        Require(ports.size()==4 && (!offset || (ordinal==59 && (offset==1 || offset==-1))),
                "a3_only_window59");
        std::vector<std::vector<unsigned>> transitions;
        for(const auto& port:ports){
            auto edges=Ticks(port.toArray());
            Require((edges.size()==8 || edges.size()==10) && edges.back()<=2000,"a3_complete_packet");
            transitions.push_back(std::move(edges));
        }
        // Translate both edges of the first pulse on the first path.
        // Leave every other event, including later pulses on that path, intact.
        if(offset){
            auto& first=transitions.front();
            Require(first[0]==673 && first[1]==697 && first[2]>698,"a3_pulse");
            first[0]=unsigned(673+offset);first[1]=unsigned(697+offset);
        }
        arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
        NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
        Require(arbor.receivers.size()==1 && arbor.receivers.front().paths.size()==4 &&
                Fingerprints(arbor)==request["initial"].toObject(),"a3_receiver_binding");
        auto& r=arbor.receivers.front();
        auto zone=r.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
        Require(bool(zone) && row["threshold"]==QJsonValue(.054520671118012246),"a3_frozen_threshold");
        const auto marker=model->OperationFailureSequence();
        zone->Threshold=row["threshold"].toDouble();
        model->Init();
        Reset(arbor,true);
        const auto before=Fingerprints(arbor);
        const auto name="receiver"+std::to_string(ordinal)+(offset>0?"later":offset<0?"earlier":"control");
        dense=std::make_unique<DenseWindow>(*files);
        dense->Open(arbor,name);
        for(unsigned tick=0;tick<=2000;++tick){
            // Drive the four ports externally. Only the receiver is evaluated.
            for(unsigned j=0;j<4;++j){
                const auto& edges=transitions[j];
                const auto count=std::upper_bound(edges.begin(),edges.end(),tick)-edges.begin();
                auto leaf=arbor.tree->GetPortComponent(r.paths[j].port);
                Require(bool(leaf),"a3_terminal");
                (*leaf->Output).Assign(1,1,double(count%2));
            }
            Require(r.receiver->Calculate(),"a3_receiver_step");
            NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
            dense->Sample(tick,environment->GetTime().GetDoubleTime(),0.);
            environment->IncreaseModelTimeByStep();
        }
        const auto trace=dense->Close();
        dense.reset();
        Require(Fingerprints(arbor)==before && zone->Threshold.GetData()==row["threshold"].toDouble(),
                "a3_changed_receiver");
        windows.append(QJsonObject{{"ordinal",ordinal},{"translated_by",offset},{"traces",trace},
                                   {"fingerprints",before}});
    };
    if(intervene){replay(2,-1);replay(2,1);}
    else for(int i=0;i<4;++i)replay(i,0);
    files->Finish(QJsonObject{{"kind","a3_receiver_boundary"},{"complete",true},{"windows",windows},
                             {"training",false},{"source_driven",false},{"independent_test",false}});
}
TEST_F(AxoneP8ScientificTrainCal, MeasuresHistoricalTeacherOnOneRestoredReference){
    if(!std::getenv("TIMELEARNER_A4_TEACHER"))GTEST_SKIP()<<"Explicit A4 reference required";
    auto logger=environment->GetLogger();ASSERT_TRUE(logger);
    struct RestoreMask {
        UEPtr<UExceptionLogger> logger;
        unsigned mask;
        ~RestoreMask(){logger->SetDebugSysEventsMask(mask);}
    } restore{logger.Get(),logger->GetDebugSysEventsMask()};
    logger->SetDebugSysEventsMask(restore.mask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
    const auto request=JsonInput("case.json");
    const auto raw=Read(Input("arbor.json"),32*1024*1024);
    const auto declared=Read(Input("teacher25.json"));
    Require(request["kind"]==QJsonValue("a4_teacher_reference") && request["archive_sha256"]==Sha(raw) &&
            Sha(declared)=="31bf9034ee6d40a34d3b27dcd7c7cbfc21f05fcaacda09f085b856d5037036a6",
            "a4_historical_case");
    binding=ParseStrictNativeJsonBytes(declared,1024*1024);
    const auto archive=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
    const auto before=Fingerprints(arbor);
    Require(arbor.receivers.size()==1 && before==request["trained"].toObject(),"a4_receiver");
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("A4Teacher");
    files->Json("case.json",request,false);
    dense=std::make_unique<DenseWindow>(*files);
    AxoneArborLocalSequenceItem item;
    item.controller=Controller(0,true);
    item.training=Local(0);
    item.training.plasticityEnabled=false;
    item.training.diagnosticReferenceOnly=true;
    item.training.endTick=2000;
    item.feedbackDelaySeconds.assign(4,.002);
    item.auxiliaryPrefix="A4Feedback";
    Require(item.training.feedbackMode==AxoneLocalFeedbackMode::PhysicalTeacher &&
            item.training.teacherFirstIsi==.02999996 && item.training.rules.size()==4,
            "a4_teacher_declaration");
    // Compare the historical teacher with one lead derived from the training
    // recording. This is a timing diagnostic, never a new training target.
    if(request.contains("teacher_tick")){
        Require(request["teacher_tick"]==QJsonValue(719) &&
                request["training_audit"]==QJsonValue("7710018971293df91ff6008313460213f5f6f24912ec1ea0cebd4e6eb9b03c6a"),
                "a4_unexpected_teacher_tick");
        item.training.teacherFirstIsi=719./20000.;
    }
    AxoneArborLocalSequence sequence("A4_teacher",arbor,{item});
    Packet(arbor,item.training.sourceIsi);Reset(arbor,true);
    sequence.StartNextReceiver();
    const auto p=sequence.Next();
    Require(p && p->presentation.purpose=="CapturingReferences" &&
            p->presentation.inputIndex==0 && p->presentation.request.endTick==2000,
            "a4_reference_only");
    dense->Open(arbor,"reference",true);
    Reset(arbor,true);sequence.Begin();Calculate(2000);
    const auto observation=sequence.Finish();
    const auto traces=dense->Close();
    Require(observation.captureComplete && observation.packetPreserved && !sequence.Next(),
            "a4_complete_single_reference");
    sequence.CompleteReceiver();
    Require(sequence.Complete() && !sequence.RecoveryRequired(),"a4_cleanup");
    const auto report=sequence.Report();
    files->Json("sequence.json",report);
    const auto session=report["receivers"].toArray().at(0).toObject()["training_at_closed_session"].toObject();
    // Archive identity inspection requires a quiescent generator after cleanup.
    Reset(arbor,true);
    Require(session["state"]==QJsonValue("DiagnosticReferenceOnly") &&
            session["training_complete"]==QJsonValue(false) && Fingerprints(arbor)==before,
            "a4_unmodified_model");
    files->Finish(QJsonObject{{"kind","a4_teacher_reference"},{"complete",true},
                             {"training",false},{"independent_test",false},{"traces",traces}});
}
// Restore the target stimulus after the last foil without presenting it.
// The result is a derivative archive; no classifier certificate is issued.
TEST_F(AxoneP8ScientificTrainCal, RestoresTargetOfVerifiedDevelopmentCalibration){
    if(!std::getenv("TIMELEARNER_A2_EXPORT"))GTEST_SKIP()<<"Explicit development re-export required";
    const auto request=JsonInput("case.json");
    const auto raw=Read(Input("arbor.json"),32*1024*1024);
    Require(request["kind"]==QJsonValue("a2_restore_target") &&
            request["archive_sha256"]==Sha(raw) && request["confirmed"]==QJsonValue(true) &&
            request["cal_audit_sha256"].toString().size()==64,"a2_export_unbound_calibration");
    const auto archive=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
    Require(arbor.receivers.size()==1 && Fingerprints(arbor)==request["calibrated"].toObject(),
            "a2_export_receiver");
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("A2Export");
    files->Json("case.json",request,false);
    const auto saved=RestoreTarget(request["trained_isi_s"].toArray());
    files->Json("target-arbor.json",saved);
    Fresh();
    arbor=NmsdkTools::ImportAxoneArborArchive(saved,*model);
    NmsdkTools::VerifyModelIdentity(saved["graph"].toObject()["identity"].toObject(),model.Get());
    Require(Fingerprints(arbor)==request["calibrated"].toObject(),"a2_export_changed_receiver");
    files->Finish(QJsonObject{{"kind","a2_target_restored"},{"complete",true},
                             {"training_calls",0},{"windows",0},{"independent_test",false}});
}
// This measures stability near an already aligned solution, not acquisition.
// The only contrast between the two runs is the delay write permission.
TEST_F(AxoneP8ScientificTrainCal, PerturbsOneAlignedDelayAndMeasuresThreeLocalUpdates){
    if(!std::getenv("TIMELEARNER_A4_PAIRED"))GTEST_SKIP()<<"Explicit A4 recovery contrast required";
    auto logger=environment->GetLogger();ASSERT_TRUE(logger);
    struct RestoreMask {
        UEPtr<UExceptionLogger> logger;
        unsigned mask;
        ~RestoreMask(){logger->SetDebugSysEventsMask(mask);}
    } restore{logger.Get(),logger->GetDebugSysEventsMask()};
    logger->SetDebugSysEventsMask(restore.mask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
    const auto request=JsonInput("case.json");
    const auto raw=Read(Input("arbor.json"),32*1024*1024);
    const auto declared=Read(Input("teacher25.json"));
    Require(request["kind"]==QJsonValue("a4_one_tick_contrast") && request["plasticity"].isBool() &&
            request["archive_sha256"]==Sha(raw) &&
            request["training_audit"]==QJsonValue("7710018971293df91ff6008313460213f5f6f24912ec1ea0cebd4e6eb9b03c6a") &&
            Sha(declared)=="31bf9034ee6d40a34d3b27dcd7c7cbfc21f05fcaacda09f085b856d5037036a6",
            "a4_paired_case");
    binding=ParseStrictNativeJsonBytes(declared,1024*1024);
    const auto archive=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
    const auto before=Fingerprints(arbor);
    Require(arbor.receivers.size()==1 && arbor.receivers.front().paths.size()==4 &&
            before==request["trained"].toObject(),"a4_wrong_anchor");
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("A4Pair");
    files->Json("case.json",request,false);
    dense=std::make_unique<DenseWindow>(*files);
    const auto marker=model->OperationFailureSequence();
    auto leaf=arbor.tree->GetPortComponent(arbor.receivers.front().paths.front().port);
    Require(bool(leaf),"a4_path");
    auto delay=leaf->GetComponentL<NAxoneDelay>("Delay1",true);
    Require(bool(delay) && std::floor(delay->DelayTime.GetData()*20000.)==620.,"a4_initial_ticks");
    delay->DelayTime=std::nextafter(621./20000.,std::numeric_limits<double>::infinity());
    Require(delay->Build(),"a4_rebuild_delay");
    model->Init();
    Reset(arbor,true);
    NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
    Require(std::floor(delay->DelayTime.GetData()*20000.)==621.,"a4_applied_perturbation");
    const auto displaced=Fingerprints(arbor);
    files->Json("displaced-arbor.json",NmsdkTools::ExportAxoneArborArchive(arbor));
    AxoneArborLocalSequenceItem item;
    item.controller=Controller(0,true);
    item.training=Local(0);
    item.training.plasticityEnabled=request["plasticity"].toBool();
    item.training.learningPresentations=3;
    item.training.teacherFirstIsi=719./20000.;
    item.training.endTick=2000;
    for(auto& rule:item.training.rules)rule.pairing=AxoneLocalPairing::LastArrivalBeforeFeedback;
    item.feedbackDelaySeconds.assign(4,.002);
    item.auxiliaryPrefix="A4Pair";
    AxoneArborLocalSequence sequence("A4_pair",arbor,{item});
    Packet(arbor,item.training.sourceIsi);Reset(arbor,true);
    sequence.StartNextReceiver();
    while(const auto p=sequence.Next()){
        Require(windows<11 && p->presentation.request.endTick==2000,"a4_pair_budget");
        dense->Open(arbor,"train"+std::to_string(windows),true);
        Reset(arbor,true);sequence.Begin();Calculate(2000);
        SaveTraining(p->receiverId,p->presentation.purpose,p->presentation.inputIndex,sequence.Finish());
    }
    sequence.CompleteReceiver();
    Require(sequence.Complete() && !sequence.RecoveryRequired(),"a4_pair_cleanup");
    const auto report=sequence.Report();
    files->Json("sequence.json",report);
    const auto session=report["receivers"].toArray().at(0).toObject()["training_at_closed_session"].toObject();
    Require(windows==11 && session["learning_presentations"]==QJsonValue(3) &&
            session["edit_journal"].toArray().size()==3 &&
            (session["state"]==QJsonValue("Exact") || session["state"]==QJsonValue("OutsideTolerance")),
            "a4_pair_incomplete");
    Reset(arbor,true);
    const auto final=Fingerprints(arbor);
    Require(final["recipients"]==before["recipients"] &&
            final["source_model_sha256"]==before["source_model_sha256"] &&
            (item.training.plasticityEnabled || displaced==final),"a4_pair_unowned_change");
    const auto saved=NmsdkTools::ExportAxoneArborArchive(arbor);
    files->Json("final-arbor.json",saved);
    Fresh();
    arbor=NmsdkTools::ImportAxoneArborArchive(saved,*model);
    NmsdkTools::VerifyModelIdentity(saved["graph"].toObject()["identity"].toObject(),model.Get());
    Require(Fingerprints(arbor)==final,"a4_pair_restore");
    files->Finish(QJsonObject{{"kind","a4_local_recovery"},{"complete",true},{"windows",int(windows)},
                             {"before",before},{"displaced",displaced},{"final",final},
                             {"state",session["state"]},{"plasticity",item.training.plasticityEnabled},
                             {"restored",true},{"independent_test",false}});
}
TEST_F(AxoneP8ScientificTrainCal, ProbesReceiverFeedbackBeforeDuringAndAfterThresholdCalibration){
    if(!std::getenv("TIMELEARNER_A5_RECEIVER"))GTEST_SKIP()<<"Explicit A5 receiver probe required";
    ReceiverFeedbackProbe(Probe::ThresholdSeries);
}

TEST_F(AxoneP8ScientificTrainCal, MeasuresReceiverFeedbackOnDisplacedArchive){
    if(!std::getenv("TIMELEARNER_A11_RECEIVER"))GTEST_SKIP()<<"Explicit A11 receiver probe required";
    ReceiverFeedbackProbe(Probe::Displaced);
}

TEST_F(AxoneP8ScientificTrainCal, MeasuresReceiverFeedbackBeforeDelayTraining){
    if(!std::getenv("TIMELEARNER_A13_RECEIVER"))GTEST_SKIP()<<"Explicit A13 receiver probe required";
    ReceiverFeedbackProbe(Probe::Initial);
}

TEST_F(AxoneP8ScientificTrainCal, MeasuresReceiverFeedbackAfterTerminalAlignment){
    if(!std::getenv("TIMELEARNER_A15_RECEIVER"))GTEST_SKIP()<<"Explicit A15 alignment probe required";
    ReceiverFeedbackProbe(Probe::TerminalAlignment);
}

TEST_F(AxoneP8ScientificTrainCal, MeasuresSomaticPeaksAfterTerminalAlignment){
    if(!std::getenv("TIMELEARNER_A17_REFERENCE"))GTEST_SKIP()<<"Explicit A17 reference probe required";
    ReceiverFeedbackProbe(Probe::TerminalReference);
}

TEST_F(AxoneP8ScientificTrainCal, ReadsReceiverThresholdAfterGraphReplacement){
    if(!std::getenv("TIMELEARNER_A15_IMPORT"))GTEST_SKIP()<<"Explicit A15 import check required";
    const auto raw=Read(Input("arbor.json"),32*1024*1024);
    Require(Sha(raw)=="cdacc8dac75e30947e0e9d34fe3260e400ca4fb67dc6207388694065d090a620",
            "a15_archived_graph");
    const auto saved=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    QJsonObject expected;
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("A15Import");
    for(unsigned i=0;i<2;++i){
        if(i)Fresh();
        const auto marker=model->OperationFailureSequence();
        arbor=NmsdkTools::ImportAxoneArborArchive(saved,*model);
        NmsdkTools::VerifyModelIdentity(saved["graph"].toObject()["identity"].toObject(),model.Get());
        if(!i)expected=Fingerprints(arbor);
        Reset(arbor,true);
        const auto row=ReceiverProbeRow(expected,QJsonObject{},false);
        Require(row["threshold"]==QJsonValue(0.04769946004568518),"a15_threshold_after_import");
        NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
    }
    files->Finish(QJsonObject{{"kind","a15_import_check"},{"complete",true},{"windows",0},
                             {"imports",2},{"fingerprints",expected},{"independent_test",false}});
}

void AxoneP8ScientificTrainCal::ReceiverFeedbackProbe(Probe mode){
    const bool reference=mode==Probe::TerminalReference;
    const bool align=mode==Probe::TerminalAlignment || reference;
    const bool initial=mode==Probe::Initial || align;
    const bool displaced=mode==Probe::Displaced;
    const bool single=mode!=Probe::ThresholdSeries;
    auto logger=environment->GetLogger();ASSERT_TRUE(logger);
    struct RestoreMask {
        UEPtr<UExceptionLogger> logger;
        unsigned mask;
        ~RestoreMask(){logger->SetDebugSysEventsMask(mask);}
    } restore{logger.Get(),logger->GetDebugSysEventsMask()};
    logger->SetDebugSysEventsMask(restore.mask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
    const auto request=JsonInput("case.json");
    const auto raw=Read(Input("arbor.json"),32*1024*1024);
    const auto declared=Read(Input("teacher25.json"));
    const QString kind=reference ? "a17_reference_probe" : align ? "a15_aligned_probe" :
                       initial ? "a13_initial_probe" : displaced ? "a11_receiver_probe" : "a5_receiver_probe";
    Require(request["kind"]==kind && request["archive_sha256"]==Sha(raw) &&
            Sha(declared)=="31bf9034ee6d40a34d3b27dcd7c7cbfc21f05fcaacda09f085b856d5037036a6",
            "a5_historical_case");
    binding=ParseStrictNativeJsonBytes(declared,1024*1024);
    const auto archive=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
    const auto before=Fingerprints(arbor);
    Require(arbor.receivers.size()==1 && before==request[initial ? "initial" : "trained"].toObject(),"a5_receiver");
    if(initial){
        // The untrained A2-25 archive is fixed. No previously learned path delays.
        Require(Sha(raw)=="5e369478296d7c49bd94664481975f895034f26cf46e98cbec6e393214e818de" &&
                request["physical_windows"]==QJsonValue(1) && request["independent_test"]==QJsonValue(false) &&
                request["plasticity"]==QJsonValue(false) && !request.contains("correction_ticks") &&
                arbor.receivers.front().paths.size()==4,"a13_initial_state");
        for(const auto& path:arbor.receivers.front().paths){
            auto leaf=arbor.tree->GetPortComponent(path.port);
            Require(bool(leaf),"a13_leaf");
            auto delay=leaf->GetComponentL<NAxoneDelay>("Delay1",true);
            Require(bool(delay) && std::floor(delay->DelayTime.GetData()*20000.)==40.,"a13_initial_delay");
        }
    }
    if(align){
        // A single frozen A2-25 intervention. No writes during the observation.
        const auto timing=Read(Input("prefix.json"));
        Require(Sha(timing)=="ecf43d7425200785f8aadffdca439aab0052f7ec0ddc34c1d695a6795e76dd2d" &&
                request["prefix_sha256"]==Sha(timing) &&
                request["calibrated_threshold"]==QJsonValue(0.04769946004568518),"a15_prefix_binding");
        const auto plan=ParseStrictNativeJsonBytes(timing,1024*1024);
        const auto starts=plan["observed"].toArray();
        const auto ticks=plan["new"].toArray();
        const int trigger=plan["trigger"].toInt(-1);
        Require(starts.size()==4 && ticks.size()==4 && trigger>0 && trigger<2000,"a15_prefix_shape");
        const auto marker=model->OperationFailureSequence();
        for(int i=0;i<4;++i){
            const auto row=starts.at(i).toArray();
            Require(row.size()==4 && row.last()==QJsonValue(trigger),"a15_prefix_order");
            const int tick=40+trigger-row.at(i).toInt(-1);
            Require(tick>=40 && tick<=12000 && ticks.at(i)==QJsonValue(tick),"a15_prefix_delta");
            if(i==3){Require(tick==40,"a15_fixed_path");continue;}
            auto leaf=arbor.tree->GetPortComponent(arbor.receivers.front().paths.at(i).port);
            Require(bool(leaf),"a15_leaf");
            auto delay=leaf->GetComponentL<NAxoneDelay>("Delay1",true);
            Require(bool(delay),"a15_delay");
            delay->DelayTime=std::nextafter(double(tick)/20000.,std::numeric_limits<double>::infinity());
            Require(delay->Build() && std::floor(delay->DelayTime.GetData()*20000.)==tick,"a15_delay_tick");
        }
        model->Init();
        Reset(arbor,true);
        NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
    }
    // A verified, previously perturbed A4 archive is imported in each process.
    // The correction, if any, is determined externally from the first recording.
    const auto step=request["correction_ticks"];
    const bool repair=displaced && step==QJsonValue(-1);
    if(displaced){
        Require((step==QJsonValue(0) || repair) && request["physical_windows"]==QJsonValue(1) &&
                request["independent_test"]==QJsonValue(false) && request["plasticity"]==QJsonValue(false) &&
                arbor.receivers.front().paths.size()==4,"a11_one_window");
        const auto marker=model->OperationFailureSequence();
        auto leaf=arbor.tree->GetPortComponent(arbor.receivers.front().paths.front().port);
        Require(bool(leaf),"a11_first_path");
        auto delay=leaf->GetComponentL<NAxoneDelay>("Delay1",true);
        Require(bool(delay) && std::floor(delay->DelayTime.GetData()*20000.)==621.,"a11_displacement");
        if(repair){
            delay->DelayTime=std::nextafter((621.+step.toInt())/20000.,std::numeric_limits<double>::infinity());
            Require(delay->Build(),"a11_rebuild");
            model->Init();
            Reset(arbor,true);
            Require(Fingerprints(arbor)==request["original"].toObject(),"a11_restore_graph");
        }
        NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
    }
    const auto configured=Fingerprints(arbor);
    const auto directory=reference ? "A17Receiver" : align ? "A15Receiver" :
                         initial ? "A13Receiver" : displaced ? "A11Receiver" : "A5Receiver";
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>(directory);
    files->Json("case.json",request,false);
    dense=std::make_unique<DenseWindow>(*files);
    auto zone=arbor.receivers.front().receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
    const double threshold=request["calibrated_threshold"].toDouble();
    Require(bool(zone) && zone->Threshold.GetData()==1. && threshold>0. && threshold<1.,
            "a5_threshold");
    QJsonArray rows;
    for(unsigned i=single ? 1u : 0u;i<(single ? 2u : 3u);++i){
        const auto name="receiver"+std::to_string(i);
        const auto marker=model->OperationFailureSequence();
        const bool atOperatingThreshold=i==1 && !reference;
        zone->Threshold=atOperatingThreshold ? threshold : 1.;
        model->Init();
        Reset(arbor,true);
        const auto expected=Fingerprints(arbor);
        auto target=atOperatingThreshold ? request["calibrated"].toObject() : before;
        if((displaced && !repair) || align){
            // Only the axonal delay settings differ from the reference tree.
            target["tree_sha256"]=configured["tree_sha256"];
        }
        Require(expected==target,"receiver_probe_model");
        if(align){
            const auto saved=NmsdkTools::ExportAxoneArborArchive(arbor);
            files->Json("aligned-arbor.json",saved);
            NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
            zone=0;
            Fresh();
            const auto imported=model->OperationFailureSequence();
            arbor=NmsdkTools::ImportAxoneArborArchive(saved,*model);
            NmsdkTools::VerifyModelIdentity(saved["graph"].toObject()["identity"].toObject(),model.Get());
            Require(Fingerprints(arbor)==expected,"a15_cold_restore");
            NmsdkTools::RequireNativeOperationsUnchanged(*model,imported);
        }
        const auto observationMarker=model->OperationFailureSequence();
        if(!align)NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
        AxoneArborLocalSequenceItem item;
        item.controller=Controller(0,true);
        item.training=Local(0);
        item.training.plasticityEnabled=false;
        item.training.feedbackMode=AxoneLocalFeedbackMode::ReceiverActivity;
        item.training.teacherFirstIsi=0.;
        item.training.endTick=2000;
        item.feedbackDelaySeconds.assign(4,.002);
        item.auxiliaryPrefix="A5Feedback";
        AxoneArborLocalSequence sequence("A5_"+name,arbor,{item});
        Packet(arbor,item.training.sourceIsi);Reset(arbor,true);
        sequence.StartNextReceiver();
        const auto p=sequence.Next();
        Require(p && p->presentation.purpose=="CapturingReferences" &&
                p->presentation.inputIndex==0 && p->presentation.request.endTick==2000,
                "a5_first_reference");
        dense->Open(arbor,name,true);
        Reset(arbor,true);sequence.Begin();Calculate(2000);
        const auto observation=sequence.Finish();
        const auto traces=dense->Close();
        // A spike may reset the somatic signal before its reference maximum.
        // Preserve the native verdict even when the feedback pulse is measurable.
        files->Json(name+"-observation.json",TrainJson(observation));
        Require(observation.captureComplete && observation.packetPreserved,
                "a5_physical_capture");
        // Close only the recorded window. No fitting or delay update is requested.
        sequence.Stop("single_receiver_probe");
        Require(!sequence.RecoveryRequired() && !sequence.Complete(),"a5_cleanup");
        const auto report=sequence.Report();
        files->Json(name+"-session.json",report);
        const auto attempt=report["interrupted_session"].toObject()["training_before_stop"].toObject();
        Require(attempt["complete_physical_windows"]==QJsonValue(1) &&
                attempt["learning_presentations"]==QJsonValue(0) &&
                attempt["edit_journal"].toArray().isEmpty() &&
                (atOperatingThreshold || observation.evidence.observation.valid),"a5_packet_or_control");
        Reset(arbor,true);
        NmsdkTools::RequireNativeOperationsUnchanged(*model,observationMarker);
        rows.append(ReceiverProbeRow(expected,traces,observation.evidence.observation.valid));
    }
    files->Finish(QJsonObject{{"kind",kind},{"complete",true},
                             {"training",false},{"independent_test",false},{"probes",rows}});
}

// Re-read a single, previously characterized A2 development foil on the
// unchanged A17 arbor. No training, threshold selection or full-panel run.
TEST_F(AxoneP8ScientificTrainCal, ReadsLimitingDevelopmentFoilAfterTerminalAlignment){
    if(!std::getenv("TIMELEARNER_A19_FOIL"))GTEST_SKIP()<<"Explicit A19 development probe required";
    auto logger=environment->GetLogger();ASSERT_TRUE(logger);
    struct RestoreMask {
        UEPtr<UExceptionLogger> logger;
        unsigned mask;
        ~RestoreMask(){logger->SetDebugSysEventsMask(mask);}
    } restore{logger.Get(),logger->GetDebugSysEventsMask()};
    logger->SetDebugSysEventsMask(restore.mask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));

    const auto raw=Read(Input("arbor.json"),32*1024*1024);
    const auto panel=Read(Input("historical-cal.json"));
    Require(Sha(raw)=="70e19c7a2bc9a7cc8d49c68905552dac271d8f227c3ec87bc7dc2e808bb38132" &&
            Sha(panel)=="facbdaf5ea7d97f5b835e2851bc92911675ea0e208e9e43ff2339879b9bf2452",
            "a19_development_inputs");
    const auto trials=ParseStrictNativeJsonBytes(panel,1024*1024)["trials"].toArray();
    Require(trials.size()==17,"a19_panel_size");
    const auto trial=trials.at(4).toObject();
    Require(trial["sample_id"]==QJsonValue("mainv1_span25_calibration_foil_003") &&
            trial["source_ticks"]==QJsonArray{11,276,436,511} &&
            trial["end_tick"]==QJsonValue(30000),"a19_foil_identity");

    const auto archive=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    const auto marker=model->OperationFailureSequence();
    arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
    Require(arbor.receivers.size()==1 && arbor.receivers.front().paths.size()==4,"a19_receiver");
    const auto frozen=Fingerprints(arbor);
    const auto receiver=frozen["recipients"].toArray().first().toObject();
    Require(receiver["threshold"]==QJsonValue(1),"a19_high_threshold");

    AxoneArborReadoutRequest q;
    q.runId="A19_readout";
    q.trialId=trial["sample_id"].toString().toStdString();
    q.sourceIsi=Doubles(trial["isi_s"].toArray());
    q.expectedSourceTicks=Ticks(trial["source_ticks"].toArray());
    q.endTick=30000;
    q.maximumSamples=30001;
    q.expectedTreeSha256=frozen["tree_sha256"].toString().toStdString();
    q.expectedReceiverSha256.push_back(receiver["model_sha256"].toString().toStdString());
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("A19Foil");
    dense=std::make_unique<DenseWindow>(*files);
    Packet(arbor,q.sourceIsi);
    Reset(arbor,true);
    dense->Open(arbor,"foil");
    q.onSample=[this](const AxoneArborSample& s){dense->Sample(s.tick,s.time,s.source);};
    AxoneArborReadout readout;
    readout.Begin(arbor,q);
    for(unsigned tick=0;tick<=q.endTick;++tick){
        model->Calculate();
        NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
        Require(readout.Observe(),"a19_observe");
        environment->IncreaseModelTimeByStep();
    }
    const auto result=readout.Finish();
    const auto traces=dense->Close();
    files->Json("foil.json",JointJson(result));
    Require(result.captureComplete && result.samples==30001,"a19_incomplete");
    Reset(arbor,true);
    const auto after=Fingerprints(arbor);
    // Source intervals differ from the training packet by construction.
    for(const auto key:{"tree_sha256","recipients","bindings_sha256"})
        Require(after[key]==frozen[key],"a19_changed_physics");
    NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
    files->Finish(QJsonObject{{"kind","a19_development_foil"},{"complete",true},
                             {"training",false},{"independent_test",false},{"windows",1},
                             {"trial",trial},{"before",frozen},{"after",after},{"traces",traces}});
}


// The first process has no edit input. The second uses a correction derived
// from that recording, then reimports the edited passive graph before reading.
// No target times from a trained graph are accepted by either process.
TEST_F(AxoneP8ScientificTrainCal, ReadsInitialOrCorrectedSomaticTiming){
    const auto flag=std::getenv("TIMELEARNER_A22_SOMA");
    if(!flag)GTEST_SKIP()<<"Explicit A22 development window required";
    const std::string mode(flag);
    const bool mean100=mode=="corrected_mean_100";
    // Reuse the passive common-window input on the development packet.
    const bool meanDevelopment=mode=="corrected_mean_development";
    const bool corrected=mean100 || meanDevelopment || mode=="corrected";
    Require(corrected || mode=="initial","a22_stage");
    auto logger=environment->GetLogger();ASSERT_TRUE(logger);
    struct RestoreMask {
        UEPtr<UExceptionLogger> logger;
        unsigned mask;
        ~RestoreMask(){logger->SetDebugSysEventsMask(mask);}
    } restore{logger.Get(),logger->GetDebugSysEventsMask()};
    logger->SetDebugSysEventsMask(restore.mask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));

    const auto raw=Read(Input("arbor.json"),32*1024*1024);
    const auto spec=Read(Input("case.json"));
    if(meanDevelopment){
        Require(Sha(raw)=="5e369478296d7c49bd94664481975f895034f26cf46e98cbec6e393214e818de" &&
                Sha(spec)=="877bcc27aef186af44cdb6b9acc98b03242a616b10bbf202d91fb6e76c45cc91",
                "a29_initial_graph_and_packet");
    }else if(mean100){
        Require(Sha(raw)=="ad80dc689d2a5e597ed4d16195b9425dea77c7f9c6ffe099ae98d7118361d5cb" &&
                Sha(spec)=="b65bc81ff6b2ed40724475bcab8d2f95a87f2f3bf79caee865ca8cd5f7f63aca",
                "a27_initial_graph_and_packet");
    }else{
        Require(Sha(raw)=="5e369478296d7c49bd94664481975f895034f26cf46e98cbec6e393214e818de" &&
                Sha(spec)=="4f743584d3444f2dc0ad5f739f10a1cd615a9a17e5986aaf4f35628547181d62",
                "a22_initial_graph_and_packet");
    }
    const auto request=ParseStrictNativeJsonBytes(spec,1024*1024);
    const auto archive=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
    const auto initial=Fingerprints(arbor);
    Require(arbor.receivers.size()==1 && arbor.receivers.front().paths.size()==4 &&
            initial==request[meanDevelopment?"frozen":"initial"].toObject(),"a22_initial_physics");
    const auto target=meanDevelopment?CommonPacket(request["input"].toObject()):request["target"].toObject();
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("A22Soma");
    QJsonObject plan;
    if(corrected){
        const auto bytes=Read(Input("proposal.json"));
        const auto pin=std::getenv("TIMELEARNER_A22_PROPOSAL_SHA256");
        Require(pin && Sha(bytes)==QString::fromLatin1(pin),"a22_bound_proposal");
        plan=ParseStrictNativeJsonBytes(bytes,1024*1024);
        if(mean100 || meanDevelopment){
            const auto trace=meanDevelopment?
                "929d5fa61b6718f61b45dd58930bfddb409fcf481983a64a27b526d0f9d605d9":
                "117de9753c87a5f31fc033af3eae58ebdd9bfe9af4a2211f87e3283580dd7018";
            Require(plan["checked_through"]==QJsonValue(30000) &&
                    plan["signal"].toString()==QString::fromLatin1(trace),"a27_complete_passive_trace");
        }
        const auto peaks=plan["peaks"].toArray(),delays=plan["delays"].toArray();
        const int cutoff=plan["observed_through"].toInt(-1);
        Require(plan["packet_checked"]==QJsonValue(true) && plan["samples"]==QJsonValue(30001) &&
                peaks.size()==4 && delays.size()==4 && cutoff>0 && cutoff<=30000 &&
                peaks.last()==QJsonValue(cutoff-1),"a22_peak_times");
        const auto marker=model->OperationFailureSequence();
        for(int i=0;i<4;++i){
            const int k=peaks.at(i).toInt(-1);
            Require(k>0 && k<cutoff && (!i || k>peaks.at(i-1).toInt()),"a22_order");
            const int tick=40+cutoff-1-k;
            Require(tick<=12000 && delays.at(i)==QJsonValue(tick),"a22_correction");
            auto leaf=arbor.tree->GetPortComponent(arbor.receivers.front().paths.at(i).port);
            Require(bool(leaf),"a22_leaf");
            auto delay=leaf->GetComponentL<NAxoneDelay>("Delay1",true);
            Require(bool(delay) && std::floor(delay->DelayTime.GetData()*20000.)==40.,"a22_delay");
            if(i==3)continue;
            delay->DelayTime=std::nextafter(double(tick)/20000.,std::numeric_limits<double>::infinity());
            Require(delay->Build() && std::floor(delay->DelayTime.GetData()*20000.)==tick,"a22_delay_tick");
        }
        model->Init();
        Reset(arbor,true);
        const auto changed=Fingerprints(arbor);
        const auto saved=NmsdkTools::ExportAxoneArborArchive(arbor);
        files->Json("corrected-arbor.json",saved);
        NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
        Fresh();
        arbor=NmsdkTools::ImportAxoneArborArchive(saved,*model);
        NmsdkTools::VerifyModelIdentity(saved["graph"].toObject()["identity"].toObject(),model.Get());
        Require(Fingerprints(arbor)==changed,"a22_cold_restore");
    }
    const auto frozen=Fingerprints(arbor);
    for(const auto key:{"source_model_sha256","recipients","bindings_sha256"})
        Require(frozen[key]==initial[key],"a22_receiver_changed");
    dense=std::make_unique<DenseWindow>(*files);
    binding["receiver_targets"]=QJsonArray{target};
    FreshJoint();
    Reset(arbor,true);
    Require(Fingerprints(arbor)==frozen,"a22_changed_during_readout");
    files->Finish(QJsonObject{{"kind","a22_somatic_timing"},{"complete",true},
                             {"training_calls",0},{"calibration_calls",0},{"independent_test",false},
                             {"windows",1},{"corrected",corrected},{"proposal",plan},{"frozen",frozen}});
}

// Prepare the passive development graph once. A separate readout process
// must import it for each packet, without changing its threshold.
TEST_F(AxoneP8ScientificTrainCal, ExportsDevelopmentThresholdWithoutPresentation){
    const auto pin=std::getenv("TIMELEARNER_DEVELOPMENT_THRESHOLD_SHA256");
    if(!pin)GTEST_SKIP()<<"Explicit development threshold request required";
    const auto raw=Read(Input("arbor.json"),32*1024*1024);
    const auto spec=Read(Input("threshold.json"));
    Require(Sha(spec)==QString::fromLatin1(pin) &&
            Sha(raw)=="7f130453f402fe782ab06ab3a32e45366ec3dbcf92faf3911ef8e555355fb161",
            "development_threshold_input");
    const auto request=ParseStrictNativeJsonBytes(spec,1024*1024);
    const auto archive=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    const double threshold=request["threshold"].toDouble();
    Require(request.size()==3 && request["archive_sha256"]==Sha(raw) &&
            threshold>0. && threshold<1.,"development_threshold_range");
    const auto marker=model->OperationFailureSequence();
    arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
    const auto before=Fingerprints(arbor);
    Require(arbor.receivers.size()==1 && arbor.receivers.front().paths.size()==4 &&
            before==request["frozen"].toObject(),"development_threshold_graph");
    {
        auto zone=arbor.receivers.front().receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
        Require(bool(zone) && zone->Threshold.GetData()==1.,"development_threshold_source");
        zone->Threshold=threshold;
    }
    model->Init();
    Reset(arbor,true);
    const auto frozen=Fingerprints(arbor);
    for(const auto key:{"source_model_sha256","tree_sha256","bindings_sha256"})
        Require(frozen[key]==before[key],"development_threshold_unexpected_edit");
    Require(frozen["recipients"].toArray().first().toObject()["threshold"]==QJsonValue(threshold),
            "development_threshold_write");
    const auto saved=NmsdkTools::ExportAxoneArborArchive(arbor);
    NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
    Fresh();
    const auto imported=model->OperationFailureSequence();
    arbor=NmsdkTools::ImportAxoneArborArchive(saved,*model);
    NmsdkTools::VerifyModelIdentity(saved["graph"].toObject()["identity"].toObject(),model.Get());
    Reset(arbor,true);
    Require(Fingerprints(arbor)==frozen,"development_threshold_import");
    NmsdkTools::RequireNativeOperationsUnchanged(*model,imported);
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("DevelopmentThreshold");
    files->Json("arbor.json",saved);
    files->Finish(QJsonObject{{"kind","development_threshold"},{"complete",true},
                             {"training_calls",0},{"calibration_calls",0},{"windows",0},
                             {"independent_test",false},{"before",before},{"frozen",frozen}});
}

// A development-only measurement. Keep the saved A29 graph intact on disk.
// In this isolated instance, take the receiver input from Delay2, driven
// directly by Delay1. Segment2 and Segment3 no longer drive the receiver.
// In stem mode the first delay is also driven directly by the common
// segment. The first branch segment remains observable but is bypassed.
// This is not an exportable Arbor binding or a training certificate.
TEST_F(AxoneP8ScientificTrainCal, MeasuresShortDevelopmentBranches){
    const auto pin=std::getenv("TIMELEARNER_SHORT_DEVELOPMENT_SHA256");
    if(!pin)GTEST_SKIP()<<"Explicit short-branch experiment required";
    // A replayable development recipe is separate from the Arbor archive.
    // A separate, pinned packet never changes the stored centre or settings.
    const auto action=qgetenv("TIMELEARNER_STEM_MODEL");
    const bool replay=action=="replay";
    const bool measurePacket=action=="measure_packet";
    const bool external=measurePacket || action=="check_packet";
    const bool reference=action=="reference";
    const bool restoring=replay || action=="restore" || external;
    const bool snapshot=restoring || action=="capture" || reference;
    Require(snapshot || action.isEmpty(),"stem_model_action");
    const auto spec=restoring ? Read(Input("model.json"),64*1024*1024) : Read(Input("short.json"));
    Require(Sha(spec)==QString::fromLatin1(pin),"short_development_input");
    const auto document=ParseStrictNativeJsonBytes(spec,restoring ? 64*1024*1024 : 1024*1024);
    const auto request=restoring ? document["request"].toObject() : document;
    const auto raw=restoring ? QByteArray::fromBase64(document["archive_base64"].toString().toLatin1())
                             : Read(Input("arbor.json"),32*1024*1024);
    Require(Sha(raw)=="7f130453f402fe782ab06ab3a32e45366ec3dbcf92faf3911ef8e555355fb161",
            "short_development_input");
    const auto row=request["input"].toObject();
    const auto ticks=row["expected_source_ticks"].toArray();
    CommonPacket(row);
    QJsonObject stimulus;
    QString stimulusHash;
    if(external){
        const auto bytes=Read(Input("stimulus.json"),4096);
        stimulusHash=Sha(bytes);
        Require(stimulusHash==QString::fromLatin1(qgetenv("TIMELEARNER_STEM_PACKET_SHA256")),
                "stem_packet_digest");
        stimulus=ParseStrictNativeJsonBytes(bytes,4096);
        CommonPacket(stimulus);
    }
    const auto delays=request["delays"].toArray();
    const auto gain=request["gain"].toDouble();
    const auto turnOn=request["turn_on"].toDouble();
    const auto threshold=request["threshold"].toDouble();
    const bool direct=request["source"].toString()=="stem";
    const bool initial=threshold==1. && delays==QJsonArray{40,40,40,40};
    if(reference || external){
        Require(direct && request.contains("center") && !initial &&
                (!reference || threshold==1.),"stem_packet_scope");
    }
    if(direct && request.contains("center")){
        // Pin one development centre in the SHA-256-pinned request. The silent
        // recording and saved model must use that centre. After the update
        // shift one internal onset, or explicitly translate the internal pair.
        const auto center=request["center"].toArray();
        const bool joint=request.contains("joint_shift");
        const int shift=request["joint_shift"].toInt(0);
        if(joint){
            Require(!initial && !snapshot && (shift==-1 || shift==1),
                    "stem_development_joint");
        }
        Require(request.size()==(joint ? 9 : 8) && center.size()==4 && ticks.size()==4 &&
                center[0].toInt()==20 && center[3].toInt()==520 &&
                ticks[0]==center[0] && ticks[3]==center[3] && delays.size()==4,
                "stem_development_center");
        int distance=0;
        for(int i=1;i<4;++i){
            const int a=center[i].toInt(-1),b=ticks[i].toInt(-1);
            Require(a>=20 && a<=520 && b>=20 && b<=520 &&
                    a-center[i-1].toInt()>=40 && b-ticks[i-1].toInt()>=40,
                    "stem_development_packet");
            if(joint && i<3){
                Require(b-a==shift,"stem_development_joint");
            }
            distance+=std::abs(a-b);
        }
        Require(joint || distance<=(initial ? 0 : 1),"stem_development_neighbour");
        if(!initial){
            const bool silent=(external || reference) && threshold==1.;
            Require(threshold>0. && (threshold<1. || silent) && delays[3].toInt()==40,
                    "stem_development_threshold");
            for(int i=0;i<3;++i){
                const int delay=delays[i].toInt(-1);
                Require(delay>delays[i+1].toInt(-1) && delay<=12000,
                        "stem_development_delay");
            }
        }
    }else if(direct){
        Require(request.size()==7 &&
                (ticks==QJsonArray{20,92,253,520} || (!initial && ticks==QJsonArray{20,93,253,520})) &&
                (initial || (threshold>0. && threshold<1. && delays==QJsonArray{540,458,306,40})),
                "stem_development_scope");
    }else{
        Require(!request.contains("source") && request.size()==6 &&
                (ticks==QJsonArray{20,85,235,520} || ticks==QJsonArray{20,84,235,520}) &&
                delays==QJsonArray{540,457,321,40} && threshold>0. && threshold<1.,
                "short_development_scope");
    }
    Require(request["preflight"].isBool() && gain>=1.6 && gain<=2.4 && turnOn>=.016 && turnOn<=.024,
            "short_development_settings_range");
    const auto archive=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    const auto marker=model->OperationFailureSequence();
    arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
    Require(arbor.receivers.size()==1 && arbor.receivers.front().paths.size()==4,
            "short_development_receiver");
    auto& receiver=arbor.receivers.front();
    auto zone=receiver.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
    auto stem=arbor.tree->GetComponentL<NAxoneSegment>("Stem.Segment1",true);
    auto source=arbor.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
    Require(bool(zone) && bool(source) && bool(stem) && bool(stem->LTZone) && bool(stem->Soma) &&
            zone->Threshold.GetData()==1. && stem->Soma->FeedbackGain.GetData()==2. &&
            stem->LTZone->Threshold.GetData()==.02,"short_development_rest");
    stem->Soma->FeedbackGain=gain;
    stem->LTZone->Threshold=turnOn;
    zone->Threshold=threshold;
    struct Line {
        UEPtr<NAxoneSegment> first;
        UEPtr<NAxoneDelay> delay1,delay2;
        UEPtr<NPulseSynapseCommon> contact;
        UEPtr<NPulseMembrane> soma;
    };
    std::vector<Line> lines;
    auto requireInput=[](auto target,auto sender){
        std::vector<UCItem> registered;
        target->GetCItem("Input",registered);
        Require(registered.size()==1 && registered.front().Item==sender.Get() &&
                registered.front().Name=="Output" && target->GetNumActiveInputs("Input")==1 &&
                target->Input.GetDataSources().size()==1,"short_development_single_source");
    };
    auto connect=[&](auto target,auto old,auto sender){
        requireInput(target,old);
        const auto dest=target->GetLongName(model.Get());
        Require(model->BreakLink(old->GetLongName(model.Get()),"Output",dest,"Input") &&
                !target->Input.IsConnected() && target->Input.GetDataSources().empty(),
                "short_development_disconnect");
        Require(model->CreateLink(sender->GetLongName(model.Get()),"Output",dest,"Input"),
                "short_development_connect");
        requireInput(target,sender);
    };
    for(const auto& path:receiver.paths){
        auto leaf=dynamic_pointer_cast<NAxoneChainAndDelay>(arbor.tree->GetPortComponent(path.port));
        Require(bool(leaf) && leaf->NumNodes.GetData()==3,"short_development_leaf");
        Line line{leaf->GetComponentL<NAxoneSegment>("Segment1",true),
                  leaf->GetComponentL<NAxoneDelay>("Delay1",true),
                  leaf->GetComponentL<NAxoneDelay>("Delay2",true),
                  receiver.receiver->GetComponentL<NPulseSynapseCommon>(path.membranePath+".ExcSynapse1",true),
                  receiver.receiver->GetComponentL<NPulseMembrane>(path.somaPath,true)};
        auto second=leaf->GetComponentL<NAxoneSegment>("Segment2",true);
        Require(line.first && second && line.delay1 && line.delay2 && line.contact && line.soma,
                "short_development_components");
        const auto count=delays[int(lines.size())].toInt();
        line.delay1->DelayTime=std::nextafter(count/20000.,std::numeric_limits<double>::infinity());
        Require(line.delay1->Build(),"short_development_delay_build");
        if(direct)connect(line.delay1,line.first,stem);
        connect(line.delay2,second,line.delay1);
        connect(line.contact,leaf,line.delay2);
        lines.push_back(line);
    }
    if(snapshot){
        Require(direct && !initial && request["preflight"].toBool() &&
                request["center"].toArray()==ticks,"stem_model_scope");
    }else{
        Packet(arbor,Doubles(row["isi_s"].toArray()));
    }
    Reset(arbor,true);
    auto check=[&](){
        Require(zone->Threshold.GetData()==threshold && stem->Soma->FeedbackGain.GetData()==gain &&
                stem->LTZone->Threshold.GetData()==turnOn,"short_development_settings");
        int index=0;
        for(const auto& line:lines){
            requireInput(line.delay1,direct ? stem : line.first);
            requireInput(line.delay2,line.delay1);
            requireInput(line.contact,line.delay2);
            Require(line.delay1->GetTimeStep()==20000 && line.delay2->GetTimeStep()==20000 &&
                    std::floor(line.delay1->DelayTime.GetData()*20000.)==delays[index++].toInt() &&
                    std::floor(line.delay2->DelayTime.GetData()*20000.)==40.,
                    "short_development_delays");
        }
        NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
    };
    check();
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("ShortBranch");
    if(snapshot){
        const auto identity=NmsdkTools::IdentifyModel(model.Get());
        Require(identity["valid"].toBool(),"stem_model_identity");
        const QJsonObject bundle{
            {"kind","timelearner_stem_development"},{"schema_version",1},
            {"dynamic_checkpoint",false},{"training_attested",false},{"calibration_confirmed",false},
            {"classifier_attested",false},{"archive_base64",QString::fromLatin1(raw.toBase64())},
            {"route",QJsonArray{"Stem.Segment1","Delay1","Delay2","ExcSynapse1"}},
            {"request",request},{"identity",identity}};
        if(restoring){
            // Compare all parameters, child order, caches and links,
            // including the 12 connections made after native import.
            Require(document==bundle,"stem_model_mismatch");
            NmsdkTools::VerifyModelIdentity(document["identity"].toObject(),model.Get());
        }
        check();
        files->Json("model.json",bundle,false);
    }
    auto executed=request;
    if(external)executed["input"]=stimulus;
    if(replay || measurePacket){
        // The entire graph has already matched its frozen identity. There
        // is no second configuration file and no delay or threshold update.
        Packet(arbor,Doubles(executed["input"].toObject()["isi_s"].toArray()));
        Reset(arbor,true);
        check();
        executed["preflight"]=false;
    }
    files->Json("request.json",executed,false);
    const bool preflight=executed["preflight"].toBool();
    if(!preflight){
        auto trace=files->BeginFramed("trace.csv",64ull*1024*1024);
        trace->Append("tick,time,source,stem,first0,d10,d20,soma0,first1,d11,d21,soma1,"
                      "first2,d12,d22,soma2,first3,d13,d23,soma3,mean,potential,lt_output,output\n");
        for(unsigned tick=0;tick<=30000;++tick){
            model->Calculate();
            NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
            std::ostringstream s;
            s.imbue(std::locale::classic());
            s<<std::setprecision(17)<<tick<<','<<environment->GetTime().GetDoubleTime()
             <<','<<Scalar(source->Output.GetData())<<','<<Scalar(stem->Output.GetData());
            for(const auto& line:lines)
                s<<','<<Scalar(line.first->Output.GetData())<<','<<Scalar(line.delay1->Output.GetData())
                 <<','<<Scalar(line.delay2->Output.GetData())<<','<<Scalar(line.soma->SumPotential.GetData());
            s<<','<<zone->GetNeuralPotential()<<','<<zone->Potential.GetData()<<','<<Scalar(zone->Output.GetData())
             <<','<<Scalar(receiver.receiver->Output.GetData())<<'\n';
            trace->Append(QByteArray::fromStdString(s.str()));
            environment->IncreaseModelTimeByStep();
        }
        files->FinishFramed(*trace);
        check();
    }
    QJsonObject study{{"kind","short_branch_development"},{"complete",true},
                             {"archive",Sha(raw)},{"spec",Sha(spec)},{"windows",preflight?0:1},
                             {"training_calls",0},{"calibration_calls",0},{"independent_test",false}};
    if(external){
        study["kind"]="stem_packet_development_v1";
        study["stimulus_sha256"]=stimulusHash;
        study["identity_sha256"]=document["identity"].toObject()["sha256"];
    }
    files->Finish(study);
}

TEST_F(AxoneP8ScientificTrainCal, ReadsOneUnlabelledCommonPacketAfterColdImport){
    if(!std::getenv("TIMELEARNER_COMMON_WINDOW"))GTEST_SKIP()<<"Explicit common packet required";
    auto logger=environment->GetLogger();ASSERT_TRUE(logger);
    struct RestoreMask {
        UEPtr<UExceptionLogger> logger;
        unsigned mask;
        ~RestoreMask(){logger->SetDebugSysEventsMask(mask);}
    } restore{logger.Get(),logger->GetDebugSysEventsMask()};
    logger->SetDebugSysEventsMask(restore.mask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
    const auto request=JsonInput("case.json");
    const auto raw=Read(Input("arbor.json"),32*1024*1024);
    Require(request.size()==5 && request["kind"]==QJsonValue("common_axone_window_v1") &&
            request["archive_sha256"]==Sha(raw),"common_window_declaration");
    const auto archive=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
    Require(arbor.receivers.size()==1 && arbor.receivers.front().paths.size()==4 &&
            Fingerprints(arbor)==request["frozen"].toObject(),"common_graph_mismatch");
    auto zone=arbor.receivers.front().receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
    Require(bool(zone) && request["threshold"].isDouble() && request["threshold"].toDouble()>0. &&
            zone->Threshold.GetData()==request["threshold"].toDouble(),"common_threshold_mismatch");
    const auto row=CommonPacket(request["input"].toObject());
    binding["receiver_targets"]=QJsonArray{row};
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("CommonWindow");
    dense=std::make_unique<DenseWindow>(*files);
    files->Json("case.json",request,false);
    if(std::getenv("TIMELEARNER_DEVELOPMENT_STAGES")){
        const auto ticks=request["input"].toObject()["expected_source_ticks"].toArray();
        Require(Sha(raw)=="7f130453f402fe782ab06ab3a32e45366ec3dbcf92faf3911ef8e555355fb161" &&
                zone->Threshold.GetData()==1. &&
                (ticks==QJsonArray{20,100,270,520} || ticks==QJsonArray{20,85,270,520}),
                "development_stage_scope");
        ObserveDevelopmentStages();
    }else FreshJoint();
    Reset(arbor,true);
    const auto after=Fingerprints(arbor);
    Require(after["tree_sha256"]==request["frozen"].toObject()["tree_sha256"] &&
            after["recipients"]==request["frozen"].toObject()["recipients"] &&
            zone->Threshold.GetData()==request["threshold"].toDouble(),"common_physics_changed");
    files->Finish(QJsonObject{{"kind","common_axone_window_v1"},{"complete",true},
                             {"training_calls",0},{"calibration_calls",0},{"after",after}});
}
TEST_F(AxoneP8ScientificTrainCal, ContinuesCalibrationFromIndependentlyReadTrainingWithoutTrain){
    files=std::make_unique<NmsdkTests::AxoneStudyArtifacts>("P8ScientificCalContinuation");dense=std::make_unique<DenseWindow>(*files);
    QJsonObject summary{{"kind","axone_p8_retained_training_Cal_continuation"},{"schema_version",1},{"complete",false},
        {"scientific_P8_complete",false},{"independent_Test_executed",false},{"Train_reexecuted",false}};
    try{
        summary["reconstruction"]=RestoreRetained();files->Json("case.json",condition,false);
        files->Json("initial-fingerprints.json",Fingerprints(arbor));files->Json("training-report.json",trainingReport);
        Reset(arbor,false);const auto report=Calibrate();Export(report,summary);
    }catch(const std::exception& e){summary["error"]=QString::fromUtf8(e.what());files->Finish(summary);throw;}
}
}
