// Standalone C++17 domain regression tests, no model engine or Qt required.
#include "../../../Libraries/Nmsdk-PulseLib/Core/StructuralTraining.h"
#include <iostream>
#include <limits>
#include <stdexcept>
#include <cmath>

using namespace NMSDK::structural;
void expect(bool value,const char* why)
{
    if(!value) throw std::runtime_error(why);
}
template<class F> void reject(F f)
{
    try { f(); } catch(const std::invalid_argument&) { return; }
    throw std::runtime_error("invalid input accepted");
}
int main()
{
    PatternDataset d;
    for(int i=0;i<20;++i)
    {
        SpikePattern p;
        p.id=std::to_string(i);
        p.label=i<10?"a":"b";
        p.seconds={.001*i,.02};
        p.features={double(i),10};
        d.rows.push_back(p);
    }
    d.validate();
    auto copy=d;
    d.stratify(.2,.3,589);copy.stratify(.2,.3,589);
    int counts[2][3]={};
    for(size_t i=0;i<d.rows.size();++i)
    {
        auto split=d.rows[i].split;
        ++counts[i/10][int(split)];
        expect(split==copy.rows[i].split,"non-reproducible stratification");
    }
    for(auto& c:counts) expect(c[0]==5 && c[1]==2 && c[2]==3,"stratification");
    auto duplicate=d.rows.front();
    d.rows.push_back(duplicate);
    reject([&]{d.validate();});
    d.rows.back().id="duplicate";
    d.rows.back().split=d.rows[0].split==Split::Train?Split::Test:Split::Train;
    reject([&]{d.validate();});
    d.stratify(.2,.3,17);
    d.validate();
    d.rows.resize(3);
    d.rows[0].split=d.rows[1].split=Split::Train;
    d.rows[2].split=Split::Test;
    auto& p=d.profile;
    p.fit(d.rows);
    expect(p.maximum[0]==1 && p.minimum[0]==0,"test split contaminated encoding");
    p.first[0]=.5;p.last[0]=.2;
    auto f=p.encode({.5,10});
    expect(f.size()==3 && std::abs(f[0]-.35)<1e-12 && f[1]==.015 && f.back()==.03,"reversed and constant features");
    reject([&]{p.encode({2,10});});
    p.clamp=true;
    expect(std::abs(p.encode({2,10})[0]-.2)<1e-12,"clamp");
    reject([&]{p.encode({std::numeric_limits<double>::quiet_NaN(),10});});
    expect(d.average({0,1},"m").seconds[0]==.0005,"mean");
    reject([&]{d.average({0,2},"mix");});
    auto j=d.jitter(1,.01,123,"j");
    expect(j.seconds==d.jitter(1,.01,123,"k").seconds && j.seconds.back()==.02 && j.seconds[0]>=0,"jitter");
    PatternResponse r;
    r.pattern=d.rows[0];r.pattern.split=Split::Calibration;
    r.outputs.resize(1);
    auto& o=r.outputs.front();
    expect(r.decision().empty() && r.decision(Rule::Potential).empty(),"silence");
    o.observe(0,1,.04);o.observe(.001,1,0);o.observe(.002,0,.01);o.observe(.003,1,.025);
    expect(o.rises.size()==2 && o.peak==.04,"edge counting");
    auto negative=r;
    negative.pattern.role=Role::Distractor;
    negative.outputs[0].peak=.01;
    auto scores=sweep({r,negative},"a");
    auto best=choose(scores,Criterion::LimitFalsePositives,0);
    expect(best.balanced()==1 && best.tp==1 && best.tn==1 && std::abs(best.threshold-.025)<1e-10,"threshold");
    negative.pattern.split=Split::Test;
    reject([&]{sweep({r,negative},"a");});
    reject([&]{choose({{.1,1,0,1,0}},Criterion::LimitFalsePositives,0);});
    r.outputs.push_back(r.outputs.front());
    expect(r.decision().size()==2 && r.decision(Rule::First).size()==2,"tie hidden");
    r.outputs[1].rises={.1};
    expect(r.decision(Rule::MostSpikes)==std::vector<int>{0},"count rule");
    std::cout << "PASS  dataset, split, encoding, perturbations, spike events, calibration and ties\n";
}
