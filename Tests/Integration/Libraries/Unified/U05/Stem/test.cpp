// U05.05: independent addressed inputs with a shared regenerative stage per input.
#include "NToleranceThresholdLearner.h"
#include "../WidthExperiment.h"

using namespace WidthExperiment;
namespace {
const int cycle[][5]={{120,320,220,420,120},{168,378,268,438,168},
    {104,301,191,477,104},{139,352,229,459,139}};

Waves sample(int i,bool swap=false,int shift=0) {
    int a=cycle[i/4][i%4],b=cycle[i/4][i%4+1];
    if (swap) std::swap(a,b);
    return {Series{20+shift,a+shift,520+shift},Series{60+shift,b+shift,520+shift}};
}

std::vector<Trial> stimuli(int i) {
    const auto w=sample(i);
    std::vector<Trial> rows{{"quiet",{}},{"lineA",{w[0],{}}},{"lineB",{Series{},w[1]}}};
    for (int j=0;j<2;++j) for (int t=0;t<3;++t) {
        auto copy=w;
        copy[j].erase(copy[j].begin()+t);
        rows.push_back({"drop"+std::to_string(3*j+t+1),copy});
    }
    for (int k=i/4*4;k<i/4*4+4;++k) for (bool swap:{false,true})
        rows.push_back({std::string(swap?"refN":"refP")+std::to_string(k+1),sample(k,swap)});
    rows.push_back({"shiftP"+std::to_string(i+1),sample(i,false,37)});
    int q=0;
    for (auto xy:{Series{41,81},Series{50,90},Series{490,490},Series{499,499}}) {
        auto shifted=w;
        for(int j=0;j<2;++j) shifted[j][1]=xy[j];
        rows.push_back({"edge"+std::to_string(++q),shifted});
    }
    check(rows.size()==22,"corner offset");
    for (int k=i/4*4;k<i/4*4+4;++k) for (int dx:{-20,20}) for (int dy:{-20,20}) {
        auto shifted=sample(k);
        shifted[0][1]+=dx;
        shifted[1][1]+=dy;
        rows.push_back({"corner"+std::to_string(k+1)+"_"+(dx<0?"m":"p")+(dy<0?"m":"p"),shifted});
    }
    check(rows.size()==38,"evaluation rows");
    rows.push_back({"pulse",{Series{20},Series{20}}});
    return rows;
}

using Stem=NActiveStemLearner;
using Calibrator=NToleranceThresholdLearner;
void testContract() {
    const std::vector<Stem::Path> p{{12,400,25,2,302},{12,0,1,1,1}};
    const Stem::Trains in{{12,{120,520}}};
    auto a=Stem::Fit(p,in,{{12,{127,530}}});
    check(a.admitted && a.paths[0].relays==305 && a.paths[1].relays==1 && a.offset==10,"alignment");
    check(!Stem::Fit(p,in,{{12,{127}}}).admitted,"lost event");
    check(!Stem::Fit(p,in,{{12,{118,522}}}).admitted,"noncausal");
    check(!Stem::Fit(p,in,{{12,{520,522}}}).admitted,"event association");
    check(!Stem::Fit(p,in,{{12,{121,1000}}}).admitted,"delay budget");
}

void scan(const std::string& code) {
    const double gain=code=="12"?1.2:1.6;
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();
    auto env=core.environment;
    if (auto log=env->GetLogger()) {
        log->SetDebugMode(false);
        log->SetDebugSysEventsMask(0);
    }
    env->DestroyModel();
    env->SetUseIndTimeStepFlag(false);
    env->GetTime().SetTime(ULongTime(0));
    check(env->CreateModel("NModel"),"scan model");
    auto model=dynamic_pointer_cast<UNet>(env->GetModel());
    model->SetGlobalTimeStep(hz);
    auto dataset=dynamic_pointer_cast<NDatasetMatrix>(core.storage->TakeObject("NDatasetMatrix"));
    check(bool(dataset),"scan dataset");
    const int count=878;
    MDMatrix<double> matrix;
    matrix.Assign(3*count,1,-1.);
    MDMatrix<int> labels;
    labels.Assign(1,count,1);
    std::vector<Series> waves;
    for(int start:{20,60}) for(int m=start+21;m<=499;++m) {
        const int row=int(waves.size());
        waves.push_back({start,m,520});
        int j=0;
        double prior=0.;
        for(int t:waves.back()) {
            const double time=t/double(hz);
            matrix(3*row+j++,0)=time-prior;
            prior=time;
        }
    }
    check(waves.size()==count,"scan size");
    dataset->Name="Dataset";
    dataset->SetEnvironment(env);
    dataset->SetGlobalTimeStep(hz);
    dataset->NumSamples=count;
    dataset->NumFeatures=1;
    dataset->MaxSpikesPerFeature=3;
    dataset->MatrixData=matrix;
    dataset->MatrixClasses=labels;
    dataset->Delay=.1;
    dataset->AdvanceSampleAfterBurst=true;
    dataset->LoopSamples=false;
    dataset->Iteration=0;
    dataset->StateGeneration=2;
    UEPtr<UContainer> data=dataset;
    check(model->AddComponent(data)!=ForbiddenId,"scan attach");
    auto stem=Stem::Create(*model,"Stem",gain);
    model->Init();
    auto src=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
    check(bool(src),"scan generator");
    src->PulseLength=.001;
    src->Amplitude=1.;
    src->FrequencyDeviation=0.;
    int slot=0;
    check(src->Connect(dynamic_pointer_cast<UConnector>(stem),"Output","Input",slot),"scan link");
    model->Build();
    initTree(model);
    check(model->Reset(),"scan reset");
    Stem::Verify(stem,gain);
    std::ofstream f("stem"+code+".tsv");
    f<<"address\tmiddle\tbits\n";
    for(int r=0;r<count;++r) {
        env->GetTime().SetTime(ULongTime(0));
        dataset->Iteration=r;
        dataset->StateGeneration=2;
        check(model->Reset(),"cold scan");
        const auto mark=model->OperationFailureSequence();
        f<<(waves[r][0]==20?12:73)<<'\t'<<waves[r][1]<<'\t';
        for(int t=0;t<nTicks;++t) {
            model->Calculate();
            const auto v=stem->Output(0,0);
            bool on=false;
            for(int k:waves[r]) if(t>=k && t<k+20) on=true;
            check(!model->HasOperationFailureSince(mark) && src->Output(0,0)==double(on) &&
                  stem->Input(0,0)==double(on) && (v==0. || v==1.),"scan levels");
            f<<(v?'1':'0');
            env->IncreaseModelTimeByStep();
        }
        f<<'\n';
        if(r%100==0) std::cout<<r<<std::endl;
    }
    f.close();
    check(f.good(),"scan write");
    model->BreakLinks();
    env->DestroyModel();
    std::cout<<"SCAN_PASS "<<code<<std::endl;
}

std::string readDesign(const std::string& root) {
    std::ifstream in(root+"design.txt");
    std::string saved;
    check(bool(std::getline(in,saved)) && !saved.empty(),"saved geometry");
    return saved;
}
Stem::Trains trains(const Waves& w) {return {{12,w[0]},{73,w[1]}};}

void run(const std::string& id) {
    check(id.size()==3 || id.size()==5,"model id");
    const auto suffix=id.substr(id.size()-2), scheme=id.substr(0,id.size()-2);
    check(scheme=="D" || scheme=="S12" || scheme=="S16" || scheme=="R12" || scheme=="R16","scheme");
    const int i=std::stoi(suffix)-1;
    check(i>=0 && i<16,"id");
    const auto dir="../D"+suffix+"/";
    const bool direct=scheme=="D", fitted=scheme.front()=='R';
    const double gain=direct?0.:(scheme.back()=='2'?1.2:1.6);
    constexpr int firstTest=9,total=38;
    const int own=firstTest+2*(i%4), firstCorner=22+4*(i%4);
    const auto waves=sample(i);
    std::string design=direct?"":readDesign(dir);
    Stem::Result fit;
    std::vector<Stem::Path> old;
    if(fitted) {
        Experiment probe(stimuli(i),waves,"V20",design,gain,true);
        std::ofstream f("adapt.tsv");
        f<<std::setprecision(17);
        const auto response=probe.record(own,1.,f);
        f.close();
        check(f.good(),"adapt write");
        old=probe.paths();
        fit=Stem::Fit(old,trains(waves),trains(response.fronts));
        std::ofstream log("alignment.tsv");
        log<<int(fit.admitted)<<'\t'<<fit.offset;
        for(int v:fit.shifts) log<<'\t'<<v;
        log<<'\n';
        log.close();
        check(log.good(),"compensation decision");
        if(!fit.admitted) {
            probe.save();
            std::ofstream rejected("threshold.tsv");
            rejected<<"1\t0\t0\t1\n";
            rejected.close();
            check(rejected.good(),"rejection");
            std::cout<<"STEM_REFUSED "<<id<<std::endl;
            return;
        }
        design=fit.design;
    }
    {
        Experiment exp(stimuli(i),waves,"V20",design,gain,true);
        if(direct) exp.grow("V20");
        const auto saved=exp.design();
        exp.save();
        std::ofstream trace("trace.tsv");
        trace<<std::setprecision(17)<<"trial\ttick\ta\tb\tsa\tsb\tv\tout\n";
        const auto positive=exp.record(own,1.,trace);
        if(fitted) {
            auto again=Stem::Fit(old,trains(waves),trains(positive.fronts));
            check(again.admitted && again.design==saved && exp.paths()==fit.paths,"replay correction");
            for(size_t j=0;j<old.size();++j)
                check(fit.shifts[j]+exp.paths()[j].relays==old[j].relays+fit.offset,"arrival");
        }
        const double upper=positive.peak(520,1021);
        double lower=std::max(positive.peak(0,520),positive.peak(1021));
        for (int k=0;k<3;++k) lower=std::max(lower,exp.record(k,1.,trace).peak());
        NOmissionThresholdLearner omissions(6,lower,upper);
        for (int event=0;event<6;++event)
            omissions.ObserveOmission(event,exp.record(event+3,1.,trace).peak());
        const auto k1=omissions.Finish();
        Calibrator calibration(4,k1.lower,k1.upper);
        for (int k=0;k<4;++k) {
            const auto corner=exp.record(firstCorner+k,1.,trace);
            calibration.ObservePositive(k,corner.peak(520,1021),
                                        std::max(corner.peak(0,520),corner.peak(1021)));
        }
        const auto k2=calibration.Finish().capped;
        const double calibrated=k2.admitted?k2.threshold:1.;
        double fixed=calibrated;
        if(!direct) {
            std::ifstream in(dir+"threshold.tsv");
            check(bool(in>>fixed) && fixed>0 && fixed<=1.,"original threshold");
        }
        std::ofstream scale("threshold.tsv");
        scale<<std::setprecision(17)<<fixed<<'\t'<<k2.lower<<'\t'<<k2.upper<<'\t'<<calibrated<<'\n';
        scale.close();
        check(scale.good(),"threshold write");
        for (int k=firstTest;k<total;++k)
            if (k!=own && (k<firstCorner || k>=firstCorner+4)) exp.record(k,1.,trace);
        for (int k=firstTest;k<total;++k) if(fixed<1.) exp.record(k,fixed,trace,"f_");
        for (int k=firstTest;k<total;++k) if(calibrated<1.) exp.record(k,calibrated,trace,"k_");
        trace.close();
        check(trace.good() && saved==exp.design(),"trace or geometry");
        exp.inspect();
    }
    {
        Experiment fresh(stimuli(i),waves,"V20",readDesign(""),gain,true);
        std::ofstream cold("cold.tsv");
        cold<<std::setprecision(17);
        fresh.record(own,1.,cold);
        cold.close();
        check(cold.good(),"cold write");
    }
    std::cout<<"STEM_PASS "<<id<<std::endl;
}
} // namespace
int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    NmsdkTests::SetPulseLibTestExecutable(argv[0]);
    try {
        check(argc==2,"expected ID");
        testContract();
        const std::string id=argv[1];
        if(id=="scan12" || id=="scan16") scan(id.substr(4));
        else run(id);
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"STEM ERROR "<<e.what()<<std::endl;
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}
