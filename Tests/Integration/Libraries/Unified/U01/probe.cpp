// U01: use the native model; the verifier runs independently on the server.
#include "NDatasetMatrix.h"
#include "NPulseNeuron.h"
#include "NPulseMembrane.h"
#include "NPulseSynapse.h"
#include "NNeuronLearner.h"
#include "TimeLearner/StorageProfiles.h"
#include "ConsoleLikeInit.h"
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <locale>
#include <stdexcept>
#include <vector>

using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
namespace {
void require(bool ok, const std::string& msg) {
    if (!ok) throw std::runtime_error(msg);
}
void initTree(const UEPtr<UContainer>& node) {
    require(bool(node), "empty node");
    if (!node->IsInit()) node->Init();
    require(node->IsInit(), "component not initialized");
    for (int i=0; i<node->GetNumComponents(); ++i) initTree(node->GetComponentByIndex(i));
}
void run(const QJsonObject& c, const std::string& base) {
    const auto& core = NmsdkTests::InitEngineForPulseLibTests();
    const auto env = core.environment;
    if (auto log = env->GetLogger()) {
        log->SetDebugMode(false);
        log->SetDebugSysEventsMask(0);
    }
    const int hz = c["hz"].toInt(), mode = c["legacy"].toInt(-9);
    const int ticks = c["ticks"].toInt();
    const auto samples = c["samples"].toArray();
    const int n = samples.size(), f = samples.at(0).toArray().size();
    require(n>0 && f>0 && hz>0 && ticks>0, "invalid dimensions");
    env->DestroyModel();
    env->SetUseIndTimeStepFlag(false);
    env->SetMinInterstepsInterval(0);
    env->SetMaxCalcTime(0);
    env->GetTime().SetTime(ULongTime(0));
    require(env->CreateModel("NModel"), "NModel");
    auto model = dynamic_pointer_cast<UNet>(env->GetModel());
    require(bool(model), "root");
    model->SetEnvironment(env);
    model->SetGlobalTimeStep(hz);
    const auto marker = model->OperationFailureSequence();
    UEPtr<NDatasetMatrix> dataset;
    UEPtr<NPulseNeuron> neuron;
    UEPtr<NNeuronLearner> learner;
    std::vector<UEPtr<NPulseGeneratorTransit>> gen;
    std::vector<UEPtr<NPulseSynapse>> syn;
    MDMatrix<double> matrix;
    int rows = 1;
    if (mode < 0) {
        for (auto sample: samples) {
            require(sample.toArray().size()==f, "inconsistent columns");
            for (auto col: sample.toArray()) rows = std::max(rows, int(col.toArray().size()));
        }
        matrix.Assign(n*rows, f, -1.);
        const auto times = c["absolute_seconds"].toArray();
        int ix = 0;
        for (int s=0; s<n; ++s) {
            for (int j=0; j<f; ++j) {
                double prev = 0.;
                int k = 0;
                for (auto t: samples.at(s).toArray().at(j).toArray()) {
                    double now = times.isEmpty() ? t.toDouble()/hz : times.at(ix++).toDouble(-1.);
                    require(std::isfinite(now) && now>=prev, "bad time");
                    matrix(s*rows+k++,j) = now-prev;
                    prev=now;
                }
            }
        }
        require(ix==times.size(), "absolute times");
        StorageProfileSpec profile;
        profile.name="U01_"+std::to_string(hz);
        profile.frequencyHz=hz;
        const auto images=RegisterStorageProfile(core.storage,env,profile);
        neuron=dynamic_pointer_cast<NPulseNeuron>(core.storage->TakeObject(images.neuronClass));
        dataset=dynamic_pointer_cast<NDatasetMatrix>(core.storage->TakeObject("NDatasetMatrix"));
        require(bool(neuron) && bool(dataset), "storage");
        neuron->Name="Neuron";
        neuron->SetEnvironment(env);
        neuron->SetGlobalTimeStep(hz);
        // Each line needs a separate soma segment and a distinct one-segment dendrite.
        neuron->NumSomaMembraneParts=f;
        neuron->StructureBuildMode=2;
        neuron->NumDendriteMembranePartsVec=std::vector<int>(f,1);
        dataset->Name="Dataset";
        dataset->SetEnvironment(env);
        dataset->SetGlobalTimeStep(hz);
        dataset->NumSamples=n;
        dataset->NumFeatures=f;
        dataset->MaxSpikesPerFeature=rows;
        MDMatrix<int> labels;
        labels.Assign(1,n,0);
        for(int s=0; s<n; ++s) labels(0,s)=s+1;
        dataset->MatrixData=matrix;
        dataset->MatrixClasses=labels;
        dataset->Delay=double(c["gap"].toInt())/hz;
        dataset->AdvanceSampleAfterBurst=true;
        dataset->LoopSamples=false;
        dataset->Iteration=0;
        dataset->StateGeneration=2;
        UEPtr<UContainer> dataNode=dataset, neuronNode=neuron;
        require(model->AddComponent(dataNode)!=ForbiddenId &&
                model->AddComponent(neuronNode)!=ForbiddenId, "attach");
        model->Init();
        for (int j=1; j<=f; ++j) {
            auto g=dataset->GetComponentL<NPulseGeneratorTransit>("Generator"+std::to_string(j),true);
            auto receptor=neuron->GetComponentL<NPulseSynapse>(
                "Dendrite"+std::to_string(j)+"_1.ExcSynapse1",true);
            require(bool(g), "missing generator "+std::to_string(j));
            require(bool(receptor), "missing synapse "+std::to_string(j));
            g->PulseLength=.001;
            g->FrequencyDeviation=0.;
            int slot=0;
            require(g->Connect(dynamic_pointer_cast<UConnector>(receptor),"Output","Input",slot),"link");
            gen.push_back(g);
            syn.push_back(receptor);
        }
    } else {
        require(hz==2000 && f==5 && (mode==0 || mode==2), "Iris controls");
        learner=dynamic_pointer_cast<NNeuronLearner>(core.storage->TakeObject("NNeuronLearner"));
        require(bool(learner), "learner");
        learner->Name="Learner";
        learner->SetEnvironment(env);
        learner->SetGlobalTimeStep(hz);
        UEPtr<UContainer> node=learner;
        require(model->AddComponent(node)!=ForbiddenId, "attach learner");
        learner->NumInputDendrite=5;
        learner->HistoricalCompatibility=mode;
        MDMatrix<double> pattern;
        pattern.Assign(f,1,0.);
        for (int j=0; j<f; ++j) pattern(j,0)=c["delays"].toArray().at(j).toDouble();
        learner->InputPattern=pattern;
        learner->IsNeedToTrain=false;
        model->Build();
        initTree(model);
        for (int j=1; j<=f; ++j) {
            auto g=learner->GetComponentL<NPulseGeneratorTransit>("Source"+std::to_string(j),true);
            require(bool(g), "missing source "+std::to_string(j));
            gen.push_back(g);
        }
    }
    env->GetTime().SetTime(ULongTime(0));
    model->Reset();
    require(!model->HasOperationFailureSince(marker) && model->IsInit() && model->IsReady(), "init/reset");
    std::ofstream inputs(base+".matrix.csv");
    inputs<<std::setprecision(17)<<"sample,line,slot,interval_s\n";
    if (mode<0) {
        require(dataset->NumFeatures.GetData()==f && dataset->NumSamples.GetData()==n &&
                dataset->MaxSpikesPerFeature.GetData()==rows && dataset->MatrixData.GetData()==matrix &&
                dataset->StateGeneration.GetData()==2 && dataset->Iteration.GetData()==0 &&
                dataset->AdvanceSampleAfterBurst.GetData() && !dataset->LoopSamples.GetData(), "matrix readback");
        for (int s=0;s<n;++s)
            for (int j=0;j<f;++j)
                for (int k=0;k<rows;++k)
                    inputs<<s<<','<<j+1<<','<<k<<','<<dataset->MatrixData(s*rows+k,j)<<'\n';
    } else {
        require(learner->HistoricalCompatibility.GetData()==mode, "mode changed");
        for (int j=0;j<f;++j) inputs<<0<<','<<j+1<<",0,"<<gen[j]->Delay.GetData()<<'\n';
    }
    inputs.close();
    require(inputs.good(), "matrix write");
    for (auto g: gen) {
        require(g->TimeStep.GetData()==hz && g->PulseLength.GetData()==.001 &&
                g->FrequencyDeviation.GetData()==0. && !g->UsePatternOutput.GetData() &&
                !g->UseTransitSignal.GetData(), "generator settings");
    }
    std::ofstream consumed;
    if (mode<0) {
        consumed.open(base+".read.csv");
        consumed<<std::setprecision(17)<<"tick,line,read,pre\n";
        for (auto v: syn) {
            require(v->Input.IsConnected() && v->UsePulseSignal.GetData() &&
                    v->TimeStep.GetData()==hz && v->TypicalPulseDuration.GetData()==.001 &&
                    v->SecretionTC.GetData()==.001 && v->DissociationTC.GetData()==.001,
                    "effective receptor profile");
        }
    }
    std::ofstream out(base+".trace.csv");
    out<<std::setprecision(17)<<"tick,usec,line,level,synapse,iteration,label,state,before,start_s,next,end_s\n";
    for (int t=0;t<ticks;++t) {
        model->Calculate();
        require(!model->HasOperationFailureSince(marker), "model failure at "+std::to_string(t));
        require(mode<0 || !learner->IsNeedToTrain.GetData(), "unexpected training");
        const auto usec=env->GetTime().GetTime();
        require(usec==ULongTime(t)*1000000/hz, "clock");
        if (mode<0) require(dataset->WasPlaybackHandledBeforeChildren(), "phase");
        for (int j=0;j<f;++j) {
            require(gen[j]->Output.GetRows()==1 && gen[j]->Output.GetCols()==1, "source shape");
            const double level=gen[j]->Output(0,0);
            require(std::isfinite(level), "source level");
            out<<t<<','<<usec<<','<<j+1<<','<<level<<',';
            if (mode>=0) out<<",,,,,,,\n";
            else {
                require(syn[j]->Input.GetRows()==1 && syn[j]->Input.GetCols()==1, "synapse shape");
                const double v=syn[j]->Input(0,0);
                require(syn[j]->OutInCopy.GetRows()==1 && syn[j]->OutInCopy.GetCols()==1,"receptor readback");
                consumed<<t<<','<<j+1<<','<<syn[j]->OutInCopy(0,0)<<','<<syn[j]->GetPreOutputForAudit()<<'\n';
                require(std::isfinite(v), "synapse level");
                out<<v<<','<<dataset->Iteration.GetData()<<','<<dataset->CurrentClass.GetData()<<','
                   <<dataset->StateGeneration.GetData()<<','<<dataset->WasPlaybackHandledBeforeChildren()
                   <<','<<dataset->GetSampleStartTime()<<','<<dataset->GetNextSpikeIndex(j)
                   <<','<<dataset->GetOneShotEndTime(j)<<'\n';
            }
        }
        env->IncreaseModelTimeByStep();
    }
    out.close();
    require(out.good(), "trace write");
    if (mode<0) {
        consumed.close();
        require(consumed.good(), "receptor write");
    }
    gen.clear();
    syn.clear();
    if (mode<0) {
        neuron->BreakLinks();
        model->DelComponent("Neuron",false);
        model->DelComponent("Dataset",false);
        neuron->Free();
        dataset->Free();
    } else {
        learner=nullptr;
        model->BreakLinks();
    }
    model=nullptr;
    env->DestroyModel();
}
} // namespace

int main(int argc, char** argv) {
    try {
        require(argc==4, "usage: Uni01 cases.json case output_stem");
        std::locale::global(std::locale::classic());
        NmsdkTests::SetPulseLibTestExecutable(argv[0]);
        QFile file(QString::fromLocal8Bit(argv[1]));
        require(file.open(QIODevice::ReadOnly), "cases");
        auto rec=QJsonDocument::fromJson(file.readAll()).object().value(argv[2]).toObject();
        require(!rec.isEmpty(), "unknown case");
        run(rec,argv[3]);
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"U01 ERROR: "<<e.what()<<std::endl;
        return 1;
    }
}
