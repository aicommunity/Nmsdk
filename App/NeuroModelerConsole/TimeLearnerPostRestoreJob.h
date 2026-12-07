#pragma once
#include "TimeLearnerJobSupport.h"
#include "TimeLearnerProbeEvidenceWriter.h"
#include "TimeLearner/NativePhysicalModelData.h"
#include "TimeLearner/NativeMatchedOmissionGroup.h"
#include "TimeLearner/NativeDeclaredWindowBasinAssignment.h"
#include "TimeLearner/MatchedOmissionEvidenceJson.h"
#include "TimeLearner/CandidateWindowTrainingDeclarations.h"
#include "TimeLearner/CompositeTrainingDeclarations.h"
#include "TimeLearner/NativeCalculationPolicy.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include <chrono>

namespace NmsdkWorker::PostRestore {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
inline QJsonArray Strings(const std::vector<std::string>& values)
{QJsonArray out;for(const auto& v:values)out.append(QString::fromStdString(v));return out;}
inline QJsonObject Maximum(const ResponseMaximum& m)
{return {{"first_sample",double(m.firstSample)},{"last_sample",double(m.lastSample)},
    {"amplitude",m.amplitude},{"raw_potential",m.rawPotential},{"time",m.time},{"plateau_end",m.plateauEnd}};}
inline QJsonObject Geometry(const DeclaredWindowBasinResult& g)
{
    QJsonArray candidates;
    for(const auto& c:g.candidates) {
        QJsonArray controls,necessary;for(const auto p:c.controls)controls.append(BasinControlPresenceName(p));
        for(const auto i:c.necessaryInputs)necessary.append(double(i));
        const auto anchor=[](const BasinAnchor& a){return QJsonObject{{"first_sample",double(a.firstSample)},
            {"last_sample",double(a.lastSample)},{"record_edge",a.recordEdge}};};
        candidates.append(QJsonObject{{"maximum",Maximum(c.maximum)},{"left",anchor(c.left)},{"right",anchor(c.right)},
            {"status",BasinCandidateStatusName(c.status)},{"controls",controls},{"necessary_inputs",necessary},{"reasons",Strings(c.reasons)}});
    }
    return {{"validity",DeclaredWindowBasinValidityName(g.validity)},{"reasons",Strings(g.reasons)},{"candidates",candidates},
        {"selected_candidate",g.selectedCandidate?QJsonValue(double(*g.selectedCandidate)):QJsonValue(QJsonValue::Null)},
        {"measured_maximum",g.measuredMaximum?QJsonValue(Maximum(*g.measuredMaximum)):QJsonValue(QJsonValue::Null)}};
}
inline QJsonObject Selection(const NativeDeclaredWindowBasinResult& s)
{
    const char* status=s.status==NativeDeclaredWindowBasinStatus::Completed?"completed":
        s.status==NativeDeclaredWindowBasinStatus::CausalityRejected?"causality_rejected":"rejected";
    return {{"status",status},{"reasons",Strings(s.reasons)},
        {"actual_assigned_onset",s.actualAssignedOnset?QJsonValue(*s.actualAssignedOnset):QJsonValue(QJsonValue::Null)},
        {"geometry",s.geometry?QJsonValue(Geometry(*s.geometry)):QJsonValue(QJsonValue::Null)}};
}
inline int Execute(const QJsonObject& job,const QString& output)
{
    Keys(job,{"kind","schema_version","implementation_id","source_model_data","run_id","passes",
        "restoration_pair","maximum_model_ticks","maximum_wall_seconds","sha256"});
    Require(job["kind"]==QJsonValue("timelearner_native_postrestore_probe_job") && job["schema_version"]==QJsonValue(1) &&
        Signed(job)==job,"postrestore_job_schema_or_digest");
    const auto source=Object(job["source_model_data"]);const auto implementation=Text(job["implementation_id"]),run=Text(job["run_id"]);
    const auto passes=Count(job["passes"],1,2);Require(job["restoration_pair"].isBool(),"postrestore_pair_type");
    const bool pair=job["restoration_pair"].toBool();
    Require((passes==1 && !pair) || (passes==2 && pair),"postrestore_finite_study_schedule");
    const auto maximumTicks=Count(job["maximum_model_ticks"],1,1000000000);
    const double maximumWall=Number(job["maximum_wall_seconds"]);Require(maximumWall>0. && maximumWall<=21600.,"postrestore_wall_budget");
    const auto config=DecodeConfiguredNativeTraining(Object(source["configuration"]));
    const auto n=config.model.inputs.size();Require(n==4 && config.composite,"postrestore_requires_four_input_composite_source");
    const auto boundary=Object(source["source_boundary"]);
    Require((source["schema_version"]==QJsonValue(1) || source["schema_version"]==QJsonValue(4)) &&
        (boundary["kind"]==QJsonValue("timelearner_stopped_state") || boundary["kind"]==QJsonValue("timelearner_completed_state") ||
         boundary["kind"]==QJsonValue("timelearner_closed_physical_snapshot")),"postrestore_requires_actual_solo_boundary");
    const auto plan=MakeConfiguredNativeTrainingPlan(config);const auto& protocol=plan.protocol;
    Require(protocol.schemaVersion==4 || protocol.schemaVersion==5,"postrestore_requires_declared_basin_protocol");
    std::vector<CandidateWindowBasinSpecification> methods(n);
    for(std::size_t i=0;i<n;++i) {
        auto& m=methods[i];m.inputId=protocol.inputs[i].id;m.assignedInput=i;m.channel=config.model.branch?0:i;
        if(protocol.schemaVersion==5) {
            const auto& policy=protocol.candidateWindowMeasurement->candidateWindowPolicy;
            Require(IsDeclaredCandidateWindowEnvelope(policy) && HasOnlyDeclaredCandidateWindowBounds(policy.inputs.at(i)),
                "postrestore_requires_predeclared_native_frame_envelope");
            const auto& p=policy.inputs[i];Require(p.hardFirstFrame<p.hardLastFrame &&
                p.hardLastFrame<config.maximumSamples && p.hardLastFrame-p.hardFirstFrame+1<=p.maximumWindowFrames,
                "postrestore_declared_frame_budget");
            m.coordinateMode=CandidateWindowCoordinateMode::CandidateFrame;m.candidateFrame=CandidateFrameWindow{p.hardFirstFrame,p.hardLastFrame};
        } else m.referenceTime=protocol.compositeMeasurement->inputWindows.at(i);
    }
    const auto contextPolicy=protocol.schemaVersion==5?protocol.candidateWindowMeasurement->contextPolicy:protocol.compositeMeasurement->contextPolicy;
    const auto geometryPolicy=protocol.schemaVersion==5?protocol.candidateWindowMeasurement->geometryPolicy:protocol.compositeMeasurement->geometryPolicy;
    return WithFreshModel(config.model.frequencyHz,[&](auto storage,auto environment,auto model) {
        const auto physical=PrepareNativePhysicalModelData(source,storage,environment,implementation);
        auto owner=dynamic_pointer_cast<UNet>(model);Require(bool(owner),"postrestore_model_not_a_net");
        for(const auto& node:{UEPtr<UContainer>(physical->dataset),UEPtr<UContainer>(physical->neuron)}) {
            UEPtr<UContainer> child=node;Require(!child->GetOwner() && owner->AddComponent(child)!=ForbiddenId,"postrestore_attachment_failed");
        }
        auto neuron=physical->neuron;auto dataset=physical->dataset;
        Require(owner->GetComponent("Neuron",true).Get()==neuron.Get() && owner->GetComponent("DatasetMatrix",true).Get()==dataset.Get(),
            "postrestore_physical_names_changed");
        model->Init();model->Reset();
        RequireNativeCalculationSchedule(*owner);
        auto generator=dataset->template GetComponentL<NPulseGeneratorTransit>("Generator1",true);Require(bool(generator),"postrestore_source_missing");
        const NmsdkTools::ModelBoundarySources ports{{&generator->Output,"burst"}};
        const auto initial=NmsdkTools::IdentifyModel(neuron,ports);Require(initial["valid"]==QJsonValue(true) &&
            initial["sha256"]==source["model_revision"],"postrestore_import_changed_graph");
        Require(AssessNativeIntegration(neuron,config.stimulusProfile.amplitude).valid,"postrestore_unsafe_integration");
        Require(QDir().mkdir(output),"job_output_exists_or_parent_missing");QJsonArray artifacts,groups,restorations;
        artifacts.append(Write(output,"job.json",job));artifacts.append(Write(output,"initial-identity.json",initial));
        NativeProbeExecutor executor;NmsdkTools::ModelRevisionObserver observer;
        EvidenceWriter raw(output,config.model.branch?1:n);std::size_t closedPackets=0;
        const auto revision=[&](bool full){const auto value=observer.Read(neuron,ports,full);Require(!value.isEmpty(),"postrestore_invalid_graph");return value.toStdString();};
        const auto bindings=[&](int active) {
            NativeProbeBindings b;b.owner=owner.Get();b.neuron=neuron;b.dataset=dataset;b.inputCount=int(n);b.branch=config.model.branch;
            for(std::size_t i=0;i<(b.branch?1:n);++i)b.somas.push_back(neuron->template GetComponentL<NPulseMembrane>("Soma"+std::to_string(i+1),true));
            if(b.branch) {
                Require(active>=0 && std::size_t(active)<physical->parameters.size(),"postrestore_branch_active_input");
                const int attachment=physical->parameters[active].length;const auto path="Dendrite1_"+std::to_string(attachment);
                const auto membrane=neuron->template GetComponentL<NPulseMembrane>(path,true);Require(bool(membrane),"postrestore_branch_bank_missing");
                for(int k=1;k<=membrane->NumExcitatorySynapses.GetData();++k) {
                    auto synapse=neuron->template GetComponentL<NPulseSynapseCommon>(path+".ExcSynapse"+std::to_string(k),true);
                    Require(bool(synapse),"postrestore_branch_bank_member_missing");b.soloSynapses.push_back(synapse.Get());
                }
                for(const auto& rule:config.model.editPolicy.inhibition)if(rule.inputIndex==std::size_t(active)) {
                    auto synapse=neuron->template GetComponentL<NPulseSynapseCommon>("Dendrite1_"+std::to_string(attachment+rule.offset)+".InhSynapse1",true);
                    Require(bool(synapse),"postrestore_branch_inhibition_missing");b.soloSynapses.push_back(synapse.Get());
                }
            }
            return b;
        };
        std::vector<std::pair<std::string,std::size_t>> schedule;
        if(pair)schedule.emplace_back("restore_before",n-1);
        for(std::size_t pass=0;pass<passes;++pass)for(std::size_t i=0;i<n;++i)schedule.emplace_back("pass"+std::to_string(pass+1),i);
        if(pair)schedule.emplace_back("restore_after",n-1);
        std::size_t ticks=0,probes=0;const auto start=std::chrono::steady_clock::now();
        const auto wall=[&](){return std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();};
        try {for(std::size_t serial=0;serial<schedule.size();++serial) {
            const auto& [phase,input]=schedule[serial];const auto id=run+"/group/"+std::to_string(serial+1);
            NativeMatchedOmissionGroup group;auto request=plan.probe;
            request.activeInput=int(input);request.inputId=protocol.inputs[input].id;request.baseModelRevision=physical->modelRevision;
            request.protocolRevision=protocol.revision;request.modelEpoch=0;request.specification.runId=run;
            request.readModelRevision=[&](){return revision(false);};request.readFullModelRevision=[&](){return revision(true);};
            const auto rawBase=raw.NativeTrials();
            request.onPrepared=[&](const auto& p,const auto& s){raw.Prepared(p,s);};
            request.onSample=[&](const auto& sample){raw.Sample(sample);};
            NativeMatchedOmissionPlan groupPlan;groupPlan.fullBurst=request;groupPlan.policy=contextPolicy;groupPlan.groupId=id;
            groupPlan.channel=config.model.branch?0:input;groupPlan.maximumModelSeconds=config.composite->maximumGroupModelSeconds;
            groupPlan.maximumWallSeconds=std::min(config.composite->maximumGroupWallSeconds,maximumWall-wall());
            for(const auto& soma:bindings(int(input)).somas){Require(bool(soma),"postrestore_soma_missing");groupPlan.physicalChannelPaths.push_back(soma->GetLongName(owner.Get()));}
            group.Start(groupPlan,bindings(int(input)),environment->GetTime().GetDoubleTime(),wall());
            NativeMatchedOmissionAdapter adapter;adapter.queue=[&](auto r){++probes;executor.Queue(std::move(r));};
            adapter.probeState=[&](){return executor.Status();};adapter.takeResult=[&](){return executor.TakeResult();};
            adapter.cancel=[&](const auto& reason){executor.Cancel(reason);};adapter.readModelRevision=[&](){return revision(false);};
            adapter.requested=[&](){return wall()<maximumWall && !QFileInfo::exists(QDir(output).filePath("cancel.request"));};
            adapter.onRetainedPacket=[&](const NativeProbeResult& packet){raw.Observation(packet);++closedPackets;};
            adapter.onNativeResult=[&](const NativeProbeResult& packet) {
                const auto actual=NmsdkTools::IdentifyModel(neuron,ports);Require(actual==initial,"postrestore_full_input_graph_not_restored");
                restorations.append(QJsonObject{{"trial_id",QString::fromStdString(packet.requestedSpecification->trialId)},
                    {"model_revision",actual["sha256"]},{"full_nodes_and_bindings_equal",true}});
            };
            while(group.State()==NativeMatchedOmissionState::Running) {
                Require(ticks<maximumTicks && wall()<maximumWall,"postrestore_execution_budget_exhausted");
                const double time=environment->GetTime().GetDoubleTime();group.BeforeTick(adapter,time,wall());
                if(group.State()!=NativeMatchedOmissionState::Running)break;
                executor.BeforeChildren(bindings(executor.ActiveInput()),time);model->Calculate();
                executor.AfterChildren(bindings(executor.ActiveInput()),time);group.AfterTick(adapter,time,wall());
                environment->IncreaseModelTimeByStep();++ticks;
            }
            Require(group.State()==NativeMatchedOmissionState::Completed,"postrestore_incomplete_native_group");
            const auto& result=group.Result();Require(result.packets.size()==n+2,"postrestore_native_group_inventory");
            std::vector<const MatchedOmissionTrace*> traces{&result.witness.fullBefore};
            for(const auto& t:result.witness.omitEachInput)traces.push_back(&t);traces.push_back(&result.witness.fullAfter);
            MatchedOmissionPrimary primary;std::vector<QString> paths;
            for(std::size_t k=0;k<traces.size();++k) {
                const auto ordinal=QString::number(qulonglong(rawBase+k+1));
                const auto path="post_trial_"+ordinal+".csv";
                auto bytes=EncodeMatchedOmissionPrimaryTrace(*traces[k],result.packets[k]);
                QFile streamed(QDir(output).filePath("raw-trial-"+ordinal+".csv"));
                Require(streamed.open(QIODevice::ReadOnly) && streamed.readAll()==bytes,"postrestore_streamed_primary_changed");
                paths.push_back(path);primary.emplace(path,std::move(bytes));
            }
            const auto evidence=EncodeMatchedOmissionEvidence(result,paths,primary);
            auto method=methods[input];method.groupId=id;
            const auto selected=SelectNativeDeclaredWindowBasinMaximum(method,geometryPolicy,result);
            const auto name="group-"+QString::number(qulonglong(serial+1))+".json";
            artifacts.append(Write(output,name,evidence));
            groups.append(QJsonObject{{"phase",QString::fromStdString(phase)},{"input_index",double(input)},
                {"evidence",name},{"method_specification",EncodeCandidateWindowBasinSpecification(method)},
                {"geometry_policy",EncodeCompositeGeometryPolicy(geometryPolicy)},{"selection",Selection(selected)}});
            Require(NmsdkTools::IdentifyModel(neuron,ports)==initial,"postrestore_group_changed_graph");
        }} catch(const std::exception& error) {
            // Samples are already on disk. Close the active native packet if
            // possible; a failed/partial group can never receive execution.json.
            try {executor.Cancel("postrestore_job_interrupted");if(auto packet=executor.TakeResult()) {
                raw.Observation(*packet);++closedPackets;
            }} catch(...) {}
            try {Write(output,"failure.json",Signed({{"kind","timelearner_postrestore_partial_measurement"},
                {"schema_version",1},{"reason",QString::fromUtf8(error.what())},{"issued_native_probes",double(probes)},
                {"prepared_streams",double(raw.NativeTrials())},{"closed_packets",double(closedPackets)},
                {"retained_sample_rows",double(raw.SampledFrames())},{"model_ticks",double(ticks)},
                {"training_started",false},{"scientific_verdict",QJsonValue(QJsonValue::Null)}}));}catch(...) {}
            throw;
        }
        Require(probes==schedule.size()*(n+2) && restorations.size()==int(probes) && probes<=60,"postrestore_physical_budget_mismatch");
        for(const auto& record:raw.FinalizeWithPrefix("post_trial_"))artifacts.append(record);
        artifacts.append(Write(output,"mask-restorations.json",Signed({{"restorations",restorations}})));
        Write(output,"execution.json",Signed({{"kind","timelearner_native_postrestore_probe_execution"},{"schema_version",2},
            {"execution","completed"},{"job_sha256",job["sha256"]},{"source_model_data_sha256",source["sha256"]},
            {"source_boundary",source["source_boundary"]},{"model_revision",source["model_revision"]},{"groups",groups},
            {"native_probes",double(probes)},{"model_ticks",double(ticks)},{"model_time_end",environment->GetTime().GetDoubleTime()},
            {"training_started",false},{"search_executed",false},{"controller_created",false},{"model_unchanged",true},
            {"training_certificate_eligible",false},{"raw_packets_streamed",true},{"partial_samples_retained_on_failure",true},
            {"scientific_verdict",QJsonValue(QJsonValue::Null)},{"artifacts",artifacts}}));
        return 0;
    });
}
}
