// Offline diagnostic of AxoneLocalTimingRule on measured terminal edges.
// Standard input: frequency, tau, rate, lead, latency, four initial Delay1 ticks,
// followed by the four measured onset ticks on each of the four paths.
// Feedback is synthetic, aligned to the adjustable paths unless an explicit
// delivery tick is supplied. The fixed path can have a different somatic latency.
// No model is edited.
#include "AxoneLocalTimingRule.h"
#include <algorithm>
#include <array>
#include <charconv>
#include <cmath>
#include <functional>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string_view>

using NMSDK::TimeLearner::AxoneLocalTimingParameters;
using NMSDK::TimeLearner::AxoneLocalTimingRule;

int main(int argc, char** argv) {
    int hz = 0;
    AxoneLocalTimingParameters p;
    std::array<int,4> delay{};
    std::array<std::array<int,4>,4> onsets{};
    std::cin >> hz >> p.traceTimeConstant >> p.learningRate >> p.desiredLead >> p.feedbackLatency;
    for (auto& d : delay) std::cin >> d;
    for (auto& path : onsets) for (auto& tick : path) std::cin >> tick;
    if (!std::cin || hz != 20000 || !std::isfinite(p.learningRate) || p.learningRate <= 0.)
        throw std::invalid_argument("invalid diagnostic declaration");
    const int reference = onsets.front().front();
    const double lead = (p.desiredLead + p.feedbackLatency) * hz;
    if (!std::isfinite(lead) || lead < 0. || lead > 10000. || std::abs(lead-std::round(lead)) > 1e-10)
        throw std::invalid_argument("non-integral timing reference");
    if (reference<2 || reference>=30000) throw std::invalid_argument("invalid reference");
    int feedback = reference + int(std::round(lead));
    if (argc==2) {
        const std::string_view value(argv[1]);
        const auto end=value.data()+value.size();
        const auto parsed=std::from_chars(value.data(),end,feedback);
        if (parsed.ec!=std::errc{} || parsed.ptr!=end || feedback<=0)
            throw std::invalid_argument("invalid feedback tick");
    } else if (argc!=1) throw std::invalid_argument("expected at most one feedback tick");
    for (unsigned i=0; i<onsets.size(); ++i) {
        const auto& path = onsets[i];
        if (path[0]<2 || path.back()>=30000 || delay[i]<2 || delay[i]>=12000 ||
            (i+1<onsets.size() && path[i]!=reference) || feedback>=30000 ||
            std::adjacent_find(path.begin(),path.end(),std::greater_equal<int>())!=path.end())
            throw std::invalid_argument("expected an aligned four-path recording");
    }
    std::cout << std::setprecision(17)
              << "path,scope,offset,arrival,feedback,increment_ticks,initial,latent,rounded,residual,clipped\n";
    // The last physical path is fixed in AxoneLocalTraining::Apply.
    for (unsigned i=0; i+1<onsets.size(); ++i) {
        for (int mode : {0,1,2}) for (int offset : {0,-1,1}) {
            const bool single = mode==1;
            p.pairing = mode==2 ? NMSDK::TimeLearner::AxoneLocalPairing::LastArrivalBeforeFeedback
                                : NMSDK::TimeLearner::AxoneLocalPairing::AllPairs;
            AxoneLocalTimingRule rule(p);
            double sum=0.;
            for (int tick=0; tick<=30000; ++tick) {
                const int original = tick-offset;
                const bool arrival = single ? original==reference :
                    std::binary_search(onsets[i].begin(),onsets[i].end(),original);
                sum += rule.Observe(double(tick)/hz,arrival,tick==feedback).delayIncrement;
            }
            const double increment = sum * hz;
            const int initial = delay[i]+offset;
            const double latent = std::clamp(initial+increment,1.,12000.);
            const int rounded = int(std::floor(latent+.5));
            std::cout << i+1 << ',' << (mode==2 ? "last" : single ? "single" : "packet") << ',' << offset << ','
                      << reference+offset << ',' << feedback << ',' << increment << ','
                      << initial << ',' << latent << ',' << rounded << ',' << latent-rounded
                      << ',' << (initial+increment!=latent) << '\n';
        }
    }
}
