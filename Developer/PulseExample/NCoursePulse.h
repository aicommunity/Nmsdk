#pragma once

#include "rdk.h"
#include "PulseShape.h"

namespace NMSDK {
using namespace RDK;

// A source with no input ports. Tick numbers start at zero after a successful reset.
class NCoursePulse final : public UNet {
    std::uint64_t nextTick = 0;
    bool configured = false;

    template<class T> bool changed(const T&) {
        configured = false;
        Ready = false;
        return true;
    }

    PulseShape shape() const {
        return {StartTick.GetData(), WidthTicks.GetData(), PeriodTicks.GetData(), Amplitude.GetData()};
    }

    bool fail(const char* reason) {
        Ready = false;
        configured = false;
        Output.Assign(1, 1, 0.);
        LogMessageEx(RDK_EX_ERROR, __FUNCTION__, GetFullName() + ": " + reason);
        return false;
    }

    bool initialize() {
        nextTick = 0;
        Output.Assign(1, 1, 0.);
        if (const char* reason = shape().error()) return fail(reason);
        configured = true;
        return true;
    }

public:
    UProperty<int, NCoursePulse, ptPubParameter> StartTick{"StartTick", this, &NCoursePulse::changed<int>};
    UProperty<int, NCoursePulse, ptPubParameter> WidthTicks{"WidthTicks", this, &NCoursePulse::changed<int>};
    UProperty<int, NCoursePulse, ptPubParameter> PeriodTicks{"PeriodTicks", this, &NCoursePulse::changed<int>};
    UProperty<double, NCoursePulse, ptPubParameter> Amplitude{"Amplitude", this, &NCoursePulse::changed<double>};
    UProperty<MDMatrix<double>, NCoursePulse, ptOutput | ptPubState> Output{"Output", this};

    NCoursePulse* New() override { return new NCoursePulse; }

    // Propagate configuration failures even when UContainer ignores a hook result.
    bool Build() override {
        const bool ok = UNet::Build() && configured;
        if (!ok) Ready = false;
        return ok;
    }

    bool Reset() override { return UNet::Reset() && configured; }

protected:
    bool ADefault() override {
        StartTick = 0;
        WidthTicks = 1;
        PeriodTicks = 4;
        Amplitude = 1.;
        Output.Assign(1, 1, 0.);
        return true;
    }

    bool ABuild() override {
        if (!UNet::ABuild()) return fail("base network build failed");
        return initialize();
    }

    bool AReset() override { return initialize(); }

    bool ACalculate() override {
        if (!configured) return fail("reset required after parameter change");
        double output = 0.;
        if (!shape().sample(nextTick, output)) return fail("invalid pulse parameters");
        Output(0, 0) = output;
        ++nextTick;
        return true;
    }
};
} // namespace NMSDK
