// Standalone regression checks for the opt-in selective family.
#include "PacketSelective.h"
#include <iostream>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t{20,109,245,520};
    std::vector<Projection> hist;
    try {
        trainBranch(t,&hist,true);
        return 2;
    } catch(const ProjectionBudget& e) {
        check(std::string(e.what())=="branch projection budget" && hist.size()==14,"legacy failure");
    }
    auto d=Selective::separatedBranch(t);
    check(d.fallbackStep==5 && d.proposal.model.b.isolatedOffset==-3,"first separating state");
    check(d.proposal.quality.final.high-d.proposal.quality.final.low>2*Reserve,"D training");
    for(auto& step:hist)step.isolatedOffset=-4;
    int index=0;
    try {
        Selective::recoverState(t,hist,index);
        return 3;
    } catch(const ProjectionBudget&) {check(!index,"rejected lag");}
    auto a=Selective::synchronous(t);
    const auto& m=a.proposal.model;
    check(m.acceptedEdits==0 && m.a.delays==Packet{540,444,312,40},"joint arrival");
    check(Baseline::structuralA(t,false).a.delays==Packet{540,445,312,40},"old edit");
    // Open C15. Preserve a solution when the original path succeeds.
    Packet old{20,297,438,520};
    auto strict=trainBranch(old,nullptr,true);
    auto opt=Selective::separatedBranch(old);
    check(opt.fallbackStep==0,"unnecessary fallback");
    for(auto q:stabilityPanel(old)) {
        auto src=transmitter(q,1600);
        check(response(strict,src)==response(opt.proposal.model.b,src),"strict path changed");
    }
    std::cout<<"Selective fallback, rejection, alignment and strict construction verified\n";
}
