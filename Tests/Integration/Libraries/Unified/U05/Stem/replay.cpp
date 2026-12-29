// Post hoc native replay of all 17 distant responses of quartet D09..D12.
// The list is fixed by the already computed D map, without further training.
#include "../WidthExperiment.h"
using namespace WidthExperiment;
int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    NmsdkTests::SetPulseLibTestExecutable(argv[0]);
    try {
        check(argc==2 || argc==3,"pass path to series05 and optional scheme");
        const std::string scheme=argc==3?argv[2]:"D";
        check(scheme=="D" || scheme=="R12" || scheme=="R16" || scheme=="S12" || scheme=="S16","scheme");
        double gain=scheme=="D"?0.:(scheme.back()=='2'?1.2:1.6);
        std::vector<Trial> trials;
        for(int x=477;x<=490;++x) for(int y=498;y<=499;++y) {
            if(y==498 && (x<482 || x>484)) continue;
            const Waves w{Series{20,x,520},Series{60,y,520}};
            trials.push_back({"x"+std::to_string(x)+"y"+std::to_string(y),w});
        }
        check(trials.size()==17,"coordinate count");
        trials.push_back({"pulse",{Series{20},Series{20}}});
        for(std::string suffix:{"09","10","11","12"}) {
            const auto key=scheme+suffix;
            const std::string root=std::string(argv[1])+"/"+key+"/";
            std::string design;
            std::ifstream in(root+"design.txt"), thresholds(root+"threshold.tsv");
            double fixed,lo,hi,theta=0.;
            check(bool(std::getline(in,design)) && bool(thresholds>>fixed>>lo>>hi>>theta) && theta>0,"replay inputs");
            if (theta==1. && hi<=lo) {
                std::cout<<"NOT_ADMITTED "<<key<<std::endl;
                continue;
            }
            check(theta<1. && lo<theta && theta<=hi,"invalid K2 interval");
            Experiment model(trials,trials.front().waves,"V20",design,gain,true);
            std::ofstream trace(key+".tsv");
            trace<<std::setprecision(17)<<"trial\ttick\ta\tb\tsa\tsb\tv\tout\n";
            for(int i=0;i<17;++i) model.record(i,theta,trace);
            check(model.design()==design,"constant geometry");
            trace.close();
            check(trace.good(),"replay write");
        }
        NmsdkTests::ShutdownEngineForPulseLibTests();
        std::cout<<"REPLAY_PASS"<<std::endl;
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<e.what()<<std::endl;
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}
