// Diagnostic for N05. Replay a recorded input into one reference cell.
// No paired cells are connected here. Coupled network results come from UNet.
#include "../../../Libraries/Nmsdk-PulseLib/Core/Article2022.h"
#include <iostream>
#include <iomanip>
#include <string>
#include <stdexcept>
using namespace NMSDK::Article2022;

namespace {
void require(bool ok) {
    if(!ok) throw std::runtime_error("invalid single-cell replay");
}

struct Edge {
    int tick, site;
    double offset, value;
};

void run(const std::string &key) {
    int hz, ticks, size;
    Parameters p;
    std::cin >> hz >> ticks >> size
             >> p.Ns >> p.Nd >> p.Gain >> p.ModelVariant >> p.UseGeneratorInertia
             >> p.GeneratorTimeConstant >> p.PositiveRestPotential >> p.NegativeRestPotential
             >> p.ThresholdOn >> p.ThresholdOff >> p.FeedbackResistance >> p.FeedbackCoefficient
             >> p.SynapseResistance >> p.MembraneResistance >> p.MembraneCapacity
             >> p.SecretionTC >> p.DissociationTC >> p.UseAveragePotential
             >> p.UsePresynapticInhibition >> p.InhibitionCoeff >> p.ZeroInitialChannels;
    double ext, feedback;
    std::cin >> ext >> feedback;
    require(std::cin.good() && hz>0 && ticks>0 && size>0 && size<1000000 && feedback>=0);
    if(ext>0.) p.MaskInhibitionCoefficients={ext};
    if(feedback>0.) {
        p.Nsyn=2;
        p.SynapseSites={1,-1};
        p.MaskInhibitionCoefficients.push_back(feedback);
    }
    Neuron cell;
    require(cell.reset(p));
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

int main() {
    try {
        std::string key;
        std::cout << std::setprecision(17);
        while(std::cin>>key) run(key);
        return std::cin.eof()?0:1;
    } catch(const std::exception &e) {
        std::cerr << e.what() << '\n';
        return 2;
    }
}
