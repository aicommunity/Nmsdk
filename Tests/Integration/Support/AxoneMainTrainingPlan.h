#pragma once
#include "TimeLearner/AxoneManagedTraining.h"
#include <QJsonArray>
#include <QJsonObject>
#include <cmath>
#include <stdexcept>
#include <string>
#include <vector>

namespace NmsdkTests {
inline void MainPlanNeed(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
inline unsigned MainPlanUnsigned(const QJsonValue& value,unsigned minimum,unsigned maximum,const char* reason){
    const double number=value.toDouble(-1.);
    MainPlanNeed(value.isDouble() && std::isfinite(number) && number==std::floor(number) &&
        number>=minimum && number<=maximum,reason);return unsigned(number);
}
inline bool MainPlanSha256(const QString& value){
    if(value.size()!=64)return false;for(const QChar c:value)
        if(!((c>='0' && c<='9') || (c>='a' && c<='f')))return false;return true;
}
struct AxoneMainTrainingPlan {
    std::string id;unsigned endTick=30000,maximumPresentations=0,maximumDelayTicks=0;
    NMSDK::TimeLearner::Normalization normalization=NMSDK::TimeLearner::Normalization::SynapseCount;
    int maximumSynapses=0;double minimumResistance=0.,maximumResistance=0.,capacity=0.,syncTolerance=0.;
    std::vector<double> sourceIsi,delaySeconds;std::vector<unsigned> delayTicks;
    QJsonObject target,receiverReference;
};
// Pure admission of declarations. Archive membership and byte hashes are
// checked by the caller before this decoder is used to construct a model.
inline AxoneMainTrainingPlan DecodeAxoneMainTrainingPlan(const std::string& id,const QJsonObject& config,
    const QJsonObject& input,const QJsonObject& corpus){
    using namespace NMSDK::TimeLearner;
    MainPlanNeed(config["kind"]==QJsonValue("axone_main_training_configuration") &&
        config["schema_version"].toInt()==1 && config["runtime_execution_allowed"]==QJsonValue(true),
        "main_training_bound_executable_configuration_required");
    MainPlanNeed(input["kind"]==QJsonValue("axone_main_matrix_input_condition") && input["schema_version"].toInt()==1 &&
        input["method"]==QJsonValue("axone") && input["owner_class"]==QJsonValue("NNeuronAxoneTimeLearner") &&
        input["id"]==QString::fromStdString(id) && config["id"]==input["id"] &&
        MainPlanSha256(input["input_fingerprint_sha256"].toString()) &&
        config["source_input_fingerprint_sha256"]==input["input_fingerprint_sha256"],"main_training_input_identity");
    MainPlanNeed(input["frequency_hz"].toInt()==20000 && input["M"].toInt()==4 &&
        corpus["kind"]==QJsonValue("axone_main_input_corpus") && corpus["frequency_hz"].toInt()==20000 &&
        corpus["M"].toInt()==4 && corpus["nominal_span_ms"]==input["nominal_span_ms"],"main_training_source_dimensions");
    MainPlanNeed(config["corpus_record"]==input["corpus_record"] && config["controller_version"].toInt()==2 &&
        config["data_root"]==QJsonValue("E:\\Nmsdk-AxoneTimeLearner-Data") &&
        config["archive_id"]==QJsonValue("7d37d9df-beda-4bdd-9cc2-7068e364f154"),"main_training_bound_context");
    const auto source=input["source"].toObject();
    MainPlanNeed(source["dataset_class"]==QJsonValue("NDatasetMatrix") &&
        source["generator_class"]==QJsonValue("NPulseGeneratorTransit") && source["amplitude"].toDouble()==1. &&
        source["pulse_width_s"].toDouble()==.001 && source["frequency_deviation"].toDouble(-1.)==0. &&
        source["one_generator_full_packet_to_every_physical_path"]==QJsonValue(true),"main_training_full_packet_source");
    AxoneMainTrainingPlan plan;plan.id=id;plan.target=corpus["target"].toObject();
    const auto isi=plan.target["isi_s"].toArray(),ticks=plan.target["expected_source_ticks"].toArray();
    MainPlanNeed(isi.size()==4 && ticks.size()==4 && plan.target["role"]==QJsonValue("target"),"main_training_four_target_events");
    double total=0.;unsigned priorTick=0;
    for(int i=0;i<4;++i){const double interval=isi[i].toDouble(-1.);const unsigned tick=MainPlanUnsigned(ticks[i],1,12000,"main_training_source_tick");
        MainPlanNeed(isi[i].isDouble() && std::isfinite(interval) && interval>0. && tick>priorTick,"main_training_source_order");
        total+=interval;priorTick=tick;plan.sourceIsi.push_back(interval);}
    MainPlanNeed(total<.6,"main_training_source_duration");
    const auto training=input["training"].toObject(),limits=config["limits"].toObject();
    plan.maximumPresentations=MainPlanUnsigned(training["maximum_actual_presentations"],8,2048,"main_training_budget");
    MainPlanNeed((plan.maximumPresentations==128 || plan.maximumPresentations==512 || plan.maximumPresentations==2048) &&
        QString::fromStdString(id).endsWith("_b"+QString::number(plan.maximumPresentations)),"main_training_declared_budget");
    MainPlanNeed(limits["maximum_presentations"]==training["maximum_actual_presentations"] &&
        training["all_characterization_reference_omit_recovery_and_final_windows_count"]==QJsonValue(true) &&
        training["only_target_presented"]==QJsonValue(true) && training["post_tune"]==QJsonValue(false) &&
        training["inhibition"]==QJsonValue(false) && training["c_trim"]==QJsonValue(false),"main_training_budget_semantics");
    plan.endTick=MainPlanUnsigned(config["end_tick"],30000,30000,"main_training_complete_window");
    plan.maximumDelayTicks=MainPlanUnsigned(limits["maximum_delay_ticks"],12575,12575,"main_training_delay_domain");
    plan.capacity=input["receiver_capacity_f"].toDouble();
    MainPlanNeed(plan.capacity==1e-9 || plan.capacity==25e-12,"main_training_receiver_capacity");
    plan.syncTolerance=plan.capacity==1e-9?.001223388540446074:.0001;
    MainPlanNeed(training["amplitude_absolute_tolerance"].toDouble()==1e-5 &&
        training["amplitude_relative_tolerance"].toDouble(-1.)==0. &&
        training["synchronization_tolerance_s"].toDouble()==plan.syncTolerance,"main_training_measured_tolerances");
    const auto norm=input["normalization"].toString();MainPlanNeed(norm=="ns" || norm=="rs","main_training_normalization");
    plan.normalization=norm=="ns"?Normalization::SynapseCount:Normalization::TipResistance;
    plan.maximumSynapses=norm=="ns"?128:1;plan.minimumResistance=norm=="ns"?86e6:8.6e6;plan.maximumResistance=norm=="ns"?86e6:860e6;
    MainPlanNeed(limits["maximum_synapses"].toInt()==plan.maximumSynapses &&
        limits["minimum_resistance_ohm"].toDouble()==plan.minimumResistance &&
        limits["maximum_resistance_ohm"].toDouble()==plan.maximumResistance,"main_training_amplitude_domain");
    const auto initial=input["initial_state"].toObject(),axon=input["axon_recipe"].toObject();
    MainPlanNeed(initial["synapses_per_physical_bank"].toInt()==1 && initial["resistance_ohm"].toDouble()==86e6 &&
        initial["initial_lt_threshold"].toDouble()==1. && initial["physical_receiving_banks"].toInt()==4 &&
        initial["passive_attachments"]==QJsonValue(QJsonArray{1,1,1,1}),
        "main_training_short_receiver");
    MainPlanNeed(axon["tree_class"]==QJsonValue("NAxoneTreeChain") && axon["stem_class"]==QJsonValue("NAxoneChain") &&
        axon["stem_nodes"].toInt()==1 && axon["private_class"]==QJsonValue("NAxoneChainAndDelay") &&
        axon["private_nodes"].toInt()==3 && axon["private_paths"].toInt()==4 &&
        axon["edited_delay_component"]==QJsonValue("Delay1") && axon["fixed_other_internode_delay_s"].toDouble()==.002 &&
        axon["node_capacity_f"].toDouble()==25e-12 && axon["node_threshold"].toDouble()==.02 &&
        axon["node_threshold_off"].toDouble(-1.)==0. && axon["node_integration"]==QJsonValue(true) &&
        axon["node_stabilizer"]==QJsonValue(true) && axon["node_time_constant_s"].toDouble()==.00144,
        "main_training_axon_profile");
    const auto delayTicks=axon["delay1_ticks"].toArray(),delaySeconds=axon["delay1_seconds"].toArray();
    MainPlanNeed(delayTicks.size()==4 && delaySeconds.size()==4,"main_training_delay_shape");
    for(int i=0;i<4;++i){const unsigned tick=MainPlanUnsigned(delayTicks[i],40,plan.maximumDelayTicks,"main_training_initial_delay_range");
        const double seconds=delaySeconds[i].toDouble(-1.);
        MainPlanNeed(delaySeconds[i].isDouble() && std::isfinite(seconds) && seconds>0. &&
            std::floor(seconds*20000)==tick && std::abs(seconds-double(tick)/20000)<1e-12,"main_training_initial_delay_floor");
        plan.delayTicks.push_back(tick);plan.delaySeconds.push_back(seconds);}
    MainPlanNeed(plan.delayTicks.back()==40,"main_training_anchor_delay_changed");
    plan.receiverReference=config["receiver_reference"].toObject();
    MainPlanNeed(plan.receiverReference["capacity_f"].toDouble()==plan.capacity &&
        plan.receiverReference["synchronization_tolerance_s"].toDouble()==plan.syncTolerance &&
        !plan.receiverReference["neuron_class"].toString().isEmpty(),"main_training_receiver_reference");
    return plan;
}
}
