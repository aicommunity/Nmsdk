#pragma once

#include <cmath>
#include <cstddef>
#include <vector>

// The console saves the entire project at most once per poll. Each channel
// has its own model clock, which can restart or jump between polls.
class ModelTimeSaveSchedule
{
    struct Clock { double last = 0, deadline = 0; bool initialized = false; };
    double interval;
    std::vector<Clock> clocks;

public:
    explicit ModelTimeSaveSchedule(int seconds) : interval(seconds) {}

    bool observe(std::size_t channel, double seconds)
    {
        if (interval <= 0 || !std::isfinite(seconds) || seconds < 0)
            return false;
        if (channel >= clocks.size())
            clocks.resize(channel + 1);
        auto& clock = clocks[channel];
        if (!clock.initialized || seconds + 1e-9 < clock.last)
        {
            clock.initialized = true;
            clock.deadline = seconds + interval;
        }
        clock.last = seconds;
        if (seconds + 1e-9 < clock.deadline)
            return false;
        // A failed write must not cause retries every 500 ms.
        clock.deadline = seconds + interval;
        return true;
    }
};
