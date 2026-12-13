// Standalone scalar oracle. The production implementation advances in closed form.
// Independently integrate the differential equation on a fine uniform grid.
#include "../../../Libraries/Nmsdk-PulseLib/Core/V01Response.h"
#include <cmath>
#include <cstdio>
#include <algorithm>
#include <limits>

static long double integrate(long double u,long double v,long double w,long double duration) {
    auto rate=[&](long double x) { return (w-x)*(1+std::abs(x-v)); };
    const int steps=32768;
    const auto h=duration/steps;
    for(int i=0;i<steps;i++) {
        const auto k1=h*rate(u);
        const auto k2=h*rate(u+k1/2);
        const auto k3=h*rate(u+k2/2);
        const auto k4=h*rate(u+k3);
        u+=(k1+2*k2+2*k3+k4)/6;
    }
    return u;
}

int main() {
    int passed=0,crossed=0;
    for(const double v:{-100.,-2.,-1.,0.,1.,2.,100.})
        for(const double scale:{1.,1.005,2.,5.})
            for(const double u:{-210.,-100.,-3.,0.,3.,100.,210.})
                for(const double s:{0.,.00005,.003,.025,.3,1.}) {
                    const double w=v/scale;
                    const double value=NMSDK::V01Response(u,v,w,s);
                    const double split=NMSDK::V01Response(NMSDK::V01Response(u,v,w,.21*s),v,w,.79*s);
                    const auto oracle=integrate(u,v,w,s);
                    const bool crossing=(u-v)*(value-v)<0.;
                    if(crossing) ++crossed;
                    const auto err=std::abs(value-oracle);
                    const auto step=std::abs(split-value);
                    if(!std::isfinite(value) || !std::isfinite(split) || value<std::min(u,w)-1.e-12 ||
                       value>std::max(u,w)+1.e-12 || err>1.e-7 || step>2.e-12) {
                        std::printf("FAIL u=%g v=%g w=%g s=%g error=%.12g split=%.12g\n",
                                    u,v,w,s,double(err),step);
                        return 1;
                    }
                    ++passed;
                }
    if(!crossed || NMSDK::V01Response(0.,100.,50.,1000.)!=50.) return 2;
    std::printf("PASS %d cases, %d crossings, saturated limit\n",passed,crossed);
}
