#include "TimeLearner/PacketLabelledFit.h"
#include <iostream>

using namespace NMSDK::TimeLearner::ShortPacket;
namespace L=NMSDK::TimeLearner::ShortPacket::Limits;
#define CHECK(test) do { if(!(test)){ std::cerr << __LINE__ << " " #test << '\n';return 1;} } while(false)

int main() {
    Packet goal{20,140,340,520};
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
