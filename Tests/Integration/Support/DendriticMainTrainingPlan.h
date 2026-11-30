#pragma once
#include "AxoneMainTrainingPlan.h"
#include "TimeLearner/ConfiguredNativeTraining.h"

namespace NmsdkTests {
struct MainCompositeBudget {
    unsigned actualLimit=0,groupWidth=0,groups=0,references=0,search=0,unused=0;
};
inline MainCompositeBudget DendriticBudget(unsigned actual,unsigned inputs=4){
    MainPlanNeed(inputs==4 && (actual==128 || actual==512 || actual==2048),"main_dendritic_budget_domain");
    MainCompositeBudget b;b.actualLimit=actual;b.groupWidth=inputs+2;b.groups=actual/b.groupWidth;
    b.references=inputs;MainPlanNeed(b.groups>=2*inputs,"main_dendritic_no_fresh_final_capacity");
    b.search=b.groups-inputs;b.unused=actual-b.groups*b.groupWidth;return b;
}
struct DendriticMainTrainingPlan {
    std::string id,method;bool branch=false,synapseCount=true;
    unsigned budget=0,maximumLength=0;double capacity=0.,sync=0.,wall=0.;std::size_t primaryBytes=0;
    MainCompositeBudget allocation;std::vector<int> attachments;std::vector<double> isi;
    NMSDK::TimeLearner::NativeModelSpec model;
};
inline DendriticMainTrainingPlan DecodeDendriticMainTrainingPlan(const QJsonObject& c,const QJsonObject& input,const QJsonObject& corpus){
    using namespace NMSDK::TimeLearner;
    MainPlanNeed(c["kind"]==QJsonValue("dendritic_main_training_configuration") && c["runtime_execution_allowed"]==QJsonValue(true),
        "main_dendritic_bound_configuration_required");
    DendriticMainTrainingPlan p;p.id=input["id"].toString().toStdString();p.method=input["method"].toString().toStdString();
    MainPlanNeed((p.method=="classic" || p.method=="branch") && c["id"]==input["id"] &&
        c["paired_input_fingerprint_sha256"]==input["input_fingerprint_sha256"] && c["corpus_record"]==input["corpus_record"],
        "main_dendritic_input_binding");
    p.branch=p.method=="branch";p.capacity=input["receiver_capacity_f"].toDouble();
    MainPlanNeed(p.capacity==1e-9 || p.capacity==25e-12,"main_dendritic_capacity_domain");
    p.maximumLength=p.capacity==1e-9?128:512;
    const auto train=input["training"].toObject();p.budget=MainPlanUnsigned(train["maximum_actual_presentations"],128,2048,"main_dendritic_budget");
    p.allocation=DendriticBudget(p.budget);const auto b=c["composite_budget"].toObject();
    MainPlanNeed(b["physical_packet_limit"].toInt()==int(p.budget) && b["packets_per_group"].toInt()==6 &&
        b["maximum_groups"].toInt()==int(p.allocation.groups) && b["reference_logical_probes"].toInt()==4 &&
        b["search_logical_probes"].toInt()==int(p.allocation.search) && b["unusable_packet_remainder"].toInt()==int(p.allocation.unused),
        "main_dendritic_scalar_budget_is_not_composite_budget");
    const auto e=c["effective_training_contract"].toObject();
    MainPlanNeed(e["supersedes_unexecuted_v1_training_flags"]==QJsonValue(true) && e["only_target_presented"]==QJsonValue(false) &&
        e["target_and_declared_omit_one_only"]==QJsonValue(true) && e["cal_or_test_used_for_training"]==QJsonValue(false) &&
        e["all_banks_receive_each_training_packet"]==QJsonValue(!p.branch) &&
        e["reference_window_policy"]==QJsonValue("source_onset_minus_1ms_plus_60ms") &&
        e["candidate_window_policy"]==QJsonValue("declared-native-envelope-window-v2") &&
        e["amplitude_target_policy"]==QJsonValue("fresh_initial_composite_reference") &&
        e["input_traversal"]==QJsonValue("sequential") && e["invalid_window_policy"]==QJsonValue("advance_rejected_candidate_window") &&
        e["pure_carrier_contrast_eligible"]==QJsonValue(false),"main_dendritic_intervention_contract");
    const auto source=input["source"].toObject();
    MainPlanNeed(input["frequency_hz"].toInt()==20000 && input["M"].toInt()==4 &&
        source["dataset_class"]==QJsonValue("NDatasetMatrix") && source["generator_class"]==QJsonValue("NPulseGeneratorTransit") &&
        source["amplitude"].toDouble()==1. && source["pulse_width_s"].toDouble()==.001 && source["frequency_deviation"].toDouble()==0.,
        "main_dendritic_ordinary_source_required");
    p.synapseCount=input["normalization"]==QJsonValue("ns");
    MainPlanNeed(p.synapseCount || input["normalization"]==QJsonValue("rs"),"main_dendritic_normalization");
    p.sync=train["synchronization_tolerance_s"].toDouble();
    MainPlanNeed(train["amplitude_absolute_tolerance"].toDouble()==1e-5 && train["amplitude_relative_tolerance"].toDouble()==0. &&
        p.sync==(p.capacity==1e-9?.001223388540446074:.0001),"main_dendritic_tolerances");
    const auto initial=input["initial_state"].toObject();const auto lengths=initial["passive_attachments"].toArray();
    MainPlanNeed(lengths.size()==4 && initial["synapses_per_physical_bank"].toInt()==1 &&
        initial["resistance_ohm"].toDouble()==86e6 && initial["initial_lt_threshold"].toDouble()==1.,"main_dendritic_initial_normalizers");
    auto& m=p.model;m.schemaVersion=2;m.branch=p.branch;m.frequencyHz=20000;m.neuronStructureMode=2;
    m.normalization=p.synapseCount?Normalization::SynapseCount:Normalization::TipResistance;m.editPolicy.normalization=m.normalization;
    m.editPolicy.maximumCableLength=int(p.maximumLength);m.initialThreshold=1.;m.neuronClass="UNBOUND_STORAGE_PROFILE";
    for(int i=0;i<4;++i){const auto n=MainPlanUnsigned(lengths[i],1,p.maximumLength,"main_dendritic_initial_length");
        if(p.branch && i)MainPlanNeed(p.attachments.back()>=int(n),"main_dendritic_branch_order");
        p.attachments.push_back(int(n));m.inputs.push_back(NativeInitialInput{int(n),1,86e6});}
    MainPlanNeed(p.attachments.back()==1,"main_dendritic_fixed_anchor");
    MainPlanNeed(corpus["frequency_hz"].toInt()==20000 && corpus["M"].toInt()==4,"main_dendritic_corpus");
    for(const auto& v:corpus["target"].toObject()["isi_s"].toArray()){const double isi=v.toDouble();
        MainPlanNeed(v.isDouble() && std::isfinite(isi) && isi>0.,"main_dendritic_positive_source_isi");p.isi.push_back(isi);}
    MainPlanNeed(p.isi.size()==4,"main_dendritic_four_source_events");m.initialIsi=p.isi;
    const auto limits=c["execution_limits"].toObject();p.wall=limits["maximum_wall_seconds"].toDouble();
    const auto primary=limits["maximum_retained_primary_bytes"].toDouble();
    MainPlanNeed(std::isfinite(p.wall) && p.wall>0. && std::isfinite(primary) && primary>=1024*1024 && primary<=16.*1024*1024*1024 &&
        primary==std::floor(primary),"main_dendritic_resource_limits_required");p.primaryBytes=std::size_t(primary);return p;
}
}
