// U05.06 post hoc: verify the 42 distant responses of D05..D08 and replay
// exactly the same coordinates on the two adjusted shared-input networks.
#include "../WidthExperiment.h"
using namespace WidthExperiment;
int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    NmsdkTests::SetPulseLibTestExecutable(argv[0]);
    try {
        check(argc==3,"root and receiver");
        const std::string id=argv[2], scheme=id.substr(0,id.size()-2);
        check(scheme=="D" || scheme=="I12" || scheme=="I16","scheme");
        const std::string suffix=id.substr(scheme.size());
        check(suffix=="05" || suffix=="06" || suffix=="07" || suffix=="08","goal");
        const std::string dir=std::string(argv[1])+"/"+id+"/";
        std::ifstream saved(dir+"design.txt"), thresholds(dir+"threshold.tsv");
        std::string design;
        double fixed,lo,hi,theta;
        check(bool(std::getline(saved,design)) && bool(thresholds>>fixed>>lo>>hi>>theta),"input");
        if(theta==1.) {
            std::cout<<"NOT_ADMITTED "<<id<<std::endl;
        } else {
            check(theta>lo && theta<hi,"own K2");
            std::vector<Trial> trials;
            auto append=[&](int x,int y) {
                trials.push_back({"x"+std::to_string(x)+"y"+std::to_string(y),
                                  {Series{20,x,520},Series{60,y,520}}});
            };
            for(int x=478;x<=497;++x) append(x,499);
            for(int x=481;x<=493;++x) append(x,498);
            for(int y=482;y<=490;++y) append(499,y);
            check(trials.size()==42,"point count");
            trials.push_back({"pulse",{Series{20},Series{20}}});
            const double gain=scheme=="D"?0.:(scheme=="I12"?1.2:1.6);
            Experiment model(trials,trials.front().waves,"V20",design,gain,true);
            std::ofstream trace("replay.tsv");
            trace<<std::setprecision(17)<<"trial\ttick\ta\tb\tsa\tsb\tv\tout\n";
            for(int i=0;i<42;++i) model.record(i,theta,trace);
            check(model.design()==design,"constant design");
            trace.close();
            check(trace.good(),"replay write");
        }
        NmsdkTests::ShutdownEngineForPulseLibTests();
        std::cout<<"REPLAY_PASS "<<id<<std::endl;
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<e.what()<<std::endl;
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}
