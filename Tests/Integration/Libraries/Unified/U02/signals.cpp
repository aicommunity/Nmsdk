// Read recorded fronts and proposed geometries. No optimisation or learning here.
#include "PacketBaselines.h"
#include <iostream>
#include <iomanip>
#include <string>

namespace S = NMSDK::TimeLearner::ShortPacket;
namespace L = S::Limits;
int main() {
    std::string source;
    int pass, axon, n;
    double threshold;
    std::cout << std::setprecision(17);
    while (std::cin >> source >> pass >> axon >> threshold >> n) {
        S::Baseline::Model m;
        S::Packet target{}, sites{};
        for (auto& i:sites) std::cin >> i;
        for (auto& i:target) std::cin >> i;
        S::check(S::valid(target) && n>0 && n<=64, "invalid header");
        m.dendrite = !axon;
        if (axon) m.a.delays = sites;
        else {
            m.b.extension = sites[0];
            m.b.length = sites[1];
            m.b.site = sites[2];
            S::check(sites[3]==1, "proximal site");
        }
        L::Calibration bounds;
        std::cout << source << ' ' << pass;
        for (int j=0; j<n; ++j) {
            S::Packet e{};
            for (auto& i:e) std::cin >> i;
            S::check(std::cin.good() && S::valid(e), "invalid observation");
            const auto v = S::Baseline::signal(m, e, S::DevelopmentSamples);
            if (pass==-2) {
                const auto it = std::find_if(v.begin(),v.end(),[&](double x){return x>=threshold;});
                std::cout << ' ' << (it==v.end() ? -1 : int(it-v.begin()));
            } else {
                S::observeLabelled(bounds,j,L::label(target,e,L::Rule::Tolerant),v);
            }
        }
        if (pass!=-2) {
            const double a=bounds.high, b=bounds.low;
            S::check(std::isfinite(a) && std::isfinite(b) && a+b>0,"invalid bounds");
            std::cout << ' ' << a << ' ' << b << ' ' << (a-b)/(a+b);
        }
        std::cout << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
