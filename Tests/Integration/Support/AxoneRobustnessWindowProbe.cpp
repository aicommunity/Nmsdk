// Pure declaration checks only. These fixtures cannot supply actual parent files.
#include "AxoneRobustnessWindowPlan.h"
#include <QDir>
#include <QFile>
#include <QJsonDocument>
#include <iostream>
#ifdef Q_OS_WIN
#include <Windows.h>
#endif

namespace {
using namespace NmsdkTests::AxoneRobustnessPlan;
QJsonArray checks;
unsigned batchesChecked=0;
void Check(const char* name,bool value){Need(value,name);checks.append(name);}
QJsonObject Read(const QDir& root,const QString& path){QFile file(root.filePath(path));Need(file.open(QIODevice::ReadOnly),"probe_input_missing");
    QJsonParseError error;const auto doc=QJsonDocument::fromJson(file.readAll(),&error);
    Need(error.error==QJsonParseError::NoError && doc.isObject(),"probe_invalid_json");return doc.object();}
struct Fixture {
    QJsonObject c,binding,plan,partition,corpus,lock,analysis,archive,study,p6;
    void Validate()const{Runtime(c,binding,plan,partition,corpus,lock,analysis,archive,study,p6);}
};
Fixture Make(const QDir& root,unsigned span,unsigned ordinal=0){
    const QString base="Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/";Fixture f;
    f.plan=Read(root,base+"P7/all-spans-robustness-execution-source-v1/span"+QString::number(span)+"_f20000.json");
    f.partition=Read(root,base+"P7/window-batch-source-v1/span"+QString::number(span)+"_f20000.json");
    f.corpus=Read(root,f.plan["corpus_record"].toObject()["workspace_path"].toString());
    f.p6=Read(root,base+"P6/main-inputs-v1/span"+QString::number(span)+"_f20000.json");
    const auto batch=f.partition["batches"].toArray()[int(ordinal)].toObject();const QString id="metadata_fixture_span"+QString::number(span);
    f.c={{"kind","axone_robustness_window_batch_configuration"},{"schema_version",1},{"runtime_execution_allowed",true},
        {"id",id+"__"+batch["id"].toString()},{"model_id",id},{"batch_id",batch["id"]},
        {"data_root","E:\\Nmsdk-AxoneTimeLearner-Data"},{"plan_record",f.partition["execution_plan_record"]},
        {"corpus_record",f.plan["corpus_record"]},{"group_indices",batch["group_indices"]},{"samples",batch["samples"]},{"root_windows",batch["root_windows"]}};
    f.binding={{"kind","axone_robustness_frozen_parent_binding"},{"schema_version",1},{"source_family","P5"},
        {"model_id",id},{"span_ms",int(span)},{"classifier_accepted_before_test",false}};
    const QJsonObject identity{{"tree_sha256",QString(64,'a')},{"receiver_sha256",QString(64,'b')}};
    f.lock={{"identity",identity},{"threshold",1.},{"training_complete",false},{"calibration_complete",false},
        {"classifier_accepted_before_test",false},{"diagnostic_evaluation",true}};
    f.analysis={{"kind","axone_all_spans_local_m4_evaluation_analysis"},{"analysis_complete",true},{"native_execution_verified",true},
        {"classification_evaluated",true},{"case_id",id},{"training_complete",false},
        {"calibration",QJsonObject{{"confirmed",false},{"threshold",1.}}},{"classifier_accepted_before_test",false},
        {"diagnostic_evaluation",true},{"native_manifest_sha256",QString(64,'d')},
        {"parent_native_manifest_sha256",QString(64,'b')},{"parent_analysis_manifest_sha256",QString(64,'c')}};
    f.study={{"kind","axone_all_spans_local_m4_evaluation_observation"},{"id",id},{"complete",true}};
    f.archive={{"kind","axone_network_archive"},{"training_attested",false},{"dynamic_checkpoint",false},{"physical_identity",identity},
        {"lineage",QJsonObject{{"run_id",id},{"parent_training_manifest_sha256",QString(64,'b')},{"parent_training_analysis_sha256",QString(64,'c')}}}};
    return f;
}
template<class F> void Reject(const char* name,const Fixture& original,F change){
    auto f=original;change(f);bool rejected=false;try{f.Validate();}catch(const std::runtime_error&){rejected=true;}Check(name,rejected);
}
}
int main(int argc,char** argv){
    try{
        Need(argc==2,"metadata_probe_source_root_required");const QDir root(QString::fromLocal8Bit(argv[1]));
        for(unsigned span:{25u,50u,100u,200u,480u}){
            const auto first=Make(root,span);const auto count=first.partition["batches"].toArray().size();
            for(int i=0;i<count;++i){Make(root,span,unsigned(i)).Validate();++batchesChecked;}}
        Check("all_five_spans_every_complete_batch",batchesChecked>5);
        const auto f=Make(root,25);
        QFile sourceCorpus(root.filePath(CorpusPath(f.corpus)));Need(sourceCorpus.open(QIODevice::ReadOnly),"source_corpus_fixture_missing");
        auto sourceRaw=sourceCorpus.readAll();sourceRaw.replace("\r\n","\n");
        ParentCorpus(sourceRaw,f.corpus,f.p6);Check("source_and_native_corpus_have_separate_fingerprints",true);
        const auto formatted=QJsonDocument(f.p6).toJson(QJsonDocument::Compact);Need(formatted!=sourceRaw,"corpus_format_fixture_must_differ");
        ParentCorpus(sourceRaw,f.corpus,QJsonDocument::fromJson(formatted).object());Check("reformatted_native_corpus_preserves_full_inputs",true);
        bool rejected=false;auto changedCorpus=f.p6;changedCorpus["frequency_hz"]=40000;
        try{ParentCorpus(sourceRaw,f.corpus,changedCorpus);}catch(const std::runtime_error&){rejected=true;}Check("full_corpus_change_rejected_even_with_same_patterns",rejected);
        rejected=false;changedCorpus=f.p6;changedCorpus["schema_version"]=true;
        try{ParentCorpus(sourceRaw,f.corpus,changedCorpus);}catch(const std::runtime_error&){rejected=true;}Check("native_boolean_not_equal_to_source_number",rejected);
        rejected=false;try{ParentCorpus(sourceRaw+" ",f.corpus,f.p6);}catch(const std::runtime_error&){rejected=true;}Check("canonical_source_bytes_remain_exact",rejected);
        Reject("unbound_runtime_rejected",f,[](Fixture& x){x.c["runtime_execution_allowed"]=false;});
        Reject("promoted_source_kind_rejected",f,[](Fixture& x){x.c["kind"]="axone_robustness_batch_source_plan";});
        Reject("missing_parent_identity_rejected",f,[](Fixture& x){x.binding.remove("model_id");});
        Reject("different_duration_rejected",f,[](Fixture& x){x.binding["span_ms"]=50;});
        Reject("incomplete_P6_rejected",f,[](Fixture& x){x.analysis["analysis_complete"]=false;});
        Reject("unverified_P6_native_rejected",f,[](Fixture& x){x.analysis["native_execution_verified"]=false;});
        Reject("changed_threshold_rejected",f,[](Fixture& x){x.lock["threshold"]=.5;});
        Reject("negative_training_not_promoted",f,[](Fixture& x){x.binding["classifier_accepted_before_test"]=true;});
        Reject("changed_training_lineage_rejected",f,[](Fixture& x){auto y=x.archive["lineage"].toObject();y["parent_training_manifest_sha256"]=QString(64,'e');x.archive["lineage"]=y;});
        Reject("different_P6_target_rejected",f,[](Fixture& x){auto t=x.p6["target"].toObject();auto a=t["isi_s"].toArray();a[1]=std::nextafter(a[1].toDouble(),1.);t["isi_s"]=a;x.p6["target"]=t;});
        Reject("dropped_group_rejected",f,[](Fixture& x){auto a=x.c["group_indices"].toArray();a.removeLast();x.c["group_indices"]=a;});
        Reject("reordered_group_rejected",f,[](Fixture& x){auto a=x.c["group_indices"].toArray();const QJsonValue first=a.at(0);a[0]=a[1];a[1]=first;x.c["group_indices"]=a;});
        Reject("changed_absolute_clock_rejected",f,[](Fixture& x){auto groups=x.plan["groups"].toArray();auto g=groups[0].toObject();auto w=g["windows"].toArray();auto row=w[0].toObject();row["clock_origin_tick"]=1;w[0]=row;g["windows"]=w;groups[0]=g;x.plan["groups"]=groups;});
        Reject("changed_parent_family_rejected",f,[](Fixture& x){x.binding["source_family"]="P4";});
        Reject("unknown_corpus_pointer_rejected",f,[](Fixture& x){auto groups=x.plan["groups"].toArray();auto g=groups[0].toObject();auto w=g["windows"].toArray();auto row=w[0].toObject();row["source_isi_pointer"]="/unknown/0";w[0]=row;g["windows"]=w;groups[0]=g;x.plan["groups"]=groups;});
        auto main=f;main.binding["source_family"]="P4";main.analysis["kind"]="axone_main_evaluation_analysis";
        main.analysis.remove("training_complete");main.analysis["source_training_complete"]=false;main.study["kind"]="axone_main_evaluation_observation";
        main.Validate();Check("P4_specific_parent_schema_supported",true);
        auto recovered=main;recovered.analysis["training_parent_provenance"]="physical_reconstruction_v1";
        recovered.study["training_parent_provenance"]="physical_reconstruction_v1";
        recovered.analysis["source_training_native_execution_verified"]=true;recovered.study["source_training_native_execution_verified"]=true;
        recovered.lock["training_native_execution_verified"]=true;
        for(const auto& key:{"original_training_native_manifest_sha256","original_training_analysis_manifest_sha256"}){
            recovered.analysis[key]=QString(64,key==QString("original_training_native_manifest_sha256")?'b':'c');
            recovered.study[key]=recovered.analysis[key];}
        recovered.analysis["parent_native_manifest_sha256"]=QString(64,'e');
        recovered.analysis["parent_analysis_manifest_sha256"]=QString(64,'f');
        recovered.Validate();Check("reconstruction_keeps_original_training_lineage",true);
        Reject("reconstruction_cannot_replace_original_train",recovered,[](Fixture& x){x.analysis["original_training_native_manifest_sha256"]=QString(64,'e');});
        Reject("unknown_parent_provenance_rejected",main,[](Fixture& x){x.analysis["training_parent_provenance"]="unknown_v1";});
        Reject("nonstring_parent_provenance_rejected",main,[](Fixture& x){x.analysis["training_parent_provenance"]=7;});
        for(unsigned seed:{4u,5u}){
            auto retained=recovered;const QString id="axone_span200_c25pf_ns_hetero_s0"+QString::number(seed)+"_b2048";
            retained.analysis["case_id"]=id;retained.binding["model_id"]=id;retained.study["id"]=id;retained.c["model_id"]=id;
            retained.c["id"]=id+"__"+retained.c["batch_id"].toString();
            retained.analysis["training_parent_provenance"]="retained_training_payload_v1";
            retained.study["training_parent_provenance"]="retained_training_payload_v1";
            retained.analysis["source_training_native_execution_verified"]=false;retained.study["source_training_native_execution_verified"]=false;
            retained.lock["training_native_execution_verified"]=false;
            retained.analysis["diagnostic_due_to_parent_capture"]=true;retained.study["diagnostic_due_to_parent_capture"]=true;
            retained.analysis["source_training_complete"]=true;retained.lock["training_complete"]=true;retained.lock["calibration_complete"]=true;
            retained.analysis["calibration"]=QJsonObject{{"confirmed",true},{"threshold",1.}};
            const QString native=seed==4?"8064c4f69662ea6f7f5f8e01d1e3752a4ff1b169df1a79733b939303548f204f":"bc0c3bdde5efefa9d9487b0b38180af5832ef958fae9b3e2dfb59ae9e100510b",
                analysis=seed==4?"984d78317c452d18121436834ee94af69cbd7acd1a9554a268f2d750804283a7":"e6be30ec72494747af8d63b2d789b5d33678035cb88de708ff7fddc7cc5c494e";
            retained.analysis["original_training_native_manifest_sha256"]=native;retained.study["original_training_native_manifest_sha256"]=native;
            retained.analysis["original_training_analysis_manifest_sha256"]=analysis;retained.study["original_training_analysis_manifest_sha256"]=analysis;
            auto lineage=retained.archive["lineage"].toObject();lineage["run_id"]=id;lineage["parent_training_manifest_sha256"]=native;
            lineage["parent_training_analysis_sha256"]=analysis;retained.archive["lineage"]=lineage;
            retained.Validate();Check(seed==4?"retained_seed4_remains_diagnostic":"retained_seed5_remains_diagnostic",true);
            Reject("retained_diagnostic_cannot_be_promoted",retained,[](Fixture& x){x.lock["classifier_accepted_before_test"]=true;});
            Reject("retained_capture_must_match_lock",retained,[](Fixture& x){x.lock["training_native_execution_verified"]=true;});
            Reject("retained_capture_reason_required",retained,[](Fixture& x){x.study.remove("diagnostic_due_to_parent_capture");});
            Reject("retained_exact_original_hash_required",retained,[](Fixture& x){x.analysis["original_training_native_manifest_sha256"]=QString(64,'e');x.study["original_training_native_manifest_sha256"]=QString(64,'e');});
        }
        bool nativeRejected=false,analysisRejected=false;
        try{PointerStatus(QJsonObject{{"role","native"},{"complete",true}},true);}catch(const std::runtime_error&){nativeRejected=true;}
        try{PointerStatus(QJsonObject{{"role","analysis"},{"analysis_complete",false}},false);}catch(const std::runtime_error&){analysisRejected=true;}
        Check("uncaptured_native_pointer_rejected",nativeRejected);Check("unfinished_analysis_pointer_rejected",analysisRejected);
        Check("metadata_checks_do_not_supply_runtime_files",!QFile::exists(root.filePath("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/window-batches-v1/index.json")));
        QString loadedQt;
#ifdef Q_OS_WIN
        wchar_t module[32768];const auto n=GetModuleFileNameW(GetModuleHandleW(L"Qt5Core.dll"),module,32768);
        Need(n>0 && n<32768,"metadata_probe_qt_module_not_captured");loadedQt=QString::fromWCharArray(module,int(n));
#endif
        std::cout<<QJsonDocument(QJsonObject{{"kind","axone_robustness_window_metadata_probe"},{"checks",checks},{"loaded_qt_core",loadedQt},
            {"checks_passed",checks.size()},{"actual_source_batches_checked",int(batchesChecked)},
            {"metadata_fixtures_only",true},{"neuron_models_created",0},{"native_window_tests_executed",0}}).toJson(QJsonDocument::Compact).constData()<<'\n';return 0;
    }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}
}
