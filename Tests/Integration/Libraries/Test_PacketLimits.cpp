#include "TimeLearner/PacketLabelledFit.h"
#include "TimeLearner/PacketPresentation.h"
#include "TimeLearner/BoundedTraining.h"
#include <iostream>

using namespace NMSDK::TimeLearner::ShortPacket;
namespace L=NMSDK::TimeLearner::ShortPacket::Limits;
#define CHECK(test) do { if(!(test)){ std::cerr << __LINE__ << " " #test << '\n';return 1;} } while(false)

int main() {
    {
        using P=L::TrainingPeak;
        using B=L::Label;
        using R=L::Priority;
        std::vector<P> rows{
            {{20,100,300,520},B::Positive,.04,.45},
            {{20,110,310,520},B::Positive,.05,.80},
            {{20,160,320,520},B::Negative,.10,.55},
            {{20,170,330,520},B::Negative,.08,.20}
        };
        auto strictNegative=L::operatingPoint(rows,R::FewFalse);
        auto strictPositive=L::operatingPoint(rows,R::FewMissed);
        CHECK(strictNegative.positives==1 && strictNegative.negatives==0);
        CHECK(strictPositive.positives==0 && strictPositive.negatives==1);
        CHECK(strictNegative.theta>.55 && strictNegative.theta<.8);
        CHECK(strictPositive.theta>.20 && strictPositive.theta<.45);
        const auto t=L::operatingPoint(rows,R::Balanced).theta;
        std::reverse(rows.begin(),rows.end());
        CHECK(L::operatingPoint(rows,R::Balanced).theta==t);
        rows[1].after=.45;
        CHECK(L::operatingPoint(rows,R::FewFalse).positives==1);
        rows[1].after=.25;
        CHECK(L::operatingPoint(rows,R::Balanced).positives==0);
        rows.back().before=.50;
        CHECK(L::operatingPoint(rows,R::FewMissed).positives==1);
    }
    {
        using P=L::TrainingPeak;
        using B=L::Label;
        std::vector<P> rows{
            {{20,100,300,520},B::Positive,.05,.80},
            {{20,103,299,520},B::Positive,.05,.81},
            {{20,110,310,520},B::Positive,.05,.85},
            {{20,160,320,520},B::Negative,.10,.20},
            {{20,170,330,520},B::Negative,.08,.10}
        };
        auto g=L::estimateShift(rows);
        CHECK(g.supported && std::abs(g.positive-.05)<1e-14 && std::abs(g.negative-.10)<1e-14);
        CHECK(std::abs(g.choose(.2,.8)-.525)<1e-14);
        CHECK(g.choose(.4,.5)==(.4+.5)*.5);
        std::reverse(rows.begin(),rows.end());
        const auto swapped=L::estimateShift(rows);
        CHECK(swapped.negative==g.negative && swapped.positive==g.positive);
        rows.back().before=.26;
        CHECK(std::abs(L::estimateShift(rows).negative-.06)<1e-14);
        rows.erase(rows.begin());
        CHECK(!L::estimateShift(rows).supported);
        CHECK(L::estimateShift(rows).choose(.2,.8)==.5);
    }
    {
        struct Pass {
            double value;
            double margin() const { return value; }
        };
        NMSDK::TimeLearner::BoundedPanelTraining<int,Pass> training(42,Pass{-.1},4);
        int calls=0;
        auto measure=[&](int site) { ++calls; return Pass{site==41 ? .2 : -.1}; };
        CHECK(!training.propose(43,measure) && training.state()==42);
        CHECK(training.propose(41,measure) && training.selectedPass()==2);
        CHECK(!training.propose(42,measure) && training.state()==41);
        CHECK(training.edits()==1 && training.measurement().margin()==.2);
        try {training.propose(44,measure);return 1;}catch(const std::invalid_argument&) {}
        CHECK(calls==3 && training.passes()==4 && training.state()==41);
    }
    {
        namespace P=NMSDK::TimeLearner::ShortPacket::Presentation;
        const auto initial=P::initial(true);
        auto present=[&](int shift) {
            P::Observation observation;
            Packet stimulus{20,240+shift,400,520};
            for(int k=0;k<DevelopmentSamples;k++) {
                std::array<bool,4> levels{};
                bool on=false;
                for(int event:stimulus) {
                    if(event==k)on=true;
                    for(int i=0;i<4;i++)
                        if(event+initial.a.delays[i]+40==k)levels[i]=true;
                }
                observation.sample(on,false,levels,k==545?.3:.1);
            }
            return observation;
        };
        auto measured=[&](int delta) {
            P::Epoch epoch;
            epoch.add(present(delta),L::Label::Positive,true);
            return epoch;
        };
        auto first=measured(0),later=measured(4);
        auto a=P::align(initial,first),b=P::align(initial,later);
        CHECK((a.a.delays==Packet{540,320,160,40}));
        CHECK((b.a.delays==Packet{540,316,160,40}));
        P::Epoch dendrite;
        dendrite.add(present(0),L::Label::Positive,false);
        const auto d=P::align(P::initial(false),dendrite);
        CHECK(d.b.site==31 && d.b.length==71 && d.b.extension==126);
        CHECK(P::adjacent(d,2,-1).b.site==30 && d.b.site==31);
        CHECK(P::electrical(d,-1).b.distal==.999 && d.b.distal==1.);
        auto invalid=present(0);
        invalid.input.pop_back();
        try {dendrite.add(invalid,L::Label::Negative,false);return 1;}catch(const std::invalid_argument&) {}
        CHECK(dendrite.count==1 && first.localEvents[0]>0 && first.bounds.high==.3);
        CHECK(P::separatingMove(dendrite).path==-1);
        for(int sign:{-1,1}) {
            P::Epoch contrast;
            auto strong=present(-10*sign),weak=present(10*sign),other=present(-30*sign);
            weak.late=.26;
            contrast.add(strong,L::Label::Positive,false);
            contrast.add(weak,L::Label::Positive,false);
            contrast.add(other,L::Label::Negative,false);
            const auto move=P::separatingMove(contrast);
            CHECK(move.path==1 && move.step==-3*sign);
            CHECK(P::directions(contrast).sign[0]==-sign);
            const auto trial=P::moveContact(d,move.path,move.step);
            CHECK(trial.b.length==d.b.length-3*sign && trial.b.site==d.b.site);
            CHECK(!P::canMove(d,0,1) && !P::canMove(d,2,4));
            weak.early=.31;
            contrast.add(weak,L::Label::Positive,false);
            CHECK(P::separatingMove(contrast).path==-1);
            CHECK(P::directions(contrast).sign[0]==0);
        }
        P::Epoch mixed;
        const auto add=[&](int x,int y,double v,L::Label c) {
            auto o=present(0);
            o.input[1]=x;o.input[2]=y;o.late=v;o.tail=o.early=.001;
            mixed.add(o,c,false);
        };
        add(130,400,.23,L::Label::Positive);
        add(110,400,.24,L::Label::Positive);
        add(120,390,.25,L::Label::Positive);
        add(90,400,.26,L::Label::Negative);
        add(150,400,.22,L::Label::Negative);
        const auto plan=P::directions(mixed);
        CHECK(plan.sign[0]==-1 && plan.sign[1]==1 && plan.conflict);
        P::Epoch terminal;
        auto required=present(0),other=present(-1);
        other.arrivals[2][2]--;
        terminal.add(required,L::Label::Positive,true);
        terminal.add(other,L::Label::Negative,true);
        const auto probes=P::arrivalProbes(initial,terminal);
        CHECK(probes.size()==2 && probes[0].a.delays[2]==initial.a.delays[2]-1 &&
              probes[1].a.delays[1]==initial.a.delays[1]-1);
        terminal.otherArrival=terminal.requiredArrival;
        CHECK(P::arrivalProbes(initial,terminal).empty());
    }
    Packet goal{20,140,340,520};
    {
        std::vector<L::QueryVote> votes(3);
        for(double t:{.3,.4}) {
            votes[0].observe(.1,.2999,0.,t);
            votes[1].observe(.1,.35,0.,t);
            votes[2].observe(.1,.2,.401,t);
        }
        const auto order=L::selectQueries(votes,2);
        CHECK(order.size()==2 && order[0]==1 && order[1]==0);
        try {L::selectQueries(votes,3);return 1;}catch(const std::invalid_argument&) {}
        votes[2]={};
        try {L::selectQueries(votes,2);return 1;}catch(const std::invalid_argument&) {}
    }
    for(int k: {0,1,10,11,29,30}) {
        Packet row{20,140+k,340-k,520};
        CHECK(L::label(goal,row,L::Rule::Exact)==(k?L::Label::Negative:L::Label::Positive));
        CHECK(L::label(goal,row,L::Rule::Tolerant)==(k<=10?L::Label::Positive:
            k>=30?L::Label::Negative:L::Label::Unscored));
    }
    CHECK(!valid({20,59,101,520}) && valid({20,60,100,520}) && valid({20,61,102,520}));
    CHECK(!valid({20,60,99,520}) && !valid({20,61,481,520}));
    CHECK(!L::physical({}) && !L::physical({20,40}) && L::physical({20,41}));
    CHECK(!L::physical({20,19}) && !L::physical({20,20}) && !L::physical({29981}));
    CHECK(L::physical({20,120,171,522,620}) && L::physical({20,71,422}));
    const auto p=L::neighbours({20,60,100,520},L::Rule::Tolerant);
    CHECK(p.rows.size()==5 && p.skipped.size()==12);
    CHECK(p.rows[1].expected==L::Label::Positive && p.rows[4].expected==L::Label::Negative);
    L::Calibration c;
    c.observe(0,L::Label::Negative,.11,.32);
    c.observe(1,L::Label::Positive,.28,.7);
    c.observe(2,L::Label::Positive,.4,.5);
    CHECK(c.lowerRow==2 && c.upperRow==2 && c.threshold()==.45);
    c.observe(3,L::Label::Negative,.51,.1);
    CHECK(c.lowerRow==3 && c.upperRow==2);
    try {c.threshold();return 1;}catch(const std::invalid_argument&) {}
    try {c.observe(4,L::Label::Unscored,.1,.2);return 1;}catch(const std::invalid_argument&) {}
    try {c.observe(5,L::Label::Positive,NAN,.2);return 1;}catch(const std::invalid_argument&) {}
    // At the interval boundary, inaccessible neighbours cannot be generated
    // as negative controls. Check the two tasks on the same legal rows.
    const Packet edge{20,60,100,520};
    const auto exact=L::neighbours(edge,L::Rule::Exact);
    CHECK(exact.rows.size()==3 && exact.skipped.size()==6);
    for(bool axon:{false,true}) {
        const auto fit=L::fit(edge,L::Rule::Exact,axon,1);
        CHECK(fit.final.low<fit.final.high && fit.final.positives==1 && fit.final.negatives==2);
        CHECK(fit.model.b.middle==1 && fit.model.b.distal==1 && fit.model.b.resistance==86000000);
        for(double r:fit.model.resistance)CHECK(r==86e6);
        const auto family=L::fit(edge,L::Rule::Tolerant,axon,1);
        CHECK(family.final.positives==3 && family.final.negatives==2);
        CHECK((family.final.low>=family.final.high)==axon);
    }
    L::Panel same;
    same.rows={{{20,117,173,520},L::Label::Positive},{{20,117,174,520},L::Label::Positive}};
    CHECK(Restricted::opposingFronts(same,Axon{}).first==-1);
    same.rows[1].expected=L::Label::Negative;
    CHECK(Restricted::opposingFronts(same,Axon{}).first==0);
    L::Options options;
    options.additional.push_back({20,60,146,520});
    const auto extended=L::fit(edge,L::Rule::Exact,true,1,options);
    CHECK(extended.final.negatives==3);
    options.additional.push_back({20,60,146,520});
    try {L::trainingPanel(edge,L::Rule::Exact,options);return 1;}catch(const std::invalid_argument&) {}
    options.additional={{20,60,115,520}};
    try {L::trainingPanel(edge,L::Rule::Tolerant,options);return 1;}catch(const std::invalid_argument&) {}
    options.additional.clear();
    options.customStem=true;
    options.stemSettings.gain=2.21;
    CHECK(L::fit(edge,L::Rule::Exact,true,1,options).model.a.gain==2.21);
    try {L::fit(edge,L::Rule::Exact,false,1,options);return 1;}catch(const std::invalid_argument&) {}
    options={};
    options.firstContact=true;
    options.additional={{20,178,268,520}};
    auto attached=L::fit({20,273,430,520},L::Rule::Tolerant,false,1,options);
    CHECK(attached.model.b.extension>attached.model.b.length && attached.final.high>attached.final.low);
    CHECK(attached.inheritedTip==0);
    options.additional.clear();
    for(Packet target:{Packet{20,285,398,520}, Packet{20,332,408,520}}) {
        const auto seed=Baseline::structuralDSeed(target);
        CHECK(seed.b.extension>seed.b.length && seed.b.extension<=512);
        for(auto rule:{L::Rule::Exact,L::Rule::Tolerant}) {
            const auto reused=L::fit(target,rule,false,1,options);
            const auto control=L::fit(target,rule,false,1);
            CHECK(reused.inheritedTip==seed.b.extension && control.inheritedTip==0);
            CHECK(reused.initial.low==control.initial.low && reused.initial.high==control.initial.high);
            CHECK(reused.proposals==control.proposals && reused.final.low==control.final.low &&
                  reused.final.high==control.final.high);
            const auto& a=reused.model.b;
            const auto& b=control.model.b;
            CHECK(a.site==b.site && a.length==b.length && a.contacts==b.contacts &&
                  a.extension==b.extension && a.extension>a.length);
        }
    }
    try {L::fit(edge,L::Rule::Exact,true,1,options);return 1;}catch(const std::invalid_argument&) {}
    options={};
    options.fixedGeometry=true;
    const auto frozenA=L::fit(edge,L::Rule::Exact,true,1,options);
    const auto frozenD=L::fit(edge,L::Rule::Exact,false,1,options);
    CHECK(frozenA.proposals==0 && frozenD.proposals==0);
    const Packet another{20,93,389,520};
    CHECK(frozenA.model.a.delays==L::fit(another,L::Rule::Tolerant,true,2,options).model.a.delays);
    const auto electrical=L::fit(another,L::Rule::Tolerant,false,2,options);
    CHECK(frozenD.model.b.site==electrical.model.b.site && frozenD.model.b.length==electrical.model.b.length &&
          frozenD.model.b.extension==electrical.model.b.extension && frozenD.model.b.contacts==electrical.model.b.contacts);
    std::cout << "PacketLimits passed\n";
}
