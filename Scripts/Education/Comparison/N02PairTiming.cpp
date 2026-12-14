// Compare transmission policies with the same two independent Article2022 cells.
#include "N05Parameters.h"
#include <algorithm>
#include <array>

namespace {
using namespace N05;
struct Cell {
    Neuron state;
    std::vector<int> sources;
    std::array<double,3> input{};
    void load(int self, bool cuts) {
        Parameters p;
        readCell(&p);
        std::cin >> p.Nsyn;
        require(p.Nsyn>0 && p.Nsyn<=3);
        p.SynapseSites.resize(p.Nsyn);
        sources.resize(p.Nsyn);
        for(int i=0;i<p.Nsyn;++i) {
            std::cin >> p.SynapseSites[i] >> sources[i];
            require(std::cin.good() && (sources[i]==2 || sources[i]==1-self));
        }
        p.LocateConductanceCuts=cuts;
        require(state.reset(p));
    }
    void drive(double other,double pulse) {
        for(size_t j=0;j<sources.size();++j) input[j]=sources[j]==2?pulse:other;
    }
    double advance(Neuron &next,double span) const {
        require(next.step(span,input.data(),int(sources.size())));
        require(next.eventCount+(next.firstOff>=0.)<=1);
        return next.eventCount?next.first:next.firstOff;
    }
};
void run(int hz,int mode,int begin,int end) {
    require(hz>0 && begin>0 && end>begin && end<hz && mode>=0 && mode<=3);
    Cell a,b;
    a.load(0,mode==3);
    b.load(1,mode==3);
    Neuron pa,pb;
    double dt=1./hz;
    for(int tick=0;tick<hz;++tick) {
        double pulse=tick>=begin && tick<end?1.:0.;
        double edges[2]={-1.,-1.};
        double start=0.;
        for(int pass=0;start<dt;++pass) {
            require(pass<3);
            double span=dt-start;
            a.drive(b.state.level(),pulse);
            pa=a.state;
            double x=a.advance(pa,span);
            // 0: actual A-before-B schedule. 1: sample both at the left endpoint.
            b.drive(mode==0?pa.level():a.state.level(),pulse);
            pb=b.state;
            double y=b.advance(pb,span);
            // 2 and 3: a new level is visible to the other cell from its actual edge.
            double h=mode<2?span:std::min(x<0.?span:x,y<0.?span:y);
            require(h>0. && h<=span);
            auto save=[&](int i,double edge) {
                if(edge<0. || edge>h)return;
                require(edges[i]<0.);
                edges[i]=start+edge;
            };
            save(0,x);
            save(1,y);
            if(h==span) {
                std::swap(a.state,pa);
                std::swap(b.state,pb);
                break;
            }
            double beforeA=a.state.level(),beforeB=b.state.level();
            a.advance(a.state,h);
            b.advance(b.state,h);
            require((a.state.level()!=beforeA)==(x==h) && (b.state.level()!=beforeB)==(y==h));
            require(start+h>start);
            start+=h;
        }
        std::cout << a.state.voltage() << ' ' << b.state.voltage() << ' '
                  << a.state.level() << ' ' << b.state.level() << ' '
                  << edges[0] << ' ' << edges[1] << '\n';
    }
}
}
int main() try {
    int hz,mode,begin,end;
    std::cin >> hz >> mode >> begin >> end;
    N05::require(std::cin.good());
    std::cout << std::setprecision(17);
    run(hz,mode,begin,end);
    return 0;
} catch(const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
