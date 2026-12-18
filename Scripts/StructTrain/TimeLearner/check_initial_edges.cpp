// Directed D316/A257 controls. No access to calibration or recognition rows.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;

int main(){
    std::cout<<std::setprecision(17);
    Packet d{20,104,200,520};
    auto src=transmitter(d,1400);
    Branch probe;
    auto time=[&](int site){
        probe.site=site;
        return localMaximum(response(probe,src,true),545);
    };
    int left=time(82), right=time(85);
    int site=bracketedSite(82,left,85,right,545);
    check(bracketedSite(85,right,82,left,545)==site && site==84,
          "incorrect crossing interpolation");
    auto design=initial(d,src,true);
    auto solo=response(design.start,src,true);
    int matched=localMaximum(solo,design.anchor);
    check(design.start.site==site && std::abs(time(site)-design.anchor)<=2 &&
          std::abs(matched-design.anchor)<=2 && std::abs(solo[matched]-design.reference)<1e-8,
          "initial amplitude or timing");
    auto b=trainBranch(d,nullptr,true);
    auto s=refineBranch(d,b);
    check(b.paired && std::abs(b.isolatedOffset)>2 && b.threshold==s.final.threshold(),
          "long pair record");
    for(auto q:stabilityPanel(d)) {
        auto y=response(b,transmitter(q,Samples));
        check((y[peak(y)]>b.threshold)==(q==d),"branch classification");
    }
    std::cout<<"D "<<left<<" "<<right<<" "<<site<<" "<<matched<<" "
             <<b.site<<" "<<b.length<<" "<<b.isolatedOffset<<" "
             <<s.final.low<<" "<<s.final.high<<"\n";
    Packet a{20,112,208,520};
    auto p=panel(a);
    auto ref=stem(a,Axon{});
    auto late=stem(p[2],Axon{});
    check(ref.rise==late.rise && late.thirdGain>ref.gainMax,"missing interval conflict");
    bool rejected=false;
    try{trainAxon(a,true);}
    catch(const std::invalid_argument& e){
        rejected=std::string(e.what())=="incompatible stem edge constraints";
    }
    check(rejected,"expected infeasible prefix");
    std::cout<<"A "<<ref.gainMin<<" "<<ref.gainMax<<" "<<late.thirdGain<<"\n";
    // A255 admits both settings. Check the joint region independently
    // of the normal one-coordinate update.
    auto control=panel({20,316,359,520});
    std::array<Spikes,7> lines;
    for(int i=0;i<7;++i)lines[i]=stem(control[i],Axon{});
    auto center=fitStemEdges(control,lines);
    Axon pair;
    pair.gain=center.gain;
    pair.turnOn=center.threshold;
    for(int i:{0,2,4}){
        auto r=stem(control[i],pair);
        for(int j:{0,1})check(r.rise[j]==lines[i].rise[j] && r.fall[j]==lines[i].fall[j],
                              "changed prefix");
        check(r.rise[2]==lines[0].rise[2]+control[i][2]-control[0][2],"third onset");
    }
    std::cout<<"A255 "<<center.gain<<" "<<center.threshold<<"\n";
}
