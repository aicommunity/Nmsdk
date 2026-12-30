#include <bitset>
#include <initializer_list>

namespace {
constexpr int positions = 105;
}

// One-shot delay line for the test bench. Only the latch is read at trigger.
// Simultaneous start and stop select tap zero. Reset wins all ties.
extern "C" int capture(int first, int last, int reset, int trigger) {
    if (first < -1 || last < -1 || reset < -1 || trigger < 0) return -1;
    std::bitset<positions> moving, latched;
    int tick = 0;
    for (;;) {
        if (tick == first) moving.set(0);
        if (tick == last) latched = moving;
        if (tick == reset) {
            moving.reset();
            latched.reset();
        }
        if (tick == trigger) break;
        if (moving.any()) {
            moving <<= 1;
            ++tick;
        } else {
            // With an empty line the latch is constant until the next event.
            int next = trigger;
            for (int event : {first, last, reset})
                if (tick < event && event < next) next = event;
            tick = next;
        }
    }
    for (int tap = 0; tap < positions; ++tap)
        if (latched.test(tap)) return tap;
    return -1;
}

#ifdef CHECK_REGISTER
#include <iostream>
int main() {
    for (int first : {0, 17, 513}) {
        for (int gap = 0; gap <= 115; ++gap) {
            const int last = first + gap;
            const int trigger = last + 250;
            const int expected = gap < positions ? gap : -1;
            if (capture(first, last, -1, last) != expected ||
                capture(first, last, -1, trigger) != expected ||
                capture(first, last, trigger + 1, trigger) != expected ||
                capture(first, last, first, trigger) != -1 ||
                capture(first, last, first + gap / 2, trigger) != -1 ||
                capture(first, last, last, trigger) != -1 ||
                capture(first, last, last + 1, trigger) != -1 ||
                capture(first, last, trigger, trigger) != -1 ||
                capture(first, last, last, last) != -1 ||
                capture(first, last, -1, last - 1) != -1 ||
                capture(-1, last, -1, trigger) != -1 ||
                capture(first, -1, -1, trigger) != -1 ||
                capture(-1, -1, -1, trigger) != -1 ||
                (first > 0 && capture(first, last, first - 1, trigger) != expected))
                return 1;
        }
    }
    if (capture(9, 8, -1, 20) != -1 || capture(0, 8, -2, 20) != -1 ||
        capture(-2, 8, -1, 20) != -1 || capture(0, -2, -1, 20) != -1 ||
        capture(0, 8, -1, -1) != -1)
        return 1;
    std::cout << "Register taps, shifts, latching, resets and missing events OK\n";
}
#endif
