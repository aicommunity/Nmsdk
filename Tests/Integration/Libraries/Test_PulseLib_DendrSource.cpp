// Finite source-only admission. No neuron, learner or recognition model exists.
#include <gtest/gtest.h>
#include "../../../Libraries/Nmsdk-PulseLib/Core/NDatasetMatrix.h"
#include "../Support/ConsoleLikeInit.h"
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QCryptographicHash>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <locale>
#include <set>
#include <sstream>
#include <stdexcept>

namespace {
using namespace RDK;
using namespace NMSDK;
void CheckSource(bool ok,const char* reason){if(!ok)throw std::runtime_error(reason);}
void WriteSource(const QString& path,const QByteArray& bytes)
{
    QFile file(path);CheckSource(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"source_output_exists_or_unavailable");
    CheckSource(file.write(bytes)==bytes.size() && file.flush(),"source_output_incomplete");
}
QJsonObject PlaySource(const QJsonObject& pattern,unsigned frequency,bool continuous,
                       const QString& directory,unsigned index)
{
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();
    const auto expectedOrigin=continuous?core.environment->GetTime().GetTime():ULongTime(0);
    core.environment->DestroyModel();core.environment->SetUseIndTimeStepFlag(false);
    if(!continuous)core.environment->GetTime().SetTime(0);
    CheckSource(core.environment->CreateModel("NModel"),"source_model_unavailable");
    auto model=dynamic_pointer_cast<UNet>(core.environment->GetModel());
    CheckSource(bool(model),"source_root_unavailable");
    model->SetEnvironment(core.environment);model->SetGlobalTimeStep(frequency);
    auto dataset=dynamic_pointer_cast<NDatasetMatrix>(core.storage->TakeObject("NDatasetMatrix"));
    CheckSource(bool(dataset),"source_dataset_unavailable");
    dataset->Name="Dataset";dataset->SetEnvironment(core.environment);dataset->SetGlobalTimeStep(frequency);
    dataset->NumSamples=1;dataset->NumFeatures=1;dataset->MaxSpikesPerFeature=4;
    const auto isi=pattern["isi_s"].toArray();CheckSource(isi.size()==4,"source_requires_four_intervals");
    MDMatrix<double> matrix;matrix.Assign(4,1,0.);
    for(int i=0;i<4;++i){CheckSource(isi[i].isDouble() && std::isfinite(isi[i].toDouble()) && isi[i].toDouble()>0.,"source_invalid_interval");matrix(i,0)=isi[i].toDouble();}
    MDMatrix<int> labels;labels.Assign(1,1,1);
    dataset->MatrixData=matrix;dataset->MatrixClasses=labels;
    dataset->Delay=2.;dataset->AdvanceSampleAfterBurst=false;dataset->LoopSamples=true;
    dataset->TimeGeneration=1.5;dataset->StateGeneration=2;
    UEPtr<UContainer> node=dataset;
    CheckSource(model->AddComponent(node)!=ForbiddenId,"source_attach_failed");
    const auto marker=model->OperationFailureSequence();model->Init();
    core.environment->GetTime().SetTime(expectedOrigin);model->Reset();
    CheckSource(model->IsReady() && model->IsInit() && !model->HasOperationFailureSince(marker),"source_native_init_failed");
    auto generator=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
    CheckSource(bool(generator),"source_generator_missing");
    generator->Amplitude=1.;generator->PulseLength=.001;generator->FrequencyDeviation=0.;
    const auto origin=core.environment->GetTime().GetTime();
    CheckSource(origin==expectedOrigin,"source_reset_changed_global_clock");
    bool wasHigh=false;QJsonArray edges,pulses,firings;int highSamples=0,totalHigh=0;
    double previousEnd=0.;
    std::ostringstream csv;csv.imbue(std::locale::classic());
    csv<<std::setprecision(17)<<"tick,relative_time_s,stimulus,one_shot_end_time_s,next_spike_index\n";
    const unsigned endTick=frequency*3/2;
    for(unsigned tick=0;tick<=endTick;++tick)
    {
        model->Calculate();
        CheckSource(!model->HasOperationFailureSince(marker),"source_native_calculate_failed");
        const auto elapsed=core.environment->GetTime().GetTime()-origin;
        CheckSource(elapsed==ULongTime(tick)*(1000000/frequency),"source_native_clock_grid_changed");
        CheckSource(generator->Output.GetRows()==1 && generator->Output.GetCols()==1,"source_output_shape");
        const double value=generator->Output(0,0);
        CheckSource(std::isfinite(value) && (value==0. || value==1.),"source_output_not_unit_rectangular_pulse");
        const bool high=value>0.;
        const double end=dataset->GetOneShotEndTime(0);
        const int next=dataset->GetNextSpikeIndex(0);
        CheckSource(std::isfinite(end) && end>=0. && next>=0 && next<=4,"source_invalid_playback_readback");
        if(end>0. && end!=previousEnd){
            CheckSource(next==firings.size() && high,"source_firing_index_or_output_disagrees");
            firings.append(int(tick));
        }
        if(high && !wasHigh){edges.append(int(tick));highSamples=0;}
        if(high){++highSamples;++totalHigh;}
        if(!high && wasHigh)pulses.append(highSamples);
        csv<<tick<<','<<double(elapsed)/1e6<<','<<value<<','<<end<<','<<next<<'\n';
        wasHigh=high;previousEnd=end;
        core.environment->IncreaseModelTimeByStep();
    }
    const auto stem=QString("source-%1").arg(index,3,10,QChar('0'));
    const auto trace=QByteArray::fromStdString(csv.str());WriteSource(directory+"/"+stem+".csv",trace);
    QJsonObject result{{"id",pattern["id"]},{"isi_s",isi},{"actual_onset_ticks",edges},
        {"actual_pulse_start_ticks",firings},{"total_high_sample_count",totalHigh},
        {"adjacent_pulses_form_continuous_high_segment",edges.size()<firings.size()},
        {"pulse_high_sample_counts",pulses},{"sample_count",int(endTick+1)},
        {"origin_microseconds",QString::number(qulonglong(origin))},{"trace",stem+".csv"},
        {"trace_bytes",trace.size()},{"trace_sha256",QString::fromLatin1(QCryptographicHash::hash(trace,QCryptographicHash::Sha256).toHex())},
        {"playback_phase","before_children"},{"source_graph_components",1},{"neuron_instantiated",false}};
    // Preserve the actual window even if an assertion fails. Four scheduled
    // one-shots may form fewer rising edges when adjacent on the coarse grid.
    WriteSource(directory+"/"+stem+".json",QJsonDocument(result).toJson());
    CheckSource(!wasHigh && firings.size()==4 && dataset->GetNextSpikeIndex(0)==4 &&
        totalHigh==4*int(frequency/1000) && edges.size()==pulses.size(),"source_incomplete_or_repeated_packet");
    for(const auto& width:pulses)CheckSource(width.toInt()>0 && width.toInt()%int(frequency/1000)==0,"source_pulse_width_changed");
    CheckSource(dataset->WasPlaybackHandledBeforeChildren(),"source_unaccepted_playback_order");
    CheckSource(model->GetNumComponents()==1,"source_only_graph_contains_extra_component");
    model->DelComponent("Dataset",false);dataset->Free();core.environment->DestroyModel();
    return result;
}

TEST(DendrSourceOnly,DeclaredFiniteWindows)
{
    const auto* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");
    ASSERT_TRUE(output && *output)<<"Owned native gate and immutable source request required";
    const auto root=QString::fromLocal8Bit(output);
    QFile input(root+"/../native-inputs/dendr-source-request.json");
    ASSERT_TRUE(input.open(QIODevice::ReadOnly));ASSERT_LE(input.size(),1024*1024);
    const auto raw=input.readAll();QJsonParseError error;
    const auto document=QJsonDocument::fromJson(raw,&error);
    ASSERT_EQ(error.error,QJsonParseError::NoError);ASSERT_TRUE(document.isObject());
    const auto request=document.object();
    ASSERT_EQ(request["kind"],QJsonValue("dendr_timelearner2_source_request"));
    ASSERT_EQ(request["schema_version"],QJsonValue(1));
    const auto frequency=request["frequency_hz"].toInt();
    ASSERT_TRUE(frequency==2000 || frequency==20000);
    const auto policy=request["clock_policy"].toString();
    ASSERT_TRUE(policy=="reset_per_trial" || policy=="continuous_model_time");
    const bool continuous=policy=="continuous_model_time";
    const auto patterns=request["patterns"].toArray();ASSERT_TRUE(patterns.size()==8 || patterns.size()==272 || patterns.size()==280);
    const auto stage=request["stage"].toString();
    ASSERT_TRUE((stage=="historical_measurement" && frequency==2000 && patterns.size()==8) ||
                (stage=="remaining_corpus" && frequency==2000 && patterns.size()==272) ||
                (stage=="full_corpus" && frequency==20000 && patterns.size()==280));
    try {
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();
        struct RestoreClock { UEPtr<UEnvironment> environment;ULongTime time;
            ~RestoreClock(){environment->DestroyModel();environment->GetTime().SetTime(time);} } restore{core.environment,core.environment->GetTime().GetTime()};
        core.environment->GetTime().SetTime(continuous?ULongTime(86400)*1000000:0);
        QJsonArray observations;std::set<QString> ids;
        for(int i=0;i<patterns.size();++i){
            const auto pattern=patterns[i].toObject();const auto id=pattern["id"].toString();
            CheckSource(!id.isEmpty() && ids.insert(id).second,"source_duplicate_or_missing_id");
            observations.append(PlaySource(pattern,unsigned(frequency),continuous,root,unsigned(i)));
        }
        WriteSource(root+"/source-observations.json",QJsonDocument(QJsonObject{
            {"kind","dendr_timelearner2_source_observations"},{"schema_version",2},
            {"request_sha256",QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex())},
            {"frequency_hz",frequency},{"clock_policy",policy},{"stage",stage},
            {"nominal_span_ms",request["nominal_span_ms"]},{"complete",true},
            {"source",QJsonObject{{"dataset_class","NDatasetMatrix"},{"generator_class","NPulseGeneratorTransit"},
                {"amplitude",1.},{"pulse_length_s",.001},{"frequency_deviation",0.},{"delay_s",2.},
                {"state_generation",2},{"advance_sample_after_burst",false},{"loop_samples",true}}},
            {"observations",observations},{"scientific_verdict",QJsonValue(QJsonValue::Null)}}).toJson());
    }catch(const UException& exception){FAIL()<<exception.what();}
     catch(const std::exception& exception){FAIL()<<exception.what();}
}
}
