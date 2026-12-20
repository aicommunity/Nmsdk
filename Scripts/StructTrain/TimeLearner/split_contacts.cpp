// Independent D341 reference. At fixed 344 MOhm, transfer one synapse.
// No contact search or capacitance adjustment on the calibration inputs.
#include "PacketBaselines.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;

Curve splitDrive(const Branch& b,Packet t,int dm,int dl,int count){
    const auto src=transmitter(t,count);
    Curve y(src.size());
    const int end=std::max(b.length,b.length+dl);
    for(int j=end;j>=0;--j) {
        const int copies=4*int(j==1)+3*int(j==b.site)+int(j==b.site+dm)
                        +3*int(j==b.length)+int(j==b.length+dl);
        const double g=copies*1e7/344e6;
        double v=0;
        for(size_t k=0;k<y.size();++k) {
            double z=src[k]*g,h=1+z;
            v+=.2*h*(y[k]+z-h*v);
            y[k]=v;
        }
    }
    return y;
}

Packet input(){
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"missing tick");
    check(valid(t),"invalid input");
    return t;
}

int main(int argc,char** argv){
    std::cout<<std::setprecision(17);
    check(argc==2,"mode");
    const std::string mode(argv[1]);
    if(mode=="test"){
        Branch b;
        int dm,dl;
        double level;
        std::cin>>b.site>>b.length>>dm>>dl>>level;
        check(bool(std::cin) && std::abs(dm)+std::abs(dl)==1 && level>0,"frozen");
        for(int i=0;i<33;i++){
            const auto v=splitDrive(b,input(),dm,dl,Samples);
            auto it=std::find_if(v.begin(),v.end(),[&](double z){return z>=level;});
            std::cout<<(it==v.end()?-1:int(it-v.begin()))<<" "<<v[peak(v)]<<"\n";
        }
        return 0;
    }
    check(mode=="train" || mode=="probe","mode");
    const auto t=input();
    const auto m=Baseline::structuralD(t);
    const auto& b=m.b;
    check(b.contacts==1 && !b.extension,"single middle contact");
    auto p=stabilityPanel(t);
    auto s=Baseline::measure(m,t,Samples);
    check(s.worst>0 && s.worst<6 && s.high<=s.low,"expected neighbouring foil");
    const int dl=p[s.worst][1]-t[1],dm=p[s.worst][2]-t[2];
    check(b.site+dm>1 && b.length+dl>b.site+dm,"geometry");
    Separation probe;
    for(int i=0;i<8;i++){
        const auto nominal=response(b,transmitter(p[i],Samples));
        check(nominal==splitDrive(b,p[i],0,0,Samples),"parallel equivalence");
        probe.observe(splitDrive(b,p[i],dm,dl,Samples),i);
    }
    std::cout<<"position "<<b.site<<" "<<b.length<<" "<<dm<<" "<<dl<<"\n";
    std::cout<<"original "<<s.low<<" "<<s.high<<" "<<s.worst<<"\n";
    std::cout<<"training "<<probe.low<<" "<<probe.high<<" "<<probe.worst<<"\n";
    if(mode=="probe")return 0;
    check(std::abs(dm)+std::abs(dl)==1 && probe.high-probe.low>2*Reserve,"no split");
    for(int i=1;i<=16;++i)probe.observe(splitDrive(b,input(),dm,dl,Samples),i+7);
    check(probe.high-probe.low>2*Reserve,"calibration gap");
    std::cout<<"accepted "<<probe.threshold()<<"\n";
}
