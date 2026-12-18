// Directed D316/D317 and A257/A258 controls. No access to calibration or recognition rows.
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
    const auto original=b;
    auto s=refineBranch(d,b);
    auto isolated=response(b,src,true);
    int top=localMaximum(isolated,design.anchor);
    check(original.isolatedOffset==-23 && b.isolatedOffset==-22 &&
          top-design.anchor==b.isolatedOffset &&
          std::abs(isolated[top]-design.reference-b.amplitudeError)<1e-12 &&
          std::abs(b.amplitudeError)<std::abs(original.amplitudeError) &&
          Stability::margin(s.final)>9.484461876660212e-7 &&
          std::abs(b.middle-1)<=.02 && std::abs(b.distal-1)<=.04,
          "paired delay correction");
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
    std::array<Spikes,7> fixed;
    for(int i=0;i<7;++i)fixed[i]=stem(p[i],Axon{});
    check(stemRegion(p,fixed).empty(),"expected infeasible prefix");
    auto shifted=trainAxon(a,true);
    auto verified=refineAxon(a,shifted);
    check(verified.final.high>verified.final.low+2*Reserve,"no gap");
    for(int i:{0,2,4}) {
        auto after=stem(p[i],shifted);
        check(after.rise[0]==ref.rise[0] && after.fall[0]==ref.fall[0] &&
              after.rise[1]==ref.rise[1] && after.fall[1]==ref.fall[1]+1 &&
              after.rise[2]==ref.rise[2]+p[i][2]-a[2],"shifted prefix");
    }
    for(auto q:stabilityPanel(a)) {
        auto y=soma(stem(q,shifted).rise,shifted.delays);
        check((y[peak(y)]>shifted.threshold)==(q==a),"axon classification");
    }
    auto prior=trainAxon({20,108,204,520},true);
    check(std::abs(prior.gain-2.1207523463626567)<1e-12 &&
          std::abs(prior.turnOn-.020104852039517437)<1e-12,"changed C9R fit");
    std::cout<<"A258 "<<shifted.gain<<" "<<shifted.turnOn<<" "
             <<verified.final.low<<" "<<verified.final.high<<"\n";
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
