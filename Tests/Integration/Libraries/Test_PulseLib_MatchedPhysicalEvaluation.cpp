#include <gtest/gtest.h>
#include "TimeLearner/ModelArchive.h"
#include "TimeLearner/NativeRecognitionTrial.h"
#include "TimeLearner/NativeTrainingBindings.h"
#include "TimeLearner/NativeModelBuilder.h"
#include "../Support/ConsoleLikeInit.h"
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <set>

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
void RequireFrozen(bool ok,const std::string& reason){if(!ok)throw std::runtime_error(reason);}
QJsonObject ReadFrozen(const QString& path)
{
    QFile file(path);RequireFrozen(file.open(QIODevice::ReadOnly),"frozen_missing_input:"+path.toStdString());
    QJsonParseError error;const auto value=QJsonDocument::fromJson(file.readAll(),&error);
    RequireFrozen(error.error==QJsonParseError::NoError && value.isObject(),"frozen_invalid_json");return value.object();
}
void WriteFrozen(const QString& base,const QString& name,const QJsonObject& value)
{
    RequireFrozen(QDir().mkpath(base),"frozen_output_directory");QFile file(base+"/"+name);
    RequireFrozen(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"frozen_output_exists");
    const auto bytes=QJsonDocument(value).toJson();RequireFrozen(file.write(bytes)==bytes.size(),"frozen_output_write");
}

void EvaluatePhysicalArchive(const QString& base)
{
    const auto inputs=base+"/../native-inputs/";
    const auto request=ReadFrozen(inputs+"matched-physical-evaluation-input.json");
    RequireFrozen(request["kind"]==QJsonValue("matched_full_physical_archive_evaluation") &&
        request["schema_version"]==QJsonValue(1),"frozen_unknown_request");
    const auto archive=ReadFrozen(inputs+"source-model-archive.json");
    const auto snapshot=ReadFrozen(inputs+"source-dataset-snapshot.json");
    const auto configuration=request["configuration"].toObject(),specification=configuration["model"].toObject();
    const bool branch=specification["branch"].toBool();const auto positions=request["attachment_positions"].toArray();
    const auto target=specification["initial_isi"].toArray();const auto trials=request["trials"].toArray();
    const double threshold=request["threshold"].toDouble(-1.);
    RequireFrozen(specification["frequency_hz"]==QJsonValue(2000) && target.size()==4 && positions.size()==4 &&
        trials.size()==8 && std::isfinite(threshold) && threshold>=0. && request["duration"]==QJsonValue(2.) &&
        archive["graph"].toObject()["identity"].toObject()["sha256"]==request["source_model_revision"],"frozen_design_or_source_mismatch");
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();core.environment->DestroyModel();
    core.environment->SetUseIndTimeStepFlag(false);RequireFrozen(core.environment->CreateModel("NModel"),"frozen_create_model");
    auto model=core.environment->GetModel();core.environment->GetTime().SetTime(0.);
    struct Cleanup {UEPtr<UEnvironment> environment;UEPtr<UContainer> model;
        ~Cleanup(){if(auto net=dynamic_pointer_cast<UNet>(model))net->BreakLinks();environment->DestroyModel();}} cleanup{core.environment,model};
    const auto implementation=archive["metadata"].toObject()["implementation_id"].toString();
    NmsdkTools::PrepareModelArchive(archive,core.storage,core.environment,implementation);
    auto dataset=dynamic_pointer_cast<NDatasetMatrix>(NmsdkTools::ImportDatasetSnapshot(snapshot,core.storage,core.environment));
    RequireFrozen(bool(dataset),"frozen_import_dataset");auto source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
    RequireFrozen(bool(source),"frozen_import_source");const NmsdkTools::ModelBoundarySources ports{{&source->Output,"burst"}};
    auto neuron=dynamic_pointer_cast<NPulseNeuron>(NmsdkTools::ImportModelArchive(archive,core.storage,core.environment,implementation,ports));
    RequireFrozen(bool(neuron),"frozen_import_neuron");
    UEPtr<UContainer> d=dataset,n=neuron;
    RequireFrozen(model->AddComponent(d)!=ForbiddenId && model->AddComponent(n)!=ForbiddenId,"frozen_attach_graph");
    model->SetGlobalTimeStep(2000);model->Init();model->Reset();
    auto net=dynamic_cast<UNet*>(model.Get());RequireFrozen(bool(net),"frozen_owner_not_net");
    const auto imported=NmsdkTools::IdentifyModel(neuron,ports);
    RequireFrozen(imported==archive["graph"].toObject()["identity"].toObject(),"frozen_full_graph_roundtrip_mismatch");
    const auto output=base+"/matched-physical-evaluation";WriteFrozen(output,"imported-neuron-identity.json",imported);

    // Classic already receives its common source on the exact archived graph.
    // Branch recognition enables the declared banks once, at this closed native
    // boundary. Never normalize/flatten individual resistances or rebuild parts.
    QJsonArray activated;std::set<std::string> paths;
    if(branch)for(const auto& item:positions) {
        const int position=item.toInt();RequireFrozen(position>=1,"frozen_invalid_attachment");
        const auto membrane=neuron->GetComponentL<NPulseMembrane>("Dendrite1_"+std::to_string(position),true);
        RequireFrozen(bool(membrane),"frozen_missing_branch_bank");
        for(int i=1;i<=membrane->NumExcitatorySynapses.GetData();++i) {
            const auto synapse=membrane->GetComponentL<NPulseSynapseCommon>("ExcSynapse"+std::to_string(i),true);
            RequireFrozen(bool(synapse),"frozen_missing_bank_member");const auto path=synapse->GetLongName(neuron.Get());
            if(!paths.insert(path).second)continue;
            RequireFrozen(net->CreateLink("DatasetMatrix.Generator1","Output","Neuron."+path,"Input",-1,true),"frozen_enable_bank");
            activated.append(QString::fromStdString("$."+path));
        }
    }
    neuron->InvalidateActiveComponentsCache();
    auto zone=neuron->GetComponentL<NPulseLTZoneCommon>("LTZone",true);RequireFrozen(bool(zone),"frozen_missing_threshold");
    zone->Threshold=threshold;RequireFrozen(zone->Threshold.GetData()==threshold,"frozen_threshold_not_applied");
    auto metadata=archive["metadata"].toObject(),calibration=metadata["calibration"].toObject();
    calibration["status"]="fixed";calibration["protocol"]="matched-real-probe-fixed-threshold";calibration["threshold"]=threshold;
    metadata["calibration"]=calibration;
    std::vector<std::string> images;for(const auto& cls:snapshot["required_class_names"].toArray())images.push_back(cls.toString().toStdString());
    const auto actual=NmsdkTools::ExportModelArchive(neuron,metadata,ports,images);
    const auto revision=actual["graph"].toObject()["identity"].toObject()["sha256"].toString();
    QJsonObject package{{"kind","timelearner_physical_archive_data"},{"schema_version",1},{"data_only",true},
        {"dynamic_checkpoint",false},{"certificate",QJsonValue(QJsonValue::Null)},{"implementation_id",implementation},
        {"model_revision",revision},{"configuration",configuration},{"dataset",snapshot},{"neuron",actual},{"source_neuron",archive},
        {"source_boundary",QJsonObject{{"kind","matched_closed_physical_model"},{"schema_version",1},
            {"model_revision",request["source_model_revision"]},{"archive_sha256",archive["sha256"]}}},
        {"transformation",QJsonObject{{"routing",branch?"activate_declared_branch_banks":"preserve_source"},
            {"attachment_positions",positions},{"activated_synapse_paths",activated},{"threshold",threshold}}}};
    package["sha256"]=NmsdkTools::CanonicalModelDataSha256(package);WriteFrozen(output,"physical-archive-data.json",package);
    NativeProbeBindings bindings;bindings.owner=dynamic_cast<UNet*>(model.Get());bindings.neuron=neuron;
    bindings.dataset=dataset;bindings.inputCount=4;bindings.branch=branch;
    RequireFrozen(bool(bindings.owner),"frozen_owner_not_net");
    for(unsigned i=0;i<(branch?1u:4u);++i) {
        auto soma=neuron->GetComponentL<NPulseMembrane>("Soma"+std::to_string(i+1),true);
        RequireFrozen(bool(soma),"frozen_missing_soma");bindings.somas.push_back(soma);
    }
    NmsdkTools::ModelRevisionObserver observer;
    const auto read=[&](bool full){return observer.Read(neuron,ports,full).toStdString();};
    NativeRecognitionTrialExecutor runner;QJsonArray files;std::set<std::string> ids;unsigned targets=0;
    for(const auto& item:trials) {
        const auto trial=item.toObject();const auto values=trial["pattern_isi"].toArray();
        RequireFrozen(values.size()==4,"frozen_pattern_size");NativeRecognitionTrialRequest probe;
        probe.runId=request["run_id"].toString().toStdString();probe.sampleId=trial["sample_id"].toString().toStdString();
        RequireFrozen(!probe.sampleId.empty() && probe.sampleId.size()<=64 && std::all_of(probe.sampleId.begin(),probe.sampleId.end(),
            [](unsigned char ch){return (ch>='a' && ch<='z') || (ch>='A' && ch<='Z') || (ch>='0' && ch<='9') || ch=='-' || ch=='_';}),
            "frozen_unsafe_sample_id");
        probe.trialId=probe.runId+"/"+probe.sampleId;probe.label=trial["label"].toString().toStdString();
        probe.patternHash=NmsdkTools::CanonicalModelDataSha256(values).toStdString();probe.pattern.Assign(4,1,0.);
        RequireFrozen(ids.insert(probe.sampleId).second && ((probe.label=="target")==bool(values==target)),"frozen_trial_identity");
        targets+=probe.label=="target";for(int i=0;i<4;++i)probe.pattern(i,0)=values[i].toDouble(-1.);
        probe.duration=2.;probe.maximumSamples=4001;probe.recordThresholdPotential=true;runner.Queue(probe);
        unsigned ticks=0;
        while(runner.Busy()) {
            const double time=core.environment->GetTime().GetDoubleTime();
            runner.BeforeChildren(bindings,time,[&](const MDMatrix<double>& pattern){AssignNativeTarget(*dataset,pattern);},read);
            model->Calculate();runner.AfterChildren(bindings,time);core.environment->IncreaseModelTimeByStep();
            RequireFrozen(++ticks<=4003,"frozen_trial_tick_bound");
        }
        const auto observation=runner.TakeResult();RequireFrozen(bool(observation),"frozen_missing_observation");
        const auto name=QString::fromStdString(probe.sampleId)+".json";WriteFrozen(output,name,NativeRecognitionTrialJson(*observation));files.append(name);
        RequireFrozen(observation->valid && observation->complete && observation->modelBefore==revision.toStdString() &&
            observation->modelAfter==revision.toStdString(),"frozen_invalid_observation:"+observation->reason);
    }
    RequireFrozen(targets==1 && read(true)==revision.toStdString(),"frozen_target_inventory_or_model_changed");
    WriteFrozen(output,"result.json",QJsonObject{{"kind","matched_physical_evaluation_observations"},{"schema_version",1},
        {"run_id",request["run_id"]},{"model_revision",revision},{"source_model_revision",request["source_model_revision"]},
        {"observations",files},{"complete_trials",8},{"training_certificate_present",false},{"scientific_verdict",QJsonValue(QJsonValue::Null)}});
}
TEST(TimeLearnerMatchedPhysicalEvaluation,FrozenMatrix)
{
    const auto value=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");
    if(!value)GTEST_SKIP()<<"Explicit full physical ModelArchive/DatasetSnapshot and immutable8-trial design required";
    try {EvaluatePhysicalArchive(QString::fromLocal8Bit(value));}
    catch(const UException& error){FAIL()<<error.what();}
    catch(const std::exception& error){FAIL()<<error.what();}
}
}
