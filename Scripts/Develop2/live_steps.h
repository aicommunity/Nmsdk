#pragma once
#include "../Education/Comparison/live_control.h"

namespace live {
inline int verifySteps(Control& c)
{
    using Result = RDK::UEngineControl::ModelStepResult;
    if (!c.GetEngineThread(0) || !c.GetEngineThread(1)) return 30;
    auto& a = *static_cast<Thread*>(c.GetEngineThread(0));
    auto& b = *static_cast<Thread*>(c.GetEngineThread(1));
    const bool fractional = RDK::GetEnvironmentLock(0)->GetTime().GetFractionalModelTime();
    const int hz = fractional ? 16000 : 2000;
    c.PauseChannel(-1);
    c.ResetChannel(-1);
    a.samples = 0;
    b.samples = 0;
    a.SetCalculateMode(3);
    b.SetCalculateMode(1);
    RDK::GetEnvironmentLock(0)->SetMaxCalcTime(2.75/hz);
    RDK::GetEnvironmentLock(1)->SetMaxCalcTime(6.75/(2*hz));
    if (c.StepModelChannels(2) != Result::Unavailable) return 31;
    if (c.StepModelChannels(0) != Result::Advanced || a.samples != 1 || b.samples != 0)
        return 32;
    for (int i = 1; i <= 7; ++i) {
        if (c.StepModelChannels(-1) != Result::Advanced) return 33;
        if (a.samples != std::min(i+1, 3) || b.samples != i) return 34;
    }
    if (c.StepModelChannels(-1) != Result::TimeLimitReached) return 35;
    if (std::abs(a.last.load()-3./hz) > 1e-10 || std::abs(b.last.load()-7./(2*hz)) > 1e-10)
        return 36;
    if (!a.WaitForCalculationComplete(0) || !b.WaitForCalculationComplete(0)) return 37;
    c.ResetChannel(-1);
    // Only the Qt subclass owns a continuous timer in single-thread mode.
    // The base controller starts a worker only in multi-thread mode.
    if (c.GetThreadMode() != 0) {
        a.SetCalculateMode(2);
        c.StartChannel(0);
        const auto running = c.StepModelChannels(0);
        c.PauseChannel(0);
        if (running != Result::Unavailable) return 38;
        if (a.samples != 3) return 39;
    }
    return run(c);
}
} // namespace live
