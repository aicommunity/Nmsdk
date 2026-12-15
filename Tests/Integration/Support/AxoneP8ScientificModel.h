#pragma once
#include "TimeLearner/AxoneNativeModelBuilder.h"
#include "TimeLearner/AxoneArborArchive.h"
#include "TimeLearner/AxoneNodeStorageProfile.h"
#include "TimeLearner/NativeOperationChecks.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/StrictNativeJson.h"
#include "TimeLearner/ModelIdentity.h"
#include "NPulseChannel.h"
#include "NPulseSynapseCommon.h"
#include "NPulseLTZone.h"
#include <QJsonArray>
#include <QJsonDocument>
#include <cmath>

namespace NmsdkTests::P8Scientific {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
inline void Require(bool value,const char* why){if(!value)throw std::runtime_error(why);}
inline std::vector<double> Doubles(const QJsonArray& rows){
    std::vector<double> result;for(const auto& row:rows){Require(row.isDouble()&&std::isfinite(row.toDouble()),"p8_science_finite_vector");result.push_back(row.toDouble());}return result;
}
inline std::vector<unsigned> Ticks(const QJsonArray& rows){
    std::vector<unsigned> result;unsigned last=0;
    for(const auto& row:rows){const double n=row.toDouble(-1.);Require(row.isDouble()&&n>last&&n<=30000&&std::floor(n)==n,"p8_science_source_ticks");last=unsigned(n);result.push_back(last);}return result;
}
inline QJsonArray Numbers(const std::vector<double>& rows){QJsonArray out;for(double n:rows){Require(std::isfinite(n),"p8_science_nonfinite_output");out.append(n);}return out;}
inline double Scalar(const MDMatrix<double>& value){Require(value.GetSize()==1&&std::isfinite(value(0,0)),"p8_science_scalar");return value(0,0);}
inline void Reset(const AxoneArborBindings& b,bool rewind){
    if(rewind)b.network->GetEnvironment()->GetTime().SetTime(0);
    const auto marker=b.network->OperationFailureSequence();b.network->Reset();NmsdkTools::RequireNativeOperationsUnchanged(*b.network,marker);
}
inline void Packet(const AxoneArborBindings& b,const std::vector<double>& isi){
    Require(isi.size()==4,"p8_science_complete_M4_packet");const auto marker=b.network->OperationFailureSequence();
    MDMatrix<double> matrix;matrix.Assign(4,1,0.);for(unsigned i=0;i<4;++i)matrix(int(i),0)=isi[i];
    b.dataset->MatrixData=matrix;Require(b.dataset->Build(),"p8_science_source_build");b.network->Init();b.network->Reset();
    NmsdkTools::RequireNativeOperationsUnchanged(*b.network,marker);
}
inline void NodeCapacity(UEPtr<NAxoneCommon> section,unsigned count,double capacity){
    for(unsigned i=1;i<=count;++i){auto soma=section->GetComponentL<NPulseMembrane>("Segment"+std::to_string(i)+".Soma",true);
        Require(bool(soma),"p8_science_node_soma");auto positive=dynamic_cast<NPulseChannel*>(soma->GetPosChannel(0));auto negative=dynamic_cast<NPulseChannel*>(soma->GetNegChannel(0));
        Require(positive&&negative,"p8_science_node_channels");positive->Capacity=capacity;negative->Capacity=capacity;}
}
// One common chain and four exclusively owned CAD terminal sections PER
// receiver. Every path has the same number of regenerative nodes. Construction
// is cold, before training; adding recipients after training is a separate
// scientific lifecycle scenario, never silently simulated by this constructor.
inline AxoneArborBindings ConstructPrivateArbor(UNet& owner,const QJsonObject& binding,const QJsonObject& receiverArchive,const std::string& imagePrefix){
    Require(binding["kind"]==QJsonValue("axone_p8_training_input_binding")&&binding["schema_version"]==QJsonValue(1)&&
        binding["M"]==QJsonValue(4)&&binding["frequency_hz"]==QJsonValue(20000)&&binding["end_tick"]==QJsonValue(30000),"p8_science_training_binding_scope");
    const auto count=unsigned(binding["receiver_count"].toInt());const auto targets=binding["receiver_targets"].toArray();
    Require((count==1||count==2||count==4||count==8||count==16)&&targets.size()==int(count),"p8_science_receiver_roster");
    const auto parameters=binding["physical_and_algorithm_parameters"].toObject();const auto reference=parameters["receiver_reference"].toObject();
    const auto axon=parameters["axon"].toObject();const auto sourceParameters=parameters["source"].toObject();
    Require(parameters["maximum_presentations"]==QJsonValue(128)&&parameters["maximum_delay_ticks"]==QJsonValue(12000)&&
        parameters["normalization_changes_allowed"]==QJsonValue(false)&&reference["short_cable_length"]==QJsonValue(1)&&reference["somas"]==QJsonValue(4)&&
        axon["shared_stem"]==QJsonValue("NAxoneChain")&&axon["shared_stem_nodes"]==QJsonValue(1)&&
        axon["private_leaf"]==QJsonValue("NAxoneChainAndDelay")&&axon["private_leaf_nodes"]==QJsonValue(3),"p8_science_supported_physical_recipe");
    const auto banks=parameters["receiving_bank_domain"].toObject();Require(banks["synapses"].toArray()==QJsonArray{1}&&
        banks["resistance_ohm"].toArray()==QJsonArray{86e6},"p8_science_fixed_P5_bank");
    NmsdkTools::PrepareModelArchive(receiverArchive,owner.GetStorage(),owner.GetEnvironment(),"axone-common-receiver-kernel-v1");
    const auto nodeClass=imagePrefix+"Node";auto zone=dynamic_pointer_cast<NPulseLTZone>(owner.GetStorage()->TakeObject("NPLTZone"));
    Require(bool(zone),"p8_science_node_image");zone->SetEnvironment(owner.GetEnvironment());zone->SetGlobalTimeStep(20000);
    zone->Threshold=axon["node_threshold"].toDouble();zone->ThresholdOff=axon["node_threshold_off"].toDouble();
    zone->UseSpikeStabilizer=axon["node_stabilizer"].toBool();zone->UseLTZIntegtation=axon["node_integration"].toBool();
    zone->TimeConstant=axon["node_time_constant_s"].toDouble();zone->PulseAmplitude=1.;zone->Init();zone->Reset();
    UEPtr<UContainer> image=zone.Get();RegisterClassImage(owner.GetStorage(),nodeClass,image);owner.GetStorage()->ReturnObject(zone);
    AxoneNativeModelSpec spec;spec.receiver.frequencyHz=20000;spec.receiver.neuronClass=reference["neuron_class"].toString().toStdString();
    spec.receiver.normalization=Normalization::SynapseCount;spec.receiver.editPolicy.normalization=Normalization::SynapseCount;
    spec.receiver.editPolicy.maximumCableLength=1;spec.receiver.allocatedCableLengths={1,1,1,1};
    spec.receiver.initialIsi=Doubles(targets[0].toObject()["original_row"].toObject()["isi_s"].toArray());
    for(unsigned i=0;i<4;++i)spec.receiver.inputs.push_back({1,1,86e6});
    spec.nodeLtZoneClass=nodeClass;spec.nodeChannelCapacity=axon["node_channel_capacity_f"].toDouble();
    if(axon.contains("local_recovery_tau_s")){
        spec.localRecoveryTau=axon["local_recovery_tau_s"].toDouble(-1.);
        Require(std::isfinite(spec.localRecoveryTau)&&spec.localRecoveryTau>=0.,"p8_science_local_recovery_tau");
    }
    spec.internodeDelay=axon["initial_internode_delay_s"].toDouble();spec.maximumInternodeDelay=axon["maximum_internode_delay_s"].toDouble();
    spec.sourceAmplitude=sourceParameters["amplitude"].toDouble();spec.sourcePulseWidth=sourceParameters["pulse_width_s"].toDouble();
    spec.sourceRepeatDelay=sourceParameters["repeat_delay_s"].toDouble();spec.maximumPresentations=128;
    auto built=ConstructAxoneLearnerModel(owner,spec);Require(built.status==NativeModelBuildStatus::Constructed,built.reason.c_str());
    built.trainer->CancelSession("P8_cold_passive_arbor");owner.DelComponent("Trainer",true);built.trainer=0;
    Require(!owner.GetComponent("Trainer",true),"p8_science_remove_cold_controller");
    auto arbor=NmsdkTools::BindSingleReceiverAxoneArbor(built.bindings,targets[0].toObject()["receiver_id"].toString().toStdString());
    auto topology=QJsonDocument::fromJson(QByteArray::fromStdString(arbor.tree->Topology.GetData())).object();
    auto sections=topology["sections"].toArray();auto ports=topology["ports"].toObject();
    const auto initial=parameters["initial_delay_ticks"].toArray();Require(initial.size()==4,"p8_science_initial_delays");
    for(unsigned r=1;r<count;++r){const auto id=targets[int(r)].toObject()["receiver_id"].toString().toStdString();
        NmsdkTools::ModelBoundarySources oldPorts;for(const auto& path:arbor.receivers[0].paths)oldPorts[&arbor.tree->GetPortComponent(path.port)->Output]=QString::fromStdString(path.id);
        auto clone=dynamic_pointer_cast<NPulseNeuron>(NmsdkTools::ClonePhysicalGraphForEdit(arbor.receivers[0].receiver.Get(),oldPorts));
        Require(bool(clone),"p8_science_receiver_clone");clone->Name="Receiver_"+id;UEPtr<UContainer> raw=clone;
        Require(owner.AddComponent(raw)!=ForbiddenId,"p8_science_add_receiver");AxoneArborReceiverBinding item;item.id=id;item.receiver=clone;
        for(unsigned i=0;i<4;++i){const auto leaf=id+"_Leaf"+std::to_string(i+1),port=id+"_p"+std::to_string(i+1);
            sections.append(QJsonObject{{"id",QString::fromStdString(leaf)},{"parent","Stem"},{"attach_segment",1},{"carrier","NAxoneChainAndDelay"},
                {"segments",3},{"internode_delay_s",spec.internodeDelay}});ports[QString::fromStdString(port)]=QString::fromStdString(leaf);
            auto path=arbor.receivers[0].paths[i];path.port=port;item.paths.push_back(path);}
        arbor.receivers.push_back(item);
    }
    // A cold cloned receiver initially retains the original boundary links.
    // DetachFrom alone clears only the property's forward data pointer; its
    // native connector/source reverse registration must also be removed.
    // Break the coherent old links while their tree sections are still alive,
    // before Build can replace them, then bind every bank to its private leaf.
    const auto marker=owner.OperationFailureSequence();
    for(auto& receiver:arbor.receivers)for(const auto& path:receiver.paths){
        auto synapse=receiver.receiver->GetComponentL<NPulseSynapseCommon>(path.membranePath+".ExcSynapse1",true);
        Require(bool(synapse),"p8_science_cold_receiver_bank");
        std::vector<UCItem> registered;synapse->GetCItem("Input",registered);
        Require(registered.size()==1&&registered[0].Item&&synapse->Input.GetDataSources().size()==1,
            "p8_science_one_native_cold_bank_input");
        const auto old=registered[0];
        Require(old.Item==arbor.tree.Get()||old.Item->CheckOwner(arbor.tree.Get()),
            "p8_science_cold_bank_input_owned_by_axon");
        Require(owner.BreakLink(old.Item->GetLongName(&owner),old.Name,synapse->GetLongName(&owner),"Input"),
            "p8_science_break_cold_native_bank_link");
        Require(synapse->GetNumActiveInputs("Input")==0&&!synapse->Input.IsConnected()&&
            synapse->Input.GetDataSources().empty(),"p8_science_cold_native_bank_fully_detached");
    }
    topology["sections"]=sections;topology["ports"]=ports;arbor.tree->Topology=QJsonDocument(topology).toJson(QJsonDocument::Compact).toStdString();
    Require(arbor.tree->Build(),"p8_science_extended_tree_build");
    for(unsigned r=0;r<count;++r)for(unsigned i=0;i<4;++i){auto& receiver=arbor.receivers[r];
        auto leaf=dynamic_pointer_cast<NAxoneChainAndDelay>(arbor.tree->GetPortComponent(receiver.paths[i].port));Require(bool(leaf),"p8_science_private_CAD_leaf");
        if(r){
            leaf->LTZoneClassName=nodeClass;Require(leaf->Build(),"p8_science_new_leaf_profile_build");
            ConfigureAxoneSectionRecovery(*leaf,3,spec.localRecoveryTau);
            NodeCapacity(leaf,3,spec.nodeChannelCapacity);
        }
        const double ticks=initial[int(i)].toDouble(-1.);Require(ticks>=1&&ticks<=12000&&std::floor(ticks)==ticks,"p8_science_initial_delay_ticks");
        auto delay=leaf->GetComponentL<NAxoneDelay>("Delay1",true);Require(bool(delay),"p8_science_private_delay");delay->DelayTime=ticks/20000.;Require(delay->Build(),"p8_science_initial_delay_build");
        auto synapse=receiver.receiver->GetComponentL<NPulseSynapseCommon>(receiver.paths[i].membranePath+".ExcSynapse1",true);
        Require(bool(synapse)&&synapse->GetNumActiveInputs("Input")==0&&!synapse->Input.IsConnected(),
            "p8_science_receiver_bank_unbound_before_private_link");
        const auto terminal=arbor.tree->ResolvePortPath(receiver.paths[i].port);const auto dot=terminal.rfind('.');Require(dot!=std::string::npos,"p8_science_terminal_endpoint");
        Require(owner.CreateLink("Axon."+terminal.substr(0,dot),terminal.substr(dot+1),receiver.receiver->GetName()+"."+receiver.paths[i].membranePath+".ExcSynapse1","Input"),"p8_science_private_bank_link");
    }
    owner.Init();owner.Reset();NmsdkTools::RequireNativeOperationsUnchanged(owner,marker);
    auto stem=arbor.tree->GetComponentL<NAxoneChain>("Stem",true);
    Require(bool(stem),"p8_science_shared_stem");
    CheckAxoneSectionRecovery(*stem,1,spec.localRecoveryTau);
    for(const auto& item:arbor.receivers)for(const auto& path:item.paths){
        auto leaf=arbor.tree->GetPortComponent(path.port);
        Require(bool(leaf),"p8_science_private_leaf");
        CheckAxoneSectionRecovery(*leaf,3,spec.localRecoveryTau);
    }
    Require(NmsdkTools::InspectAxoneArborBindings(arbor)["receivers"].toArray().size()==int(count),"p8_science_actual_full_roster");
    NmsdkTools::ModelBoundarySources basePorts;
    for(const auto& path:arbor.receivers[0].paths)basePorts[&arbor.tree->GetPortComponent(path.port)->Output]=QString::fromStdString(path.id);
    const auto expected=NmsdkTools::IdentifyModel(arbor.receivers[0].receiver.Get(),basePorts);
    for(const auto& item:arbor.receivers){NmsdkTools::ModelBoundarySources ownPorts;
        for(const auto& path:item.paths)ownPorts[&arbor.tree->GetPortComponent(path.port)->Output]=QString::fromStdString(path.id);
        Require(NmsdkTools::IdentifyModel(item.receiver.Get(),ownPorts)==expected,"p8_science_cold_receiver_physics_not_symmetric");}
    return arbor;
}
inline QJsonObject Fingerprints(const AxoneArborBindings& b){
    const auto generator=b.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Require(bool(generator),"p8_science_generator");
    const auto description=NmsdkTools::InspectAxoneArborBindings(b);
    auto source=NmsdkTools::IdentifyModel(generator.Get())["model"].toObject();auto nodes=source["nodes"].toArray();Require(nodes.size()==1,"p8_science_source_children");
    auto node=nodes[0].toObject();auto parameters=node["parameters"].toObject();parameters.remove("Frequency");parameters.remove("Delay");
    node["parameters"]=parameters;nodes[0]=node;source["nodes"]=nodes;
    QJsonArray receivers;
    for(const auto& item:b.receivers){NmsdkTools::ModelBoundarySources ports;
        for(const auto& path:item.paths)ports[&b.tree->GetPortComponent(path.port)->Output]=QString::fromStdString(path.id);
        receivers.append(QJsonObject{{"receiver_id",QString::fromStdString(item.id)},
            {"model_sha256",NmsdkTools::IdentifyModel(item.receiver.Get(),ports)["sha256"]},
            {"threshold",item.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true)->Threshold.GetData()}});}
    return {{"tree_sha256",NmsdkTools::IdentifyModel(b.tree.Get(),{{&generator->Output,"source"}})["sha256"]},
        {"source_model_sha256",NmsdkTools::CanonicalModelDataSha256(source)},
        {"bindings_sha256",NmsdkTools::CanonicalModelDataSha256(description)},{"recipients",receivers}};
}
}
