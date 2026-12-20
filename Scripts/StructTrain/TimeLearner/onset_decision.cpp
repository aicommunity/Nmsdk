// A261. First change of a common-segment onset. Fixed delays and decision level.
#define NMSDK_STEM_REGIONS_ONLY
#include "check_stem_onsets.cpp"
int main() {
    std::cout<<std::setprecision(17);
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"input");
    Axon a;
    for(int& i:a.delays)check(bool(std::cin>>i),"delay");
    double high,low;
    check(bool(std::cin>>a.gain>>a.turnOn>>a.threshold>>high>>low),"fixed settings");
    auto p=stabilityPanel(t);
    const auto q=StemSetting{a.gain,a.turnOn};
    Check all,critical;
    std::array<Packet,8> starts;
    Separation original;
    for(int i=0;i<8;i++){
        starts[i]=stem(p[i],a).rise;
        original.observe(soma(starts[i],a.delays),i);
    }
    check(original.worst>0 && std::abs(original.high-high)<1.e-12 &&
          std::abs(original.low-low)<1.e-12,"reference fit");
    std::cout<<"nominal "<<original.worst<<" "<<original.high<<" "<<original.low<<" "<<a.threshold<<"\n";
    for(int i=0;i<8;i++){
        all.propagate(p[i],i,starts[i],q,.005);
        if(!i || i==original.worst)critical.propagate(p[i],i,starts[i],q,.005);
    }
    auto verify=[&](const char* name,Failure f) {
        print(name,f);
        if(f.input<0)return;
        check(f.rho>1.e-8,"tiny boundary");
        for(double dr:{-1.e-8,1.e-8}) {
            Axon b=a;
            b.gain*=1+(f.rho+dr)*f.direction.g/f.rho;
            b.turnOn*=1+(f.rho+dr)*f.direction.h/f.rho;
            Separation measured;
            int changed=0,errors=0;
            for(int i=0;i<8;++i){
                auto v=stem(p[i],b).rise;
                auto y=soma(v,b.delays);
                measured.observe(y,i);
                auto it=std::find_if(y.begin(),y.end(),[&](double z){return z>=a.threshold;});
                const int tick=it==y.end()?-1:int(it-y.begin());
                errors+=i==0 ? tick<520 : tick!=-1;
                if(v!=starts[i]){
                    ++changed;
                    std::cout<<"changed "<<i<<" "<<tick<<" "<<y[peak(y)];
                    for(int j=0;j<4;++j)std::cout<<" "<<(v[j]-starts[i][j]);
                    std::cout<<"\n";
                }
            }
            std::cout<<"side "<<dr<<" "<<changed<<" "<<errors<<" "<<measured.worst<<" "
                     <<measured.high<<" "<<measured.low<<" "<<measured.high-measured.low<<"\n";
        }
    };
    verify("all",all.first);
    if(critical.first.rho!=all.first.rho)verify("critical",critical.first);
}
