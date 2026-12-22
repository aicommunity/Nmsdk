// First-spike diagnostics only. Model equations in the independent December audit.
#include "../audits/packet_20261222/packet_model.hpp"
#include <iomanip>

// Compare the in-place sweep with a one-substep propagation lag at each junction.
// The latter is a different numerical scheme, not a correction to the physical model.
static audit::Peaks lagged(const audit::Model& m,const audit::Train& t,int n) {
    std::vector<double> y(1600*n),tr(1600*n);
    double z=0;
    for(int k=0;k<int(tr.size());++k) {
        bool on=false;
        for(int tick:t)on |= tick*n<=k && k<(tick+20)*n;
        tr[k]=z+=(double(on)-z)/(20.*n);
    }
    for(int j=m.end;j>=0;--j) {
        double g=0;
        for(auto c:m.contacts)if(c.first==j)g+=c.second;
        double v=0,previous=0;
        const double a=(.2/n)/audit::sectionScale(m,j);
        for(int k=0;k<int(y.size());++k) {
            double u=g*tr[k],q=1+u;
            v+=a*q*(previous+u-q*v);
            previous=y[k];
            y[k]=v;
        }
    }
    audit::Peaks p;
    for(int k=0;k<int(y.size());++k) {
        p.window(k,t.back()*n,n,y[k]);
        if(k<t.back()*n)p.early=std::max(y[k],p.early);
    }
    return p;
}

int main(int argc,char** argv) {
    using namespace audit;
    const auto m=read(std::cin);
    if(m.size()!=1 || argc!=3)return 1;
    const Model& model=m[0];
    Train t{20,std::stoi(argv[1]),std::stoi(argv[2]),520};
    std::cout<<std::setprecision(17);
    for(int n:{1,2,4}) {
        auto print=[&](const char* variant,const Peaks& p){
            std::cout<<n<<" "<<variant<<" "<<p.early<<" "<<p.response<<" "<<p.tail<<"\n";
        };
        if(model.kind=='A') {
            print("native",axon(model,t,n,1600));
            print("fixedFeedback",axon(model,t,n,1600,n));
            // Preserve a two-sample interval in the audit recurrence hist[lag+1].
            print("fixedHistory",axon(model,t,n,1600,2*n-1));
        } else {
            Peaks p;
            branch(model,&t,1,&p,n,1600);
            print("native",p);
            print("previous",lagged(model,t,n));
            if(n!=1) {
                Spread b;
                b.cap.assign(model.end+1,.5);
                b.cap[0]=1.;
                branch(model,&t,1,&p,n,1600,&b);
                print("half",p);
            }
        }
    }
    return !std::cout;
}
