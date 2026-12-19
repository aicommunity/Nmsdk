// Post-training readout only. Report the exact second-onset branch in trainAxon.
// No new stimuli, parameter search or access to the test set.
#include "AutonomousShortPacket.h"
#include <iomanip>
#include <iostream>
#include <string>

using namespace NMSDK::TimeLearner::ShortPacket;

int main(int argc, char** argv) {
    if (argc != 3) return 1;
    const Packet target{20, std::stoi(argv[1]), std::stoi(argv[2]), 520};
    const Panel p = panel(target);
    const Axon a;
    std::array<Spikes, 7> lines;
    int twin = 0;
    std::cout << std::setprecision(17) << "gain " << a.gain << " turnOn " << a.turnOn << '\n';
    for (int i = 0; i < 7; ++i) {
        lines[i] = stem(p[i], a);
        std::cout << i << " input " << p[i][1] << " " << p[i][2] << " rise";
        for (int k : lines[i].rise) std::cout << " " << k;
        std::cout << " fall";
        for (int k : lines[i].fall) std::cout << " " << k;
        std::cout << " secondLimit " << lines[i].secondLimit << '\n';
        if (i && lines[i].rise == lines[0].rise) {
            check(!twin, "multiple collisions");
            twin = i;
        }
    }
    std::cout << "collision " << twin << '\n';
    if (twin && twin != 2 && twin != 4) {
        const double edge = lines[p[twin][1] > target[1] ? twin : 0].secondLimit;
        double upper = .024;
        for (int i = 0; i < 7; ++i) {
            const double bound = stem(p[i], a, edge).nextLimit;
            std::cout << i << " nextLimit " << bound << '\n';
            upper = std::min(upper, bound);
        }
        std::cout << "edge " << edge << " upper " << upper << " edge-turnOn "
                  << edge-a.turnOn << " upper-edge " << upper-edge << '\n';
    }
    try {
        const auto fit = trainAxon(target, true);
        std::cout << "trained gain " << fit.gain << " turnOn " << fit.turnOn << '\n';
    } catch (const std::invalid_argument& error) {
        std::cout << "rejected " << error.what() << '\n';
    }
}
