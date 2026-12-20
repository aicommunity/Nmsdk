// Reconstruct the common segment and four fixed paths after the blind run.
// These equations are used only for the C18 fits with nominal synapses.
#include "AutonomousShortPacket.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Axon a;
    for (auto& n : a.delays) check(bool(std::cin >> n) && n > 0, "length");
    check(bool(std::cin >> a.gain >> a.turnOn >> a.threshold) && a.threshold > 0, "settings");
    std::cout << std::setprecision(17);
    Packet q{};
    while (std::cin >> q[0]) {
        for (int k = 1; k < 4; ++k) check(bool(std::cin >> q[k]), "input");
        check(valid(q), "packet");
        auto s = stem(q, a);
        auto v = soma(s.rise, a.delays);
        auto it = std::find_if(v.begin(), v.end(), [&](double x){return x >= a.threshold;});
        std::cout << (it == v.end() ? -1 : int(it - v.begin())) << ' ' << v[peak(v)];
        for (int n : s.rise) std::cout << ' ' << n;
        for (int n : s.fall) std::cout << ' ' << n;
        std::cout << '\n';
    }
}
