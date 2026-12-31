#include "../PulseShape.h"
#include <cstdint>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <vector>

using NMSDK::PulseShape;

static void check(bool accepted, const char* message) {
    if (!accepted) throw std::runtime_error(message);
}

// Generate the reference by painting whole intervals on a blank signal.
// No remainder operator, no production method for determining the pulse edges.
static void compare(const PulseShape& shape) {
    constexpr int n = 97;
    double reference[n]{};
    for (int begin = shape.start; begin < n; begin += shape.period)
        for (int i = 0; i < shape.width && begin + i < n; ++i)
            reference[begin + i] = shape.amplitude;
    for (int tick = 0; tick < n; ++tick) {
        double value = -1.;
        check(shape.sample(tick, value) && value == reference[tick], "different sample");
    }
}

int main() try {
    int cases = 0;
    for (int start : {0, 1, 2, 33, 99})
        for (int period = 1; period <= 16; ++period)
            for (int width = 1; width <= period; ++width)
                for (double amplitude : {0., .25, .75, 1.}) {
                    compare({start, width, period, amplitude});
                    ++cases;
                }
    const auto infinity = std::numeric_limits<double>::infinity();
    const auto high = (std::numeric_limits<int>::max)();
    const auto nan = std::numeric_limits<double>::quiet_NaN();
    const std::vector<PulseShape> bad{
        {-1, 1, 2, 1.}, {1, 1, 0, 1.}, {1, 0, 2, 1.}, {1, 3, 2, 1.},
        {0, 1, -1, 0.}, {0, -1, 1, 0.}, {0, 1, 1, -.1}, {0, 1, 1, 1.1},
        {0, 1, 1, infinity}, {0, 1, 1, -infinity}, {0, 1, 1, nan},
        {0, high, high - 1, 1.}, {0, 1, 1, std::nextafter(1., infinity)},
        {0, 1, 1, std::nextafter(0., -infinity)}};
    for (const auto& shape : bad) {
        double value = 99.;
        check(shape.error() && !shape.sample(0, value) && value == 0., "invalid parameter accepted");
    }
    const auto last = (std::numeric_limits<std::uint64_t>::max)();
    double out = 0.;
    const PulseShape large{1, 1, 2, 1.};
    check(large.sample(last, out) && out == 1., "high tick");
    check(large.sample(last - 1, out) && out == 0., "preceding tick");
    const PulseShape delayed{high, 1, high, 1.};
    const auto first = static_cast<std::uint64_t>(high);
    check(delayed.sample(first - 1, out) && out == 0., "before large delay");
    check(delayed.sample(first, out) && out == 1., "large delay");
    check(delayed.sample(first + 1, out) && out == 0., "width one");
    check(delayed.sample(2 * first, out) && out == 1., "large period");
    const PulseShape continuous{high, high, high, .75};
    check(continuous.sample(2 * first, out) && out == .75, "adjacent intervals");
    std::cout << cases << " signals of 97 samples, " << bad.size() << " invalid shapes, seven large ticks\n";
    return 0;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
