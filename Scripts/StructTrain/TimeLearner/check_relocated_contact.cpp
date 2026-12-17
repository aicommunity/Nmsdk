// D311: one-sided timing constraint at the relocated D303 contact.
#include "AutonomousShortPacket.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
// Enclose consecutive differences of the isolated response, through anchor+3.
// With one active contact, the other sections are first-order passive filters.
// Their first differences obey the same recursion. Bound the filter over the
// interval of its coefficient by its two endpoints. No recognition runs here.
struct Range { double lo,hi; };
constexpr double pad=1.e-13; // absolute guard per update (all operands below 2)
Range mix(Range prev, Range in, Range u) {
    auto f=[](double x,double z,double s){return x+s*(z-x);};
    return {std::min(f(prev.lo,in.lo,u.lo),f(prev.lo,in.lo,u.hi))-pad,
            std::max(f(prev.hi,in.hi,u.lo),f(prev.hi,in.hi,u.hi))+pad};
}
void certify(const Curve& src, int a, int r0) {
    double minimum=1.;
    int leaves=0;
    auto visit=[&](auto&& self,Range m,Range g,int depth)->void {
        Range u{.2/m.hi-pad,.2/m.lo+pad}, x{};
        std::vector<Range> diff(a+4);
        for(int k=0;k<=a+3;++k) {
            // h=1+z. Both x+u*h*(z-h*x) and the increment increase
            // with z while x<.3, z<.3. The increment decreases with x.
            auto f=[](double x,double z,double s){return s*(1+z)*(z-(1+z)*x);};
            double l=g.lo*src[k]-pad,h=g.hi*src[k]+pad;
            check(x.hi<.3 && h<.3 && u.hi<.21,"interval domain");
            auto lower=[&](double v){return std::min(f(v,l,u.lo),f(v,l,u.hi))-pad;};
            auto upper=[&](double v){return std::max(f(v,h,u.lo),f(v,h,u.hi))+pad;};
            diff[k]={lower(x.hi),upper(x.lo)};
            x={x.lo+lower(x.lo),x.hi+upper(x.hi)};
        }
        for(int j=15;j>=0;--j) {
            Range v{};
            for(auto& q:diff) q=v=mix(v,q,j>=2?u:Range{.2,.2});
        }
        double low=1;
        for(int k=a-1;k<=a+3;++k) low=std::min(low,diff[k].lo);
        if(low>0){++leaves;minimum=std::min(minimum,low);return;}
        check(depth<20,"inconclusive");
        bool byScale=depth%2;
        Range v=byScale?m:g;
        double mid=(v.lo+v.hi)/2;
        for(auto sub:{Range{v.lo,mid},Range{mid,v.hi}})
            self(self,byScale?sub:m,byScale?g:sub,depth+1);
    };
    visit(visit,{.979999998,1.020000002},{1.e7/r0*.9799998,1.e7/r0*1.0200002},0);
    std::cerr<<std::setprecision(17)<<"{\"base_resistance\":"<<r0<<",\"positive_difference_lower\":"<<minimum<<",\"subdomains\":"<<leaves<<"}\n";
}
int main() {
    Packet t{20,210,461,520};
    auto z=transmitter(t,1400);
    auto d=initial(t,z);
    auto b=trainBranch(t);
    check(b.site==16 && b.length==78 && b.isolatedOffset==4 && b.resistance==52489743,"D303 fit changed");
    int a=d.anchor;
    check(d.start.site==15 && b.contacts==1 && a==544,"incorrect geometry");
    ++d.start.site;
    matchAmplitude(d.start,z,d.anchor,d.reference);
    certify(z,a,d.start.resistance);
    std::cout << std::setprecision(17) << "anchor,middle,resistance,offset,residual,late_minus_last_allowed,amp2,amp3,amp4\n";
    for(double m:{b.middle,b.middle-.0001,.98}) {
        auto q=b;
        q.middle=m;
        matchAmplitude(q,z,a,d.reference);
        auto y=response(q,z,true);
        int k=peak(y,a-6,a+7);
        std::cout << a << ',' << m << ',' << q.resistance << ',' << k-a << ',' << y[k]-d.reference
            << ',' << y[a+3]-y[a+2] << ',' << y[a+2] << ',' << y[a+3] << ',' << y[a+4] << '\n';
    }
}
