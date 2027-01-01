// An isolated pair of inputs exercises the two weight updates which formerly
// wrote diagnostic files. This translation unit is only linked into the probe.
#ifndef NMSDK_PUBLIC_PROFILE
#error Missing public profile
#endif

#include "../../../Libraries/Nmsdk-PulseLib/Core/NSynapseTrainerStdp.h"
#include <cmath>
#include <cstdio>

namespace {
struct Rule final : NMSDK::NSynapseTrainerStdpClassicDiscrete {
    bool prepare(RDK::UEnvironment& env)
    {
        SetEnvironment(&env);
        return ADefault() && SetTimeStep(1000) && ABuild();
    }
    bool calculate() { return ACalculate(); }
    bool traceDisabled() { return !WriteIntoFile(0.010, 1.0); }
};

bool closeTo(double value, double reference)
{
    return std::isfinite(value) && std::abs(value - reference) < 1e-14;
}

bool runCase(bool additive, int limit)
{
    RDK::UEnvironment env;
    NMSDK::NSynapseTrainer pre, post;
    Rule rule;
    pre.WeightOutput.Assign(1,1,0.0);
    post.WeightOutput.Assign(1,1,0.0);
    if (!rule.prepare(env) || !rule.traceDisabled() ||
        !rule.PreSynInput.SetPointer(0, &pre.WeightOutput) ||
        !rule.PostSynInput.SetPointer(0, &post.WeightOutput) ||
        !rule.PreSynInput.IsConnected() || !rule.PostSynInput.IsConnected()) return false;
    if (additive) {
        rule.Mu = 0.0;
        rule.APlus = 1.0;
        rule.AMinus = -1.0;
    }
    // Set the starting weight explicitly instead of using the randomized reset.
    rule.WeightOutput(0,0) = limit * 1.95;
    auto step = [&](unsigned ms, bool before, bool after, double expected) {
        if (!env.GetTime().SetTime(ms * 1000ULL)) return false;
        pre.WeightOutput(0,0) = before ? 1.0 : 0.0;
        post.WeightOutput(0,0) = after ? 1.0 : 0.0;
        if (rule.calculate() && closeTo(rule.WeightOutput(0,0), expected)) return true;
        std::fprintf(stderr, "STDP at %u ms: got %.17g, expected %.17g\n", ms,
                     double(rule.WeightOutput(0,0)), expected);
        return false;
    };
    if (limit)
        return step(10, limit > 0, limit < 0, limit * 1.95) && step(20, limit < 0, limit > 0, limit * 2.0);

    // Pre at 10 ms, post at 20 ms, pre at 40 ms. Both exponents are -1.
    // The default power rule also depends on the weight after the first pair.
    const double plus = additive ? 0.36787944117144233 : 0.0017962863338449333;
    const double minus = additive ? -0.36787944117144233 : -0.001812484917972827;
    rule.IsTrainEnable = false;
    if (!step(5, true, true, 0) || rule.TPre.GetData() != 0 || rule.TPost.GetData() != 0) return false;
    rule.IsTrainEnable = true;
    return step(10, true, false, 0) && step(11, false, false, 0) &&
           step(20, false, true, plus) && closeTo(rule.TDiff.GetData(), 0.010) &&
           step(21, false, false, plus) &&
           step(40, true, false, plus + minus) && closeTo(rule.TDiff.GetData(), -0.020) &&
           step(41, false, false, plus + minus);
}
}

int checkPublicStdp()
{
    if (!runCase(false, 0) || !runCase(true, 0) || !runCase(true, -1) || !runCase(true, 1))
        return 16;
    std::puts("Verified STDP updates, silent steps, both limits and disabled file tracing");
    return 0;
}
