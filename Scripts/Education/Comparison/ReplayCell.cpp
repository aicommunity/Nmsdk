// Diagnostic for N05. Replay a recorded input into one reference cell.
// No paired cells are connected here. Coupled network results come from UNet.
#include "N05Parameters.h"

namespace {
using namespace N05;

struct Edge {
    int tick, site;
    double offset, value;
};

void run(const std::string &key, bool locateCuts) {
    int hz, ticks, size;
    std::cin >> hz >> ticks >> size;
    require(hz>0 && ticks>0 && size>0 && size<1000000);
    Parameters settings;
    Neuron cell=readCell(&settings);
    if(locateCuts) {
        settings.LocateConductanceCuts=true;
        require(cell.reset(settings));
    }
    const double dt=1./hz;
    std::vector<Edge> edges(size);
    for(auto &e:edges) {
        std::cin >> e.tick >> e.offset >> e.site >> e.value;
        require(!std::cin.fail() && e.tick>=0 && e.tick<ticks && e.offset>=0 && e.offset<dt
                && e.site>=0 && e.site<cell.inputs() && (e.value==0. || e.value==1.));
    }
    double drive[2]={};
    int j=0;
    std::cout << key;
    for(int tick=0;tick<ticks;++tick) {
        double at=0.;
        auto advance=[&](double end) {
            require(end>=at);
            if(end>at) {
                require(cell.step(end-at,drive,cell.inputs()) && cell.eventCount<=1);
                if(cell.first>=0.) std::cout << ' ' << double(tick)/hz+at+cell.first;
            }
            at=end;
        };
        while(j<size && edges[j].tick==tick) {
            const auto &e=edges[j++];
            advance(e.offset);
            require(drive[e.site]!=e.value);
            drive[e.site]=e.value;
        }
        advance(dt);
    }
    require(j==size);
    std::cout << '\n' << std::flush;
}
}

int main(int argc,char **argv) {
    try {
        const bool locateCuts=argc==2 && std::string(argv[1])=="--cuts";
        require(argc==1 || locateCuts);
        std::string key;
        std::cout << std::setprecision(17);
        while(std::cin>>key) run(key,locateCuts);
        return std::cin.eof()?0:1;
    } catch(const std::exception &e) {
        std::cerr << e.what() << '\n';
        return 2;
    }
}
