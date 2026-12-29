// Secondary replay of two onset collisions found in the complete scan.
// Fixed receiver D01, threshold held above all responses. No fitting.
#include "../WidthExperiment.h"
using namespace WidthExperiment;
int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    NmsdkTests::SetPulseLibTestExecutable(argv[0]);
    try {
        check(argc==2,"pass path to D01/design.txt");
        std::string design;
        std::ifstream in(argv[1]);
        check(bool(std::getline(in,design)),"read D01");
        const Waves pattern{Series{20,120,520},Series{60,320,520}};
        std::vector<Trial> trials;
        for(int x:{46,47,43,44}) {
            Waves w=pattern;
            w[0][1]=x;
            trials.push_back({"x"+std::to_string(x),w});
        }
        trials.push_back({"pulse",{Series{20},Series{20}}});
        std::ofstream trace("pairs.tsv");
        trace<<std::setprecision(17)<<"trial\ttick\ta\tb\tsa\tsb\tv\tout\n";
        for(int code:{0,12,16}) {
            Experiment model(trials,pattern,"V20",design,code/10.,true);
            for(int i=0;i<4;++i)
                model.record(i,1.,trace,"F"+std::to_string(code)+"_");
            check(model.design()==design,"constant D01");
        }
        trace.close();
        check(trace.good(),"pair trace");
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<e.what()<<std::endl;
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}
