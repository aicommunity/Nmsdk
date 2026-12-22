#include "TimeLearner/PacketLimits.h"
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
    std::cout << "PacketLimits passed\n";
}
