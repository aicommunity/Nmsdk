#include <gtest/gtest.h>
#include "../Support/ConsoleLikeInit.h"
#include "../Support/AxoneP8ScientificFiles.h"
#include "TimeLearner/ModelArchive.h"
#include "NAxoneChainAndDelay.h"
#include "NAxoneSegment.h"
#include "NAxoneDelay.h"
#include <cstring>
#include <array>

namespace {
using namespace NmsdkTests::P8Scientific;
constexpr unsigned ReplaySamples=30001;
using ReplayRow=std::array<double,15>;

QByteArray BoundReplayFile(const char* role,const QJsonObject& record,qint64 maximum){
    const auto bytes=Read(Input(role),maximum);
    Require(record["bytes"]==QJsonValue(double(bytes.size()))&&record["sha256"]==QJsonValue(Sha(bytes)),"d4_exact_declared_input_bytes");
    return bytes;
}
QByteArray F64Bits(double value){
    static_assert(sizeof(double)==sizeof(std::uint64_t),"binary64 required");
    std::uint64_t bits=0;std::memcpy(&bits,&value,sizeof(bits));QByteArray out(8,'\0');
    for(unsigned n=0;n<8;++n)out[int(n)]=char((bits>>(56-8*n))&255);return out;
}
double DecodeBits(const QByteArray& encoded){
    const auto raw=QByteArray::fromHex(encoded);
    Require(raw.size()==8&&raw.toHex()==encoded,"d4_canonical_binary64_input");
    std::uint64_t bits=0;for(const char byte:raw)bits=(bits<<8)|static_cast<unsigned char>(byte);
    double value=0;std::memcpy(&value,&bits,sizeof(value));Require(std::isfinite(value),"d4_finite_input_value");return value;
}
std::vector<double> ReplayInput(const QByteArray& bytes,const QString& expectedDecodedSha){
    const auto rows=bytes.split('\n');
    Require(rows.size()==int(ReplaySamples+2)&&rows.back().isEmpty()&&rows.front()=="tick,input_binary64_big_endian","d4_complete_input_file_shape");
    std::vector<double> values;values.reserve(ReplaySamples);QCryptographicHash sha(QCryptographicHash::Sha256);
    for(unsigned tick=0;tick<ReplaySamples;++tick){const auto cells=rows[int(tick)+1].split(',');
        Require(cells.size()==2&&cells[0]==QByteArray::number(tick),"d4_exact_input_tick");
        const double value=DecodeBits(cells[1]);const auto raw=F64Bits(value);sha.addData(raw);values.push_back(value);}
    Require(QString::fromLatin1(sha.result().toHex())==expectedDecodedSha,"d4_all_decoded_input_bits");return values;
}
QByteArray ReplayHeader(){return "tick,time,Leaf1.Segment1_input,Leaf1.Segment1_output,Leaf1.Segment1_soma_sum_potential,Leaf1.Delay1_input,Leaf1.Delay1_output,Leaf1.Segment2_input,Leaf1.Segment2_output,Leaf1.Segment2_soma_sum_potential,Leaf1.Delay2_input,Leaf1.Delay2_output,Leaf1.Segment3_input,Leaf1.Segment3_output,Leaf1.Segment3_soma_sum_potential";}
std::vector<ReplayRow> ReplayExpected(const QByteArray& bytes){
    const auto rows=bytes.split('\n');
    Require(rows.size()==int(ReplaySamples+2)&&rows.back().isEmpty()&&rows.front()==ReplayHeader(),"d4_complete_expected_leaf_shape");
    std::vector<ReplayRow> values;values.reserve(ReplaySamples);
    for(unsigned tick=0;tick<ReplaySamples;++tick){const auto cells=rows[int(tick)+1].split(',');Require(cells.size()==15,"d4_expected_columns");
        ReplayRow row{};for(unsigned n=0;n<row.size();++n){bool ok=false;row[n]=cells[int(n)].toDouble(&ok);Require(ok&&std::isfinite(row[n]),"d4_finite_expected_scalar");}
        Require(row[0]==tick,"d4_expected_tick");values.push_back(row);}
    return values;
}
struct ReplaySite {UEPtr<NAxoneCommon> component;UEPtr<NPulseMembrane> soma;};
std::vector<ReplaySite> ReplaySites(UEPtr<NAxoneChainAndDelay> leaf){
    std::vector<ReplaySite> result;
    for(unsigned n=1;n<=3;++n){
        auto segment=leaf->GetComponentL<NAxoneSegment>("Segment"+std::to_string(n),true);Require(bool(segment),"d4_existing_segment");
        auto soma=segment->GetComponentL<NPulseMembrane>("Soma",true);Require(bool(soma),"d4_existing_membrane");result.push_back({segment,soma});
        if(n<3){auto delay=leaf->GetComponentL<NAxoneDelay>("Delay"+std::to_string(n),true);Require(bool(delay),"d4_existing_delay");result.push_back({delay,{}});}}
    Require(leaf->NumNodes.GetData()==3&&result.size()==5,"d4_complete_original_private_section");return result;
}

class AxoneP8LeafReplay:public ::testing::Test {
protected:
    UEPtr<UEnvironment> environment;UEPtr<UNet> model;ULongTime originalTime=0;
    void SetUp()override{const auto& core=NmsdkTests::InitEngineForPulseLibTests();environment=core.environment;
        Require(bool(environment),"d4_engine");originalTime=environment->GetTime().GetTime();
        environment->DestroyModel();environment->SetUseIndTimeStepFlag(false);Require(environment->CreateModel("NModel"),"d4_fresh_owner");
        model=dynamic_pointer_cast<UNet>(environment->GetModel());Require(bool(model),"d4_network");
        model->SetGlobalTimeStep(20000);environment->GetTime().SetTime(0);}
    void TearDown()override{model=0;if(environment){environment->DestroyModel();environment->GetTime().SetTime(originalTime);}}

    QJsonObject RunStream(NmsdkTests::AxoneStudyArtifacts& files,UEPtr<NAxoneChainAndDelay> leaf,
        const QJsonObject& profile,const std::vector<double>& input,const std::vector<ReplayRow>* expected,const std::string& id){
        Require(input.size()==ReplaySamples&&model->GetNumComponents()==1,"d4_only_isolated_leaf_calculated");
        const auto marker=model->OperationFailureSequence();environment->GetTime().SetTime(0);model->Reset();
        NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
        Require(NmsdkTools::AxoneSectionAttachmentProfile(leaf.Get())==profile,"d4_reset_preserves_all_physical_parameters");
        const auto sites=ReplaySites(leaf);auto stream=files.BeginFramed(id+".csv",32ull*1024*1024);
        stream->Append(ReplayHeader()+"\n");std::uint64_t differences=0;QJsonArray first;
        QCryptographicHash delivered(QCryptographicHash::Sha256);
        for(unsigned tick=0;tick<ReplaySamples;++tick){
            leaf->Input->Assign(1,1,input[tick]);model->Calculate();NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
            ReplayRow row{};row[0]=tick;row[1]=environment->GetTime().GetDoubleTime();unsigned column=2;
            for(const auto& site:sites){row[column++]=Scalar(site.component->Input.GetData());row[column++]=Scalar(site.component->Output.GetData());
                if(site.soma)row[column++]=Scalar(site.soma->SumPotential.GetData());}
            Require(column==row.size()&&F64Bits(row[2])==F64Bits(input[tick]),"d4_delivered_root_input_matches_first_segment");
            delivered.addData(F64Bits(row[2]));std::ostringstream text;text.imbue(std::locale::classic());text<<std::setprecision(17);
            for(unsigned n=0;n<row.size();++n){Require(std::isfinite(row[n]),"d4_finite_recorded_value");if(n)text<<',';text<<row[n];
                if(expected&&F64Bits(row[n])!=F64Bits((*expected)[tick][n])){++differences;if(first.size()<32)first.append(QJsonObject{
                    {"tick",int(tick)},{"column",int(n)},{"expected_binary64",QString::fromLatin1(F64Bits((*expected)[tick][n]).toHex())},
                    {"actual_binary64",QString::fromLatin1(F64Bits(row[n]).toHex())}});}}
            text<<'\n';stream->Append(QByteArray::fromStdString(text.str()));environment->IncreaseModelTimeByStep();}
        Require(NmsdkTools::AxoneSectionAttachmentProfile(leaf.Get())==profile,"d4_no_physical_edits_during_replay");
        const auto trace=files.FinishFramed(*stream);
        return {{"condition",QString::fromStdString(id)},{"samples",int(ReplaySamples)},{"trace",trace},
            {"delivered_input_binary64_sha256",QString::fromLatin1(delivered.result().toHex())},
            {"baseline_comparison_performed",bool(expected)},{"compared_scalars",expected?double(ReplaySamples*15):0.},
            {"differing_binary64_scalars",double(differences)},{"first_differences",first},
            {"only_declared_input_changed",true},{"physical_profile_unchanged",true}};
    }
};

TEST_F(AxoneP8LeafReplay, SavedBoundaryStreamsOnDetachedLeaf){
    NmsdkTests::AxoneStudyArtifacts files("P8ConductionLeafReplayDiagnostic");
    QJsonObject summary{{"kind","axone_p8_detached_leaf_replay"},{"schema_version",1},{"complete",false},
        {"models_executed",true},{"Train_executed",false},{"Cal_executed",false},{"Test_executed",false},
        {"source_packet_reconstructed_from_events",false},{"baseline_A_equivalent",false},{"B_executed",false},
        {"two_condition_comparison_interpretable",false},{"causal_mechanism_established",false},{"full_P8_accepted",false}};
    try{
        const auto control=JsonInput("P8_leaf_replay_control");const auto preparedRaw=Read(Input("P8_leaf_replay_prepared_inputs"));
        const auto prepared=ParseStrictNativeJsonBytes(preparedRaw,1024*1024);
        Require(control["kind"]==QJsonValue("axone_D4_two_stream_admission")&&control["schema_version"]==QJsonValue(1)&&
            control["runtime_execution_admitted"]==QJsonValue(true)&&control["full_training_allowed"]==QJsonValue(false)&&
            control["prepared_inputs_sha256"]==QJsonValue(Sha(preparedRaw)),"d4_explicit_two_stream_admission");
        Require(prepared["kind"]==QJsonValue("axone_D4_two_saved_stream_preparation")&&prepared["schema_version"]==QJsonValue(1)&&
            prepared["samples"]==QJsonValue(int(ReplaySamples))&&prepared["frequency_hz"]==QJsonValue(20000)&&
            prepared["every_saved_input_value_bit_exactly_verified"]==QJsonValue(true)&&
            prepared["source_packet_reconstructed_from_events"]==QJsonValue(false)&&
            prepared["scientific_runtime_admitted"]==QJsonValue(false),"d4_exact_preparation_not_runtime_authority");
        const auto conditions=prepared["inputs"].toArray();Require(conditions.size()==2,"d4_exact_pair_roster");
        Require(conditions[0].toObject()["condition"]==QJsonValue("A_recorded_first_leaf_input")&&
            conditions[1].toObject()["condition"]==QJsonValue("B_recorded_generator_output"),"d4_exact_input_order");
        const auto inputA=ReplayInput(BoundReplayFile("P8_leaf_input_A",conditions[0].toObject()["record"].toObject(),2*1024*1024),
            conditions[0].toObject()["decoded_binary64_sha256"].toString());
        const auto inputB=ReplayInput(BoundReplayFile("P8_generator_input_B",conditions[1].toObject()["record"].toObject(),2*1024*1024),
            conditions[1].toObject()["decoded_binary64_sha256"].toString());
        const auto expected=ReplayExpected(BoundReplayFile("P8_expected_leaf_A",prepared["expected_leaf_trace"].toObject(),8*1024*1024));
        const auto condition=ParseStrictNativeJsonBytes(BoundReplayFile("P8_private_train_cal_case",prepared["original_case"].toObject(),1024*1024),1024*1024);
        const auto initial=ParseStrictNativeJsonBytes(BoundReplayFile("P8_original_initial_fingerprints",prepared["original_initial_fingerprints"].toObject(),1024*1024),1024*1024);
        const auto binding=condition["training_binding"].toObject();const auto reference=Read(Input("P8_receiver_reference"),128*1024*1024);
        Require(Sha(reference)==binding["physical_and_algorithm_parameters"].toObject()["receiver_reference"].toObject()["archive_sha256"].toString(),"d4_exact_original_receiver");
        auto arbor=ConstructPrivateArbor(*model,binding,ParseStrictNativeJsonBytes(reference,128*1024*1024),"P8Scientific");
        Require(Fingerprints(arbor)==initial,"d4_original_pristine_arbor_matches_D1");
        auto original=arbor.tree->GetComponentL<NAxoneChainAndDelay>("Leaf1",true);Require(bool(original),"d4_original_CAD_leaf");
        const auto profile=NmsdkTools::AxoneSectionAttachmentProfile(original.Get());
        auto detached=NmsdkTools::CloneDetachedAxoneSection(original.Get());auto leaf=dynamic_pointer_cast<NAxoneChainAndDelay>(detached);
        Require(bool(leaf)&&NmsdkTools::AxoneSectionAttachmentProfile(detached)==profile&&Fingerprints(arbor)==initial,"d4_exact_detached_clone_and_unmodified_source");
        files.Json("original-initial-fingerprints.json",initial,false);files.Json("original-case.json",condition,false);
        files.Json("leaf-physical-profile.json",profile);files.Json("prepared-inputs.json",prepared,false);files.Json("diagnostic-control.json",control,false);
        original=0;arbor={};model->DelAllComponents();Require(model->GetNumComponents()==0,"d4_original_graph_removed_from_new_test_owner");
        leaf->Name="ReplayLeaf";Require(model->AddComponent(detached)!=ForbiddenId,"d4_attach_only_detached_leaf");
        const auto marker=model->OperationFailureSequence();model->Init();NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
        const auto a=RunStream(files,leaf,profile,inputA,&expected,"A");files.Json("A.json",a);
        const bool equivalent=a["differing_binary64_scalars"]==QJsonValue(0.);
        summary["baseline_A_equivalent"]=equivalent;
        if(equivalent){const auto b=RunStream(files,leaf,profile,inputB,nullptr,"B");files.Json("B.json",b);
            summary["B_executed"]=true;summary["two_condition_comparison_interpretable"]=true;}
        else summary["reason"]="A_baseline_mismatch_B_not_started";
        summary["complete"]=true;summary["samples_per_executed_condition"]=int(ReplaySamples);files.Finish(summary);
    }catch(const std::exception& error){summary["reason"]=QString::fromLocal8Bit(error.what());files.Finish(summary);FAIL()<<error.what();}
}
}
