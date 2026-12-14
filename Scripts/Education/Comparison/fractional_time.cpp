// Standalone Rdk clock regression. Compile with Rdk/Core/Engine/UTime.cpp.
#include "UTime.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>

static void check(bool result) {
    if (!result) std::abort();
}
int main() {
    using namespace RDK;
    UTimeControl old, precise;
    check(!old.GetFractionalModelTime());
    precise.SetFractionalModelTime(true);
    const ULongTime rates[] = {30, 60, 2000, 4000, 8000, 16000, 32000, 44100, 1000000, 2000000};
    for (auto hz : rates) {
        old.SetTime(0);
        precise.SetTime(0);
        for (ULongTime n=1; n<=hz; ++n) {
            check(old.IncreaseModelTimeByStep(hz));
            check(precise.IncreaseModelTimeByStep(hz));
            check(old.GetTime()==n*(1000000/hz));
            check(precise.GetTime()==n*1000000/hz);
            check(std::fabs(precise.GetDoubleTime()-double(n)/hz)<3.e-16);
        }
        check(precise.GetDoubleTime()==1.);
        std::printf("%llu,%llu,%llu\n",hz,old.GetTime(),precise.GetTime());
    }
    precise.SetTime(0);
    check(!precise.IncreaseModelTimeByStep(0));
    check(precise.IncreaseModelTimeByStep(16000));
    check(precise.GetTime()==62);
    precise.IncreaseModelTime(1);
    check(precise.IncreaseModelTimeByStep(32000));
    check(std::fabs(precise.GetDoubleTime()-94.75e-6)<1.e-18);
    precise.SetTime(94);
    check(precise.GetDoubleTime()==94.e-6);
    precise.IncreaseModelTimeByStep(32000);
    precise.SetFractionalModelTime(false);
    check(precise.GetDoubleTime()==125.e-6);
    precise.SetFractionalModelTime(true);
    precise.SetTime(0);
    precise.IncreaseModelTimeByStep(2000000);
    precise.SetTime(0);
    check(precise.GetDoubleTime()==0.);
}
