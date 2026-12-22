// Equation controls for an input that feeds four paths directly.
// Receiver 1 retains the four branches. Receiver 2 is a single compartment
// with four nominal synapses. Both use fixed 20-tick presynaptic pulses.
#include "../audits/packet_20261222/packet_model.hpp"
#include <iomanip>
#include <stdexcept>
using namespace audit;
constexpr int Samples=1600;
struct Pair {Peaks branch,point;};
static void observe(Peaks& p,int k,double y) {
    if(y>p.all){p.all=y;p.at=k;}
    if(k<520)p.early=std::max(p.early,y);
    p.window(k,520,1,y);
}
Pair measure(const Train& x,const std::array<int,4>& lags) {
    std::array<double,Samples> synapse{}, filtered{};
    double z=0,dendrite=0,body=0;
    for(int k=0;k<Samples;++k) {
        bool on=false;
        for(int p:x)on|=k>=p && k<p+20;
        z+=(double(on)-z)/20.;
        const double g=(1./Nominal)*z*1e7;
        dendrite+=.2*(1+g)*(g-(1+g)*dendrite);
        body+=.2*(dendrite-body);
        synapse[k]=g;
        filtered[k]=body;
    }
    Pair out;
    double v=0;
    for(int k=0;k<Samples;++k) {
        double g=0,average=0;
        for(int dt:lags) if(k>=dt) {
            g+=synapse[k-dt];
            average+=filtered[k-dt]/4.;
        }
        v+=.2*(1+g)*(g-(1+g)*v);
        observe(out.branch,k,average);
        observe(out.point,k,v);
    }
    return out;
}
int main(int argc,char** argv) {
    if(argc!=3)return 1;
    const int a=std::stoi(argv[1]), b=std::stoi(argv[2]);
    if(a<60 || b<a+40 || b>480)return 2;
    const std::array<int,4> lags{580,600-a,600-b,80};
    const auto x=grid();
    std::vector<Pair> y(x.size());
    #pragma omp parallel for schedule(static)
    for(int i=0;i<int(x.size());++i)y[i]=measure(x[i],lags);
    std::cout<<std::setprecision(17);
    for(size_t i=0;i<x.size();++i) {
        std::cout<<x[i][1]<<' '<<x[i][2];
        for(auto& q:{y[i].branch,y[i].point}) {
            if(!std::isfinite(q.all) || q.all!=std::max({q.early,q.response,q.tail}))return 3;
            std::cout<<' '<<q.early<<' '<<q.response<<' '<<q.tail<<' '<<q.at;
        }
        std::cout<<'\n';
    }
    return std::cout?0:4;
}
