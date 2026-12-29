// U03. This runner supplies recorded events, never an answer key to the component.
#include "NMultiInputPatternLearner.h"
#include "NDatasetMatrix.h"
#include "ConsoleLikeInit.h"
#include <fstream>
#include <iostream>
#include <string>
#include <iomanip>
#include <cmath>

using namespace RDK;
using namespace NMSDK;
using Learner=NMultiInputPatternLearner;
using namespace NMSDK::MultiInput;

namespace {
void check(bool value,const std::string& msg) {
    if (!value) throw std::runtime_error(msg);
}
template<class F> void rejected(F fn) {
    try { fn(); }
    catch (const std::invalid_argument&) { return; }
    throw std::runtime_error("invalid input accepted");
}
void initTree(const UEPtr<UContainer>& node) {
    if (!node->IsInit()) node->Init();
    check(node->IsInit(),"init tree");
    for (int i=0;i<node->GetNumComponents();++i) initTree(node->GetComponentByIndex(i));
}
struct Session {
    UEPtr<UEnvironment> env;
    UEPtr<UNet> model;
    UEPtr<UStorage> storage;
    int hz;
    Session(int frequency): hz(frequency) {
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();
        env=core.environment;
        storage=core.storage;
        if (auto log=env->GetLogger()) {
            log->SetDebugMode(false);
            log->SetDebugSysEventsMask(0);
        }
        env->DestroyModel();
        env->SetUseIndTimeStepFlag(false);
        env->SetMinInterstepsInterval(0);
        env->SetMaxCalcTime(0);
        env->GetTime().SetTime(ULongTime(0));
        check(env->CreateModel("NModel"),"create NModel");
        model=dynamic_pointer_cast<UNet>(env->GetModel());
        check(bool(model),"model");
        model->SetGlobalTimeStep(hz);
    }
    template<class T> UEPtr<T> add(const std::string& image,const std::string& name) {
        auto typed=dynamic_pointer_cast<T>(storage->TakeObject(image));
        check(bool(typed),"missing registration "+image);
        typed->Name=name;
        typed->SetEnvironment(env);
        typed->SetGlobalTimeStep(hz);
        UEPtr<UContainer> node=typed;
        check(model->AddComponent(node)!=ForbiddenId,"attach "+image);
        return typed;
    }
    UEPtr<Learner> learner(const std::string& name="Multi") {
        return add<Learner>("NMultiInputPatternLearner",name);
    }
    void start() {
        model->Build();
        initTree(model);
        env->GetTime().SetTime(ULongTime(0));
        check(model->Reset(),"reset");
        env->GetTime().SetTime(ULongTime(0));
    }
    ~Session() {
        if (model) model->BreakLinks();
        model=nullptr;
        env->DestroyModel();
    }
};

Pattern readPacket(std::istream& source) {
    Line line{41,Availability::Observed,{}};
    for (int i=0;i<4;++i) {
        int tick;
        check(bool(source>>tick),"packet data");
        line.events.push_back({tick,20,tick/20000.});
    }
    return {20000,1600,{line}};
}

void packets(const char* input,const char* output) {
    std::ifstream src(input);
    std::ofstream dst(output);
    check(src.good() && dst.good(),"packet files");
    dst<<std::setprecision(17);
    Session s(20000);
    auto c=s.learner();
    auto restored=s.learner("Second");
    s.start();
    int id,axon,pair,groups,ntrain,ncal,ntest;
    int count=0;
    while (src>>id>>axon>>pair>>groups>>ntrain>>ncal>>ntest) {
        check(id==++count && ntrain>0 && ncal>0 && ntest==42,"packet index");
        std::vector<Labelled> train,cal;
        for (int i=0;i<ntrain+ncal;++i) {
            int label;
            check(bool(src>>label) && (label==0 || label==1),"label");
            (i<ntrain?train:cal).push_back({readPacket(src),label==1});
        }
        const auto m=c->LearnPackets(train,cal,axon!=0,pair!=0,groups!=0);
        dst<<id<<' '<<m.ready<<' '<<m.passes<<' '<<m.high<<' '<<m.low<<' '<<m.threshold;
        for (int site : m.sites) dst<<' '<<site;
        if (m.ready) restored->Restore(c->LearnedStructure.GetData());
        else check(c->LearnedStructure.GetData().empty(),"stale model after refusal");
        for (int j=0;j<ntest;++j) {
            const auto test=readPacket(src);
            if (!m.ready) {
                rejected([&]{c->FirstResponse(test);});
                continue;
            }
            const int tick=c->FirstResponse(test);
            check(tick==restored->FirstResponse(test),"packet round trip");
            dst<<' '<<tick;
        }
        dst<<std::endl;
        check(dst.good(),"write packet");
    }
    check(src.eof() && count==96,"packet coverage");
    std::cout<<"packet runs "<<count<<std::endl;
}

void graph(const UEPtr<NNeuronLearner>& child,const std::vector<int>& d,const std::vector<int>& n) {
    check(child->DendriteLength.GetData()==d && child->NumSynapse.GetData()==n,"D/S");
    auto neuron=child->GetComponentL<NPulseNeuron>("Neuron",true);
    check(bool(neuron),"missing neuron");
    for (int i=0;i<5;++i) {
        const std::string base="Dendrite"+std::to_string(i+1)+"_";
        check(!neuron->GetComponentL<NPulseMembrane>(base+std::to_string(d[i]+1),true),"long branch");
        for (int j=1;j<=d[i];++j) {
            auto seg=neuron->GetComponentL<NPulseMembrane>(base+std::to_string(j),true);
            check(bool(seg) && seg->NumExcitatorySynapses.GetData()==(j==d[i]?n[i]:1),"wrong contacts");
            auto channel=seg->GetComponentL<NPulseChannel>("ExcChannel",true);
            check(bool(channel) && channel->Resistance.GetData()==1e7 && channel->Capacity.GetData()==1e-9,
                  "channel");
        }
    }
}

void iris(const char* path,int part,int parts) {
    check(part>=0 && part<parts && parts<=39,"shard index");
    std::ifstream src(path);
    check(src.good(),"iris path");
    int idx,mode,n,count=0;
    std::string key;
    while (src>>idx) {
        check(bool(std::operator>>(src,key)>>mode),"iris key");
        check(idx==count++,"iris index");
        std::vector<double> x(5);
        std::vector<int> ticks(5),d(5),syn(5);
        for (auto& v:x) src>>v;
        for (auto* values:{&ticks,&d,&syn}) for (auto& v:*values) src>>v;
        double deviation;
        check(bool(src>>n>>deviation),"iris record");
        if (idx%parts!=part) continue;
        std::cerr<<"iris "<<idx<<' '<<key<<' '<<mode<<std::endl;
        Pattern p{2000,640,{}};
        for (int j=4;j>=0;--j) p.lines.push_back({j+1,Availability::Observed,{{ticks[j],2,x[j]}}});
        Session s(2000);
        auto parent=s.learner();
        if (idx==0) {
            auto wrong=p;
            wrong.lines[0].events[0].tick=600;
            rejected([&]{parent->ConfigureAlignment(wrong,mode);});
        }
        auto child=parent->ConfigureAlignment(p,mode);
        s.start();
        check(child->IsReady() && child->GetTimeStep()==2000,"learner readiness");
        const auto marker=s.model->OperationFailureSequence();
        graph(child,std::vector<int>(5,1),std::vector<int>(5,1));
        std::vector<UEPtr<NPulseGeneratorTransit>> gen;
        for (int k=1;k<=5;++k) {
            auto g=child->GetComponentL<NPulseGeneratorTransit>("Source"+std::to_string(k),true);
            check(bool(g),"source");
            gen.push_back(g);
        }
        std::vector<double> current(5,0.),last;
        auto initial=child->CompletedPresentations(),completed=initial;
        int step=0;
        while (child->IsNeedToTrain.GetData()) {
            check(completed-initial<150 && step<201000,"iteration limit");
            check(s.env->Calculate() && !s.model->HasOperationFailureSince(marker),"calculate");
            for (int j=0;j<5;++j) {
                const int t=step%1333;
                const double expected=t>=ticks[j] && t<ticks[j]+2 ? 1. : 0.;
                check(gen[j]->Output(0,0)==expected,"level "+std::to_string(step)+" line "+std::to_string(j+1));
                current[j]=std::max(current[j],child->SomaNeuronAmplitude(j+1,0));
            }
            ++step;
            if (child->CompletedPresentations()!=completed) {
                check(child->CompletedPresentations()==completed+1,"skipped presentation");
                ++completed;
                last=current;
                current.assign(5,0.);
            }
        }
        check(int(completed-initial)==n && !last.empty() && last.back()>0,"presentations");
        graph(child,d,syn);
        double worst=0.;
        for (auto a:last) worst=std::max(worst,std::abs(a/last.back()-1.)*100.);
        check(std::abs(worst-deviation)<=.01,"amplitude");
        std::cout<<"U03_PASS "<<idx<<' '<<completed-initial<<std::endl;
    }
    check(src.eof() && count==39,"iris coverage");
}
#include "general.inc"
}

int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    NmsdkTests::SetPulseLibTestExecutable(argv[0]);
    try {
        if (argc==5 && std::string(argv[1])=="iris") iris(argv[2],std::stoi(argv[3]),std::stoi(argv[4]));
        else if (argc==4 && std::string(argv[1])=="packet") packets(argv[2],argv[3]);
        else if (argc==2 && std::string(argv[1])=="general") general();
        else throw std::invalid_argument("expected general, packet INPUT OUTPUT or iris INPUT PART PARTS");
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"U03 ERROR "<<e.what()<<std::endl;
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}
