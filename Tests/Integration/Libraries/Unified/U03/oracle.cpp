// Independent finite control of the stream matcher, without RDK.
// At 1 kHz each high run has one leading edge, regardless of its duration.
#include "MultiInputPattern.h"
#include <iostream>

using namespace NMSDK::MultiInput;

int main() {
    // Words are masks of required rising edges: bit 0 address 19, bit 1 address 7.
    const std::vector<std::vector<int>> words{{1,0,2,1},{3,0,0,3},{2,0,2}};
    std::vector<Pattern> examples;
    for (const auto& word:words) {
        Pattern p{1000,8,{{19,Availability::Observed,{}},{7,Availability::Observed,{}}}};
        for (int j=0;j<2;++j)
            for (int k=0;k<int(word.size());++k)
                if (word[k]&(1<<j)) p.lines[j].events.push_back({k,1,k/1000.});
        examples.push_back(p);
    }
    const auto graph=Structure::learn(examples);
    int hits=0,steps=0;
    for (int bits=0;bits<65536;++bits) {
        Stream s;
        const std::vector<int> ids{19,7};
        int previous=0;
        std::vector<int> front;
        for (int t=0;t<8;++t) {
            const int v=(bits>>(2*t))&3;
            front.push_back(v & ~previous);
            previous=v;
            bool expected=false;
            for (const auto& w:words) {
                if (front.size()>=w.size() && std::equal(w.begin(),w.end(),front.end()-w.size()))
                    expected=true;
            }
            const bool detected=s.advance(graph,ids,{v&1,v>>1});
            if (expected!=detected) {
                std::cerr<<"bits="<<bits<<" tick="<<t<<" expected="<<expected<<std::endl;
                return 1;
            }
            ++steps;
            hits+=detected;
        }
    }
    std::cout<<"records=65536 steps="<<steps<<" hits="<<hits<<" differences=0\n";
    return hits>0 && steps==524288 ? 0 : 1;
}
