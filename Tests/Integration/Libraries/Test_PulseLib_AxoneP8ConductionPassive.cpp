#include <gtest/gtest.h>
#include "../Support/ConsoleLikeInit.h"
#include "../Support/AxoneP8ScientificFiles.h"
#include "TimeLearner/AxoneArborLocalSequence.h"
#include "NAxoneSegment.h"
#include "NAxoneDelay.h"
#include <set>

namespace {
using namespace NmsdkTests::P8Scientific;

// Every observation reads an existing public value. No observer component,
// signal link, alias, reset or model-time operation is added by this recorder.
class PassiveConductionWindow {
    struct Site {std::string path;UEPtr<NAxoneCommon> component;UEPtr<NPulseMembrane> soma;};
    NmsdkTests::AxoneStudyArtifacts& files;
    std::vector<Site> sites;
    std::unique_ptr<NmsdkTests::AxoneFramedArtifact> stream;
    unsigned rows=0;
public:
    explicit PassiveConductionWindow(NmsdkTests::AxoneStudyArtifacts& output):files(output){}
    void Open(const AxoneArborBindings& arbor){
        Require(!stream&&arbor.receivers.size()==1,"p8_conduction_single_passive_window");
        const auto topology=QJsonDocument::fromJson(QByteArray::fromStdString(arbor.tree->Topology.GetData())).object();
        const auto sections=topology["sections"].toArray();Require(!sections.isEmpty()&&sections.size()<=16,"p8_conduction_bounded_sections");
        std::set<std::string> seen;QJsonArray roster;
        const auto add=[&](const std::string& path,bool membrane){
            Require(seen.insert(path).second,"p8_conduction_unique_observation_site");
            auto component=arbor.tree->GetComponentL<NAxoneCommon>(path,true);
            Require(bool(component)&&component->IsInit()&&component->IsReady(),"p8_conduction_existing_ready_site");
            UEPtr<NPulseMembrane> soma;
            if(membrane){Require(bool(dynamic_pointer_cast<NAxoneSegment>(component)),"p8_conduction_regenerative_site");
                soma=component->GetComponentL<NPulseMembrane>("Soma",true);Require(bool(soma),"p8_conduction_existing_membrane");}
            else Require(bool(dynamic_pointer_cast<NAxoneDelay>(component)),"p8_conduction_delay_site");
            sites.push_back({path,component,soma});
            roster.append(QJsonObject{{"path",QString::fromStdString(path)},
                {"class_name",QString::fromStdString(component->GetCompClassName())},{"membrane_recorded",membrane}});
        };
        for(const auto& raw:sections){const auto section=raw.toObject();const auto id=section["id"].toString().toStdString();
            const int count=section["segments"].toInt();Require(!id.empty()&&count>0&&count<=16,"p8_conduction_section_identity_and_size");
            const auto carrier=section["carrier"].toString();
            Require(carrier=="NAxoneChain"||carrier=="NAxoneChainAndDelay","p8_conduction_supported_carrier");
            for(int n=1;n<=count;++n){add(id+".Segment"+std::to_string(n),true);
                if(carrier=="NAxoneChainAndDelay"&&n<count)add(id+".Delay"+std::to_string(n),false);}
        }
        Require(!sites.empty()&&sites.size()<=128,"p8_conduction_bounded_complete_site_roster");
        files.Json("passive-sites.json",QJsonObject{{"topology",topology},{"sites",roster},
            {"observer_links_created",false},{"values_are_post_calculation_reads",true},{"potential_units","arbitrary_model_units"}},false);
        stream=files.BeginFramed("intermediate0.csv",64ull*1024*1024);
        std::ostringstream header;header<<"tick,time,source";
        for(const auto& site:sites){header<<','<<site.path<<"_input,"<<site.path<<"_output";
            if(site.soma)header<<','<<site.path<<"_soma_sum_potential";}
        header<<'\n';stream->Append(QByteArray::fromStdString(header.str()));
    }
    void Sample(const AxoneLocalSample& sample){
        Require(stream&&sample.physical.tick==rows++,"p8_conduction_ordered_passive_sample");
        std::ostringstream row;row.imbue(std::locale::classic());row<<std::setprecision(17)
            <<sample.physical.tick<<','<<sample.physical.time<<','<<sample.physical.source;
        for(const auto& site:sites){row<<','<<Scalar(site.component->Input.GetData())<<','<<Scalar(site.component->Output.GetData());
            if(site.soma)row<<','<<Scalar(site.soma->SumPotential.GetData());}
        row<<'\n';stream->Append(QByteArray::fromStdString(row.str()));
    }
    QJsonObject Close(){Require(stream&&rows==30001,"p8_conduction_all_passive_ticks");
        auto record=files.FinishFramed(*stream);stream.reset();return record;}
};

class AxoneP8ConductionPassive:public ::testing::Test {
protected:
    UEPtr<UEnvironment> environment;UEPtr<UNet> model;AxoneArborBindings arbor;ULongTime originalTime=0;
    void SetUp()override{const auto& core=NmsdkTests::InitEngineForPulseLibTests();environment=core.environment;
        Require(bool(environment),"p8_conduction_engine");originalTime=environment->GetTime().GetTime();
        environment->DestroyModel();environment->SetUseIndTimeStepFlag(false);
        Require(environment->CreateModel("NModel"),"p8_conduction_fresh_owner");
        model=dynamic_pointer_cast<UNet>(environment->GetModel());Require(bool(model),"p8_conduction_network");
        model->SetGlobalTimeStep(20000);environment->GetTime().SetTime(0);}
    void TearDown()override{arbor={};model=0;if(environment){environment->DestroyModel();environment->GetTime().SetTime(originalTime);}}
};

TEST_F(AxoneP8ConductionPassive, CapturesFirstReferenceWithPassiveIntermediateSites){
    NmsdkTests::AxoneStudyArtifacts files("P8ConductionPassiveDiagnostic");
    DenseWindow dense(files);PassiveConductionWindow passive(files);
    QJsonObject summary{{"kind","axone_p8_conduction_passive_diagnostic"},{"schema_version",1},{"complete",false},
        {"models_executed",true},{"full_Train_executed",false},{"Cal_executed",false},{"Test_executed",false},
        {"local_plasticity_presentations",0},{"causal_localization_attested",false},{"baseline_numerical_equivalence_attested",false},
        {"source_packet_rewritten",false},{"original_scientific_claim_reused",false},{"scientific_P8_complete",false}};
    try{
        const auto control=JsonInput("P8_conduction_diagnostic_control"),condition=JsonInput("P8_private_train_cal_case");
        Require(control["kind"]==QJsonValue("axone_p8_conduction_D1_admission")&&control["schema_version"]==QJsonValue(1)&&
            control["control_id"]==QJsonValue("D1")&&control["runtime_execution_admitted"]==QJsonValue(true)&&
            control["original_case_id"]==condition["id"]&&control["full_training_allowed"]==QJsonValue(false),"p8_conduction_explicit_D1_only");
        const auto binding=condition["training_binding"].toObject();const auto targets=binding["receiver_targets"].toArray();
        Require(condition["kind"]==QJsonValue("axone_p8_private_train_cal_case")&&targets.size()==1&&
            condition["schedule"]==QJsonValue("complete_sessions")&&binding["method"].toString().startsWith("teacher_"),"p8_conduction_original_single_teacher_scope");
        const auto reference=Read(Input("P8_receiver_reference"),128*1024*1024);
        const auto parameters=binding["physical_and_algorithm_parameters"].toObject();
        Require(Sha(reference)==parameters["receiver_reference"].toObject()["archive_sha256"].toString(),"p8_conduction_original_receiver_bytes");
        arbor=ConstructPrivateArbor(*model,binding,ParseStrictNativeJsonBytes(reference,128*1024*1024),"P8Scientific");
        const auto target=targets[0].toObject(),row=target["original_row"].toObject();
        AxoneArborLocalSequenceItem item;item.controller.receiverId=arbor.receivers[0].id;
        item.controller.controllerName="P8Trainer_"+item.controller.receiverId;item.controller.controllerVersion=3;
        item.controller.maximumPresentations=128;item.controller.maximumInternodeDelay=.6;
        auto& training=item.training;auto& protocol=training.protocol;
        protocol.schemaVersion=3;protocol.routing=ProbeRouting::AxoneFullBurst;protocol.revision="P8_private_M4_scientific_v1";
        protocol.sampleId=target["target_sample_id"].toString().toStdString();protocol.originStimulusId="pulse0";
        protocol.patternHash=NmsdkTools::CanonicalModelDataSha256(row["isi_s"]).toStdString();protocol.maximumSampleGap=1./20000;
        auto generator=arbor.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Require(bool(generator),"p8_conduction_original_generator");
        protocol.stimulusProfile=StimulusProfile{generator->GetCompClassName(),1.,.001,20000.,0.,false,false};
        for(unsigned n=0;n<4;++n){const auto stimulus="pulse"+std::to_string(n);
            protocol.inputs.push_back({"axon_"+arbor.receivers[0].paths[n].port,stimulus});protocol.stimulusIds.push_back(stimulus);}
        protocol.waveAssignment=WaveAssignmentPolicy::OrderedWholeBurst;protocol.peakSelection=PeakSelectionPolicy::AssignedBurstWave;
        training.sourceIsi=Doubles(row["isi_s"].toArray());training.endTick=30000;training.maximumPresentations=128;
        training.learningPresentations=120;training.maximumDelayTicks=12000;training.plasticityEnabled=target["plasticity_enabled"].toBool();
        training.feedbackMode=AxoneLocalFeedbackMode::PhysicalTeacher;training.teacherFirstIsi=target["teacher_first_isi_s"].toDouble();
        training.tolerances={0.,.01,.0001};const auto rule=parameters["rule"].toObject();
        training.rules.assign(4,AxoneLocalTimingParameters{rule["trace_time_constant_s"].toDouble(),rule["learning_rate_s"].toDouble(),
            rule["desired_lead_s"].toDouble(),rule["declared_feedback_latency_s"].toDouble()});
        training.onSample=[&](const AxoneLocalSample& sample){dense.Local(sample);passive.Sample(sample);};
        item.feedbackDelaySeconds.assign(4,.002);item.auxiliaryPrefix="P8Feedback_"+arbor.receivers[0].id;
        const auto initial=Fingerprints(arbor);files.Json("case.json",condition,false);files.Json("diagnostic-control.json",control,false);
        files.Json("initial-fingerprints.json",initial);
        AxoneArborLocalSequence sequence("P8_scientific_local",arbor,{item});
        Packet(arbor,training.sourceIsi);Reset(arbor,true);sequence.StartNextReceiver();const auto presentation=sequence.Next();
        Require(bool(presentation)&&presentation->presentation.purpose=="CapturingReferences"&&presentation->presentation.inputIndex==0,
            "p8_conduction_first_reference_only");
        dense.Open(arbor,"train0",true);passive.Open(arbor);Reset(arbor,true);sequence.Begin();
        const auto marker=model->OperationFailureSequence();
        for(unsigned tick=0;tick<=30000;++tick){model->Calculate();NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);environment->IncreaseModelTimeByStep();}
        const auto result=sequence.Finish();auto record=TrainJson(result);
        record["receiver_id"]=QString::fromStdString(presentation->receiverId);record["purpose"]=QString::fromStdString(presentation->presentation.purpose);
        record["input_index"]=int(presentation->presentation.inputIndex);record["traces"]=dense.Close();
        files.Json("train0.json",record);files.Json("intermediate-trace.json",QJsonObject{{"dense",passive.Close()},{"samples",30001}});
        Require(result.captureComplete,"p8_conduction_complete_reference_capture");
        files.Json("session-before-stop.json",sequence.Report());sequence.Stop("D1_first_reference_window_complete");
        Require(!sequence.RecoveryRequired()&&Fingerprints(arbor)==initial,"p8_conduction_cleanup_without_physical_edit");
        files.Json("session-after-stop.json",sequence.Report());
        summary["complete"]=true;summary["first_reference_window_executed"]=true;
        summary["capture_complete"]=result.captureComplete;summary["packet_preserved"]=result.packetPreserved;
        summary["original_case_id"]=condition["id"];summary["local_plasticity_presentations"]=0;
        files.Finish(summary);
    }catch(const std::exception& error){summary["reason"]=QString::fromLocal8Bit(error.what());files.Finish(summary);FAIL()<<error.what();}
}
}
