// U05.08. Integer contact arrivals, without the simulation engine.
#include "NOverlappingRelayLearner.h"
#include <algorithm>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <vector>

namespace {
using Learner=NMSDK::NOverlappingRelayLearner;
using Policy=Learner::Policy;
using State=Learner::State;
using Values=std::vector<int>;
struct Sample { Values initial, delay; };
struct Rule { char code; Policy policy; };
constexpr Rule rules[]={{'A',Policy::EarlyGrowth},{'M',Policy::MaxDeficit},{'Q',Policy::DeficitBand}};

void check(bool valid,const char* why) {
    if (!valid) throw std::runtime_error(why);
}

Sample boundary(int h) {
    Sample sample{{1},{h}};
    for (int d:{1,2,4,8,16,32}) {
        sample.initial.push_back(d+1);
        sample.delay.push_back(d<=std::max(1,2*h) ? d : 0);
    }
    return sample;
}

void evaluate(const Sample& s,Rule rule,int id,std::ostream* output) {
    const auto count=s.initial.size();
    int h=0, maximum=0, minimumEdits=0;
    std::vector<Learner::Path> paths;
    Values reference,goal(count),arrivals(count);
    for (size_t j=0;j<count;++j) {
        h=std::max(h,1+s.delay[j]-s.initial[j]);
        maximum=std::max(maximum,s.delay[j]);
        paths.push_back({int(j)+1,0,1,1,s.initial[j]});
        reference.push_back(100+64*int(j)+s.initial[j]);
    }
    for (size_t j=0;j<count;++j) {
        goal[j]=s.initial[j]+h-s.delay[j];
        check(1<=goal[j] && goal[j]<=641,"infeasible target");
        minimumEdits+=std::abs(goal[j]-s.initial[j]);
    }
    const int expected=1+(rule.code=='A' ? maximum : std::max(h,maximum-h));
    Learner learner(paths,reference,rule.policy,40);
    std::ostringstream history;
    int edits=0;
    for (int step=1;step<=40;++step) {
        const auto before=learner.Paths();
        const int c=learner.Offset(), remaining=h-c;
        check(c==std::min(step-1,h),"offset before observation");
        int width=0, upper=1;
        while (upper<=remaining) { ++width; upper*=2; }
        const int signal=rule.code=='Q' ? width : rule.code=='M' ? remaining : int(remaining>0);
        for (size_t j=0;j<count;++j)
            arrivals[j]=reference[j]+s.delay[j]+before[j].relays-s.initial[j];
        const auto status=learner.Observe(arrivals);
        check(learner.Presentations()==step && learner.Status()==status,"reported state");
        check(learner.Signal()==signal,"broadcast");
        if (step>1) history<<';';
        history<<c<<','<<learner.Signal();
        for (const auto& p:before) history<<','<<p.relays;
        if (step==40 && expected>40) {
            check(h==40 && status==State::Budget && c==learner.Offset() &&
                  before==learner.Paths() && !output,"budget rollback");
            return;
        }
        const bool done=step==expected;
        check(status==(done ? State::Aligned : State::Running),"convergence time");
        check(learner.Offset()==std::min(step,h),"clock step");
        auto proposed=before;
        for (size_t j=0;j<count;++j) {
            const int error=arrivals[j]-reference[j]-c;
            const int distance=goal[j]-before[j].relays;
            int change=(distance>0)-(distance<0);
            if (remaining && rule.code!='M') {
                if (change>0 && error>0) change=0;
                if (change<0 && (rule.code=='A' || error<upper)) change=0;
            }
            proposed[j].relays+=change;
            const int actual=learner.Paths()[j].relays;
            check(actual>=1 && actual<=641 && std::abs(goal[j]-actual)+
                  std::abs(actual-before[j].relays)==std::abs(distance),"reverse edit");
            edits+=std::abs(actual-before[j].relays);
            if (done) check(!error && !distance,"terminal alignment");
        }
        check(proposed==learner.Paths(),"branch decision");
        if (done) {
            check(edits==minimumEdits && c==h && output,"terminal cost");
            *output<<id<<'\t'<<rule.code<<'\t'<<c<<'\t'<<step<<'\t'<<edits<<'\t'<<history.str()<<'\n';
            return;
        }
    }
    throw std::runtime_error("missing terminal state");
}

void failureChecks() {
    for (auto rule:rules) {
        evaluate(boundary(40),rule,0,nullptr);
        // The middle path could grow, but the last one would exceed 641.
        const std::vector<Learner::Path> paths{{1,0,1,1,1},{2,0,1,1,1},{3,0,1,1,641}};
        Learner full(paths,{101,201,941},rule.policy,40);
        check(full.Observe({102,201,941})==State::Limit && full.Paths()==paths &&
              full.Offset()==0,"partial edit on length limit");
    }
}
} // namespace

int main() {
    int id=0;
    char code='-';
    try {
        failureChecks();
        std::ofstream out;
        out.exceptions(std::ios::failbit|std::ios::badbit);
        out.open("synthetic.tsv",std::ios::binary);
        out<<"id\trule\toffset\tpresentations\tedits\thistory\n";
        const auto run=[&](const Sample& s) {
            ++id;
            for (auto rule:rules) {
                code=rule.code;
                evaluate(s,rule,id,&out);
            }
        };
        for (int a=1;a<=8;++a) for (int b=1;b<=8;++b)
            for (int x=0;x<=12;++x) for (int y=0;y<=12;++y)
                run({{a,b},{x,y}});
        for (int h:{0,1,2,4,8,16,32,39}) run(boundary(h));
        out.close();
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"case "<<id<<' '<<code<<" failed: "<<e.what()<<'\n';
        return 1;
    }
}
