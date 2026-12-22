// Diagnostic only. Compare one directed series of contact placements on the
// identical open training inputs and anchor both endpoints to recorded peaks.
#include "TimeLearner/PacketLabelledFit.h"
#include <iostream>
#include <iomanip>
#include <cstdlib>

using namespace NMSDK::TimeLearner::ShortPacket;
namespace L=NMSDK::TimeLearner::ShortPacket::Limits;

int main(int argc,char** argv) {
    if(argc!=5)return 2;
    const int site=std::stoi(argv[1]), from=std::stoi(argv[2]), to=std::stoi(argv[3]), tip=std::stoi(argv[4]);
    if(!(site>1 && site<std::min(from,to) && std::max(from,to)<tip && tip<=512 &&
         from!=to && std::abs(from-to)<=4))return 2;
    L::Panel panel;
    std::vector<std::array<double,6>> measured;
    Packet t;
    int yes;
    while(std::cin>>t[0]>>t[1]>>t[2]>>t[3]>>yes) {
        if(t[0]!=20 || t[3]!=520 || (yes!=0 && yes!=1))return 3;
        panel.rows.push_back({t,yes?L::Label::Positive:L::Label::Negative});
        std::array<double,6> values;
        for(auto& d:values)if(!(std::cin>>d) || !std::isfinite(d))return 4;
        measured.push_back(values);
    }
    if(!std::cin.eof() || measured.empty())return 5;
    std::cout<<"site;length;tip;low;high;gap;limiting_negative_row;weak_positive_row;max_error\n"
             <<std::setprecision(17);
    auto test=[&](int pos,int length) {
        Baseline::Model m;
        m.dendrite=true;
        m.b.site=pos;m.b.length=length;m.b.extension=tip;m.b.contacts=1;
        const auto bounds=L::measure(m,panel);
        std::cout<<pos<<';'<<length<<';'<<tip<<';'<<bounds.low<<';'<<bounds.high<<';'
                 <<bounds.high-bounds.low<<';'<<bounds.lowerRow<<';'<<bounds.upperRow<<';';
        if(pos==site && (length==from || length==to)) {
            double error=0;
            const int offset=length==from?0:3;
            for(std::size_t k=0;k<panel.rows.size();++k) {
                const auto v=Baseline::signal(m,panel.rows[k].ticks,DevelopmentSamples);
                const int cuts[]={0,520,1021,DevelopmentSamples};
                for(int j=0;j<3;++j) {
                    const double peak=*std::max_element(v.begin()+cuts[j],v.begin()+cuts[j+1]);
                    error=std::max(error,std::abs(peak-measured[k][offset+j]));
                }
            }
            if(error>1.e-10)throw std::runtime_error("physical measurement mismatch");
            std::cout<<error;
        }
        std::cout<<'\n';
    };
    for(int n=from;;n+=(from<to?1:-1)) {
        test(site,n);
        if(n==to)break;
    }
    if(site+2<to) {
        test(site+1,to);
        test(site+2,to);
    }
}
