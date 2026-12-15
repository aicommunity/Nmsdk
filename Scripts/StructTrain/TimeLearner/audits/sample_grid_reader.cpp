// Input: sync followed by two sets of origin, first, last, frequency, arrival,
// plateau_end. Run against the 36 accepted short20k archive pairs only.
#include "SampleTiming.h"
#include <iomanip>
#include <iostream>

int main() {
    using namespace NMSDK::TimeLearner;
    const auto rule=ParseSampleTiming("short20k/sample-grid-v1/1/10000",20000.,.00005);
    std::cout<<std::setprecision(17);
    for(unsigned i=0;i<36;++i) {
        double sync,x,y,c,d;
        SamplePlateau m{},a{};
        if(!(std::cin>>sync>>m.origin>>m.first>>m.last>>m.frequency>>x>>y
                          >>a.origin>>a.first>>a.last>>a.frequency>>c>>d))return 2;
        auto old=CompareTiming({},sync,x,y,{},c,d,{});
        auto current=CompareTiming(rule,sync,x,y,m,c,d,a);
        std::cout<<old.within<<" "<<current.within<<" "<<current.low<<" "<<current.high<<"\n";
    }
    return (std::cin>>std::ws).eof()?0:3;
}
