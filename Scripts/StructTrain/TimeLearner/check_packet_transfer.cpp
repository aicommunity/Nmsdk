// Evaluate a fixed Packet25 configuration on an open panel without a firing threshold.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;

int main() {
    Branch b;
    Axon a;
    char method;
    if (!(std::cin >> method)) return 1;
    if (method == 'D') {
        if (!(std::cin >> b.length >> b.site >> b.contacts >> b.resistance
              >> b.sharedResistance >> b.middle >> b.distal)) return 2;
    } else if (method == 'A') {
        if (!(std::cin >> a.gain >> a.turnOn)) return 3;
        for (auto &dt : a.delays) if (!(std::cin >> dt)) return 4;
    } else return 5;
    std::cout << std::setprecision(17);
    auto evaluate = [&](Packet t) {
        const auto v = method == 'D' ? response(b, transmitter(t, Samples))
                                     : soma(stem(t, a).rise, a.delays);
        const int e = peak(v, 0, 520), l = peak(v, 520);
        std::cout << t[1] << ' ' << t[2] << ' ' << e << ' ' << v[e]
                  << ' ' << l << ' ' << v[l] << '\n';
    };
    Packet t;
    for (int i=0; i<17; ++i) {
        Packet q;
        for (auto &tick : q) if (!(std::cin >> tick)) return 6;
        if (!valid(q)) return 7;
        if (i==0) t=q;
        evaluate(q);
    }
    const auto p=stabilityPanel(t);
    for (int i=1; i<8; ++i) evaluate(p[i]);
    if (method=='D') {
        evaluate(earlyMaximum(p[6], b));
        t[3]=Samples+1;
        evaluate(t);
    }
}
